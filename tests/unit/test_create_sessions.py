from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from TikTokApi import TikTokApi, tiktok


@pytest.fixture
def page():
    page = MagicMock(url="https://www.tiktok.com", close=AsyncMock())
    page.evaluate = AsyncMock(return_value="value")
    page.mouse.move = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    return page


@pytest.fixture
def context(monkeypatch):
    context = MagicMock(add_cookies=AsyncMock(), close=AsyncMock())
    context.cookies = AsyncMock(
        return_value=[{"name": "msToken", "value": "page-token"}]
    )
    monkeypatch.setattr(
        tiktok,
        "async_playwright",
        lambda: MagicMock(start=AsyncMock(return_value=MagicMock(stop=AsyncMock()))),
    )
    return context


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ms_tokens, allowed, sent",
    [
        ("whole-token", {"whole-token"}, True),
        (["only-token"], {"only-token"}, True),
        (["first-token", "second-token"], {"first-token", "second-token"}, True),
        (None, {"page-token"}, False),
        ([None], {"page-token"}, False),
        ([], {"page-token"}, False),
        ("", {"page-token"}, False),
    ],
)
async def test_ms_tokens_accepts_a_string_or_a_list(
    page, context, ms_tokens, allowed, sent
):
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=3,
            ms_tokens=ms_tokens,
            sleep_after=0,
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=AsyncMock(return_value=page),
        )
        tokens = [session.ms_token for session in api.sessions]

    cookies = [
        cookie["value"]
        for call in context.add_cookies.await_args_list
        for cookie in call.args[0]
    ]
    assert len(tokens) == 3
    assert set(tokens) <= allowed
    assert cookies == (tokens if sent else [])


async def create_one_session(page, context, sends_requests=True):
    if sends_requests:
        page.once = lambda event, handler: handler(MagicMock(headers={"a": "b"}))
    page.wait_for_load_state.side_effect = tiktok.TimeoutError("30000ms exceeded")
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            sleep_after=0,
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=AsyncMock(return_value=page),
        )
        return [session.ms_token for session in api.sessions]


@pytest.mark.asyncio
async def test_session_starts_when_the_page_never_goes_idle(page, context):
    assert await create_one_session(page, context) == ["page-token"]
    page.wait_for_load_state.assert_awaited_once_with("networkidle")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "evaluate",
    [
        {"return_value": False},
        {"side_effect": asyncio.TimeoutError},
        {"side_effect": tiktok.PlaywrightError("page crashed")},
    ],
)
async def test_a_page_that_cannot_sign_still_times_out(page, context, evaluate):
    page.evaluate = AsyncMock(**evaluate)
    with pytest.raises(tiktok.TimeoutError, match="30000ms exceeded"):
        await create_one_session(page, context)
    page.close.assert_awaited()


@pytest.mark.asyncio
async def test_a_page_that_ignores_the_mouse_still_times_out(page, context):
    page.mouse.move.side_effect = [None, asyncio.TimeoutError]
    with pytest.raises(tiktok.TimeoutError, match="30000ms exceeded"):
        await create_one_session(page, context)


@pytest.mark.asyncio
async def test_a_page_that_sends_no_requests_still_times_out(page, context):
    with pytest.raises(tiktok.TimeoutError, match="30000ms exceeded"):
        await create_one_session(page, context, sends_requests=False)


@pytest.mark.asyncio
async def test_a_stuck_page_does_not_hang(page, context, monkeypatch):
    async def never(script):
        await asyncio.Event().wait()

    async def wait_for(awaitable, timeout, original=asyncio.wait_for):
        return await original(awaitable, timeout / 1000)

    monkeypatch.setattr(asyncio, "wait_for", wait_for)
    page.evaluate = never
    with pytest.raises(tiktok.TimeoutError, match="30000ms exceeded"):
        await create_one_session(page, context)


def make_session(name):
    return tiktok.TikTokPlaywrightSession(
        context=None,
        page=name,
        proxy={"server": "http://proxy", "password": f"secret-proxy-{name}"},
        params={"msToken": f"secret-param-{name}"},
        headers={"cookie": f"secret-cookie-{name}"},
        ms_token=f"secret-token-{name}",
    )


def test_printing_a_session_hides_its_secrets():
    session = make_session("a")

    assert "secret" not in repr(session)
    assert session.ms_token == "secret-token-a"


def test_a_failed_session_comparison_hides_secrets(monkeypatch):
    monkeypatch.setenv("CI", "true")

    with pytest.raises(AssertionError) as error:
        assert make_session("a") == make_session("b")

    assert "page" in str(error.value)
    assert "secret" not in str(error.value)


@pytest.mark.asyncio
@pytest.mark.parametrize("use_page_factory", [False, True])
async def test_navigation_timeout_is_set_before_first_goto(
    page, context, monkeypatch, use_page_factory
):
    order = []
    page.set_default_navigation_timeout = lambda ms: order.append(("timeout", ms))

    async def goto(url):
        order.append(("goto", url))
        page.url = url

    page.goto = goto
    page.url = "about:blank" if use_page_factory else "https://www.tiktok.com"
    context.new_page = AsyncMock(return_value=page)
    monkeypatch.setattr(tiktok, "stealth_async", AsyncMock())

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            sleep_after=0,
            timeout=90000,
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=AsyncMock(return_value=page) if use_page_factory else None,
        )

    assert order == [("timeout", 90000), ("goto", "https://www.tiktok.com")]
