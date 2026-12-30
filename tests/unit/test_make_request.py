from __future__ import annotations

import re
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.async_api import Error as PlaywrightError

from TikTokApi import TikTokApi
from TikTokApi.tiktok import TikTokPlaywrightSession


def make_session():
    async def evaluate(script):
        if "frontierSign" in script:
            return {"X-Bogus": "library-signature"}
        return '{"status_code": 0}'

    page = MagicMock(url="https://www.tiktok.com")
    page.evaluate = AsyncMock(side_effect=evaluate)
    page.wait_for_function = AsyncMock()
    context = MagicMock(cookies=AsyncMock(return_value=[]), close=AsyncMock())
    page.close = AsyncMock()
    return TikTokPlaywrightSession(
        context=context,
        page=page,
        ms_token="session-token",
        headers={},
        params={"aid": "1988"},
    )


@pytest.fixture
def api_and_page():
    api = TikTokApi()
    api.sessions = [make_session()]
    return api, api.sessions[0].page


def fetched_query(page):
    [script] = [
        c.args[0] for c in page.evaluate.await_args_list if "fetch(" in c.args[0]
    ]
    url = re.search(r"fetch\('([^']+)'", script).group(1)
    return parse_qs(urlsplit(url).query)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "extra", [{}, {"msToken": None}, {"msToken": "x", "X-Bogus": "x"}]
)
async def test_leaves_signing_to_the_page(api_and_page, extra):
    api, page = api_and_page
    params = {"id": "1", **extra}

    await api.make_request("https://www.tiktok.com/api/test/", params=params)

    assert fetched_query(page) == {"aid": ["1988"], "id": ["1"]}
    assert params == {"id": "1", **extra}


@pytest.mark.asyncio
async def test_waits_until_the_page_can_sign(api_and_page):
    api, page = api_and_page
    page.wait_for_function.side_effect = lambda *args, **kwargs: (
        page.evaluate.assert_not_awaited()
    )

    await api.make_request("https://www.tiktok.com/api/test/", params={"id": "1"})

    page.wait_for_function.assert_awaited_once()
    assert "byted_acrawler" in page.wait_for_function.await_args.args[0]


@pytest.mark.asyncio
async def test_retry_waits_until_the_next_page_can_sign(api_and_page, monkeypatch):
    api, dead_page = api_and_page
    spare = make_session()
    api.sessions.append(spare)
    picks = iter([(0, api.sessions[0]), (0, api.sessions[0]), (1, spare), (1, spare)])
    monkeypatch.setattr(
        api,
        "_get_valid_session_index",
        AsyncMock(side_effect=lambda **kwargs: next(picks)),
    )
    dead_page.evaluate.side_effect = PlaywrightError("page crashed")
    spare.page.wait_for_function.side_effect = lambda *args, **kwargs: (
        spare.page.evaluate.assert_not_awaited()
    )

    await api.make_request("https://www.tiktok.com/api/test/", params={"id": "1"})

    spare.page.wait_for_function.assert_awaited_once()
    assert fetched_query(spare.page) == {"aid": ["1988"], "id": ["1"]}
