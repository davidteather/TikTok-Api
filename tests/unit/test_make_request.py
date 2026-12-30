from __future__ import annotations

import asyncio
import json
import re
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.async_api import Error as PlaywrightError

from TikTokApi import TikTokApi
from TikTokApi.exceptions import (
    EmptyResponseException,
    InvalidJSONException,
    InvalidResponseException,
)
from TikTokApi.tiktok import TikTokPlaywrightSession

from .conftest import load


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
async def test_params_and_session_headers_are_optional(api_and_page):
    api, page = api_and_page
    api.sessions[0].headers = None

    await api.make_request("https://www.tiktok.com/api/test/")

    assert fetched_query(page) == {"aid": ["1988"]}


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


@pytest.fixture
def api_and_fetch(api_and_page, monkeypatch):
    api, _ = api_and_page
    fetch = AsyncMock()
    monkeypatch.setattr(api, "run_fetch_script", fetch)
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    return api, fetch


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fixture, code, call",
    [
        ("user_info_missing", 10221, lambda api: api.user(username="x").info()),
        ("hashtag_info_missing", 10205, lambda api: api.hashtag(name="x").info()),
        ("sound_info_missing", 10219, lambda api: api.sound(id="1").info()),
        (
            "user_videos_error",
            10201,
            lambda api: collect(api.user(sec_uid="x").videos()),
        ),
    ],
)
async def test_error_codes_are_raised(api_and_fetch, fixture, code, call):
    api, fetch = api_and_fetch
    fetch.return_value = json.dumps(load(fixture))

    with pytest.raises(InvalidResponseException) as error:
        await call(api)

    assert error.value.error_code == code
    assert error.value.raw_response == load(fixture)
    assert fetch.await_count == 1


async def collect(items):
    return [item async for item in items]


@pytest.mark.asyncio
@pytest.mark.parametrize("key", ["statusCode", "status_code"])
async def test_only_endpoints_raise_error_codes(api_and_fetch, key):
    api, fetch = api_and_fetch
    fetch.return_value = json.dumps({key: 5})
    url = "https://www.tiktok.com/api/test/"
    assert await api.make_request(url, params={}) == {key: 5}
    with pytest.raises(InvalidResponseException) as error:
        await collect(api.trending.videos())
    assert error.value.error_code == 5


@pytest.mark.asyncio
async def test_error_after_the_first_page_keeps_the_videos(api_and_fetch):
    api, fetch = api_and_fetch
    first = {**load("user_videos"), "hasMore": True}
    fetch.side_effect = [json.dumps(first), json.dumps({"statusCode": 5})]
    assert len(await collect(api.user(sec_uid="x").videos(count=9))) == 2


@pytest.mark.asyncio
async def test_videos_sent_with_an_error_code_are_kept(api_and_fetch):
    api, fetch = api_and_fetch
    fetch.side_effect = [json.dumps({**load("user_videos"), "statusCode": 5})]
    assert len(await collect(api.user(sec_uid="x").videos(count=2))) == 2


@pytest.mark.asyncio
async def test_private_user_info_is_returned(api_and_fetch):
    api, fetch = api_and_fetch
    private = {**load("user_info"), "statusCode": 10222}
    fetch.return_value = json.dumps(private)
    user = api.user(username="x")
    assert await user.info() == private
    assert user.user_id == private["userInfo"]["user"]["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fixture, method", [("user_videos_none", "videos"), ("user_liked_none", "liked")]
)
async def test_user_without_videos_gives_an_empty_list(api_and_fetch, fixture, method):
    api, fetch = api_and_fetch
    fetch.side_effect = [json.dumps(load(fixture))]
    assert await collect(getattr(api.user(sec_uid="x"), method)()) == []


@pytest.mark.asyncio
async def test_empty_body_is_raised(api_and_fetch):
    api, fetch = api_and_fetch
    fetch.return_value = ""
    with pytest.raises(EmptyResponseException):
        await api.make_request("https://www.tiktok.com/api/test/", params={})


@pytest.mark.asyncio
async def test_bad_json_is_retried_then_raised(api_and_fetch):
    api, fetch = api_and_fetch
    fetch.return_value = "<html>"
    with pytest.raises(InvalidJSONException) as error:
        await api.make_request("https://www.tiktok.com/api/test/", params={})
    assert error.value.raw_response == "<html>"
    assert fetch.await_count == 3


@pytest.mark.asyncio
async def test_request_succeeds_after_bad_json(api_and_fetch):
    api, fetch = api_and_fetch
    fetch.side_effect = ["<html>", '{"status_code": 0}']
    result = await api.make_request("https://www.tiktok.com/api/test/", params={})
    assert result == {"status_code": 0}
