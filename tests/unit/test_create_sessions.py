from __future__ import annotations

import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from requests.cookies import RequestsCookieJar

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


@pytest.mark.asyncio
async def test_a_cookie_jar_can_repeat_a_name(page, context):
    jar = RequestsCookieJar()
    jar.set("a", "1", domain=".tiktok.com")
    jar.set("a", "2", domain="www.tiktok.com")

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            ms_tokens="token",
            cookies=[jar],
            sleep_after=0,
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=AsyncMock(return_value=page),
        )

    [sent] = context.add_cookies.await_args.args
    assert {c["name"]: c["value"] for c in sent} == {"a": "2", "msToken": "token"}


def launch_fake_browser(monkeypatch, context):
    browser = MagicMock(new_context=AsyncMock(return_value=context), close=AsyncMock())
    playwright = MagicMock(stop=AsyncMock())
    playwright.chromium.launch = AsyncMock(return_value=browser)
    monkeypatch.setattr(
        tiktok,
        "async_playwright",
        lambda: MagicMock(start=AsyncMock(return_value=playwright)),
    )
    monkeypatch.setattr(tiktok, "stealth_async", AsyncMock())
    return browser


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "timeout, factory, before, visits",
    [
        (60000, None, call(60000.0), 2),
        (0, None, call(0.0), 2),
        (False, None, call(0.0), 2),
        (timedelta(seconds=60), None, call(60000.0), 2),
        (timedelta(seconds=5), None, None, 2),
        (5000, None, None, 2),
        (30000, None, None, 2),
        (None, None, None, 2),
        (10**10, None, None, 2),
        (60000, "page_factory", None, 1),
        (60000, "browser_context_factory", None, 2),
    ],
)
async def test_timeout_only_adds_time_while_the_page_opens(
    page, context, monkeypatch, timeout, factory, before, visits
):
    limits = []
    page.url = "about:blank"
    page.goto = AsyncMock(
        side_effect=lambda url: limits.append(
            page.set_default_navigation_timeout.call_args
        )
    )
    context.new_page = AsyncMock(return_value=page)
    launch_fake_browser(monkeypatch, context)
    made = {"page_factory": page, "browser_context_factory": context}
    factories = {factory: AsyncMock(return_value=made[factory])} if factory else {}

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            headless=False,
            sleep_after=0,
            timeout=timeout,
            **factories,
        )

    assert list(map(str, limits)) == [str(before)] * visits
    assert page.set_default_navigation_timeout.call_args == call(timeout)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "proxies, ignores, applied",
    [
        ([{"server": "http://127.0.0.1:9"}], True, True),
        ([{"server": "http://127.0.0.1:9"}], False, False),
        (None, True, False),
    ],
)
async def test_https_errors_are_ignored_only_through_the_session_proxy(
    page, context, proxies, ignores, applied
):
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            sleep_after=0,
            proxies=proxies,
            context_options={"ignore_https_errors": ignores},
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=AsyncMock(return_value=page),
        )

        assert api.sessions[0]._ignore_https_errors is applied


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args, options, ignores",
    [
        (["--ignore-certificate-errors"], None, True),
        (["--ignore-certificate-errors"], {"ignore_https_errors": False}, False),
        (["--mute-audio"], None, None),
        (None, None, None),
    ],
)
async def test_the_browser_argument_also_ignores_https_errors(
    page, context, monkeypatch, args, options, ignores
):
    browser = launch_fake_browser(monkeypatch, context)

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1,
            headless=False,
            sleep_after=0,
            proxies=[{"server": "http://127.0.0.1:9"}],
            override_browser_args=args,
            context_options=options,
            page_factory=AsyncMock(return_value=page),
        )

        assert api.sessions[0]._ignore_https_errors is bool(ignores)
    assert browser.new_context.await_args.kwargs.get("ignore_https_errors") is ignores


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
