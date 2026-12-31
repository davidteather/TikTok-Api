from __future__ import annotations

import asyncio
import json
import logging
from unittest.mock import AsyncMock, MagicMock

import pytest

from TikTokApi import TikTokApi, tiktok
from TikTokApi.exceptions import EmptyResponseException

URL = "https://www.tiktok.com/api/test/"
CLOSED = "Target page, context or browser has been closed"
REAL_SLEEP = asyncio.sleep


class Emitter:
    def __init__(self):
        self.handlers = []

    def on(self, event, handler):
        self.handlers.append((event, handler))

    once = on

    def emit(self, event):
        for name, handler in list(self.handlers):
            if name == event:
                handler(self)


class FakePage(Emitter):
    def __init__(self, world, context):
        super().__init__()
        self.world = world
        self.context = context
        self.url = "https://www.tiktok.com"
        self.gone = None
        self.fetches = 0
        self.mouse = MagicMock(move=AsyncMock())
        self.wait_for_load_state = AsyncMock()
        self.wait_for_function = AsyncMock(side_effect=self.check)
        self.set_default_navigation_timeout = MagicMock()

    async def check(self, *args, **kwargs):
        if self.gone:
            raise tiktok.PlaywrightError(self.gone)

    async def goto(self, url):
        await self.check()

    async def evaluate(self, script):
        await REAL_SLEEP(0)
        await self.check()
        if "fetch(" not in script:
            return "value"
        self.fetches += 1
        answer = self.world.answers.pop(0) if self.world.answers else None
        if callable(answer):
            answer = answer(self)
        await self.check()
        return '{"status_code": 0}' if answer is None else answer

    def crash(self):
        self.gone = "Target crashed"
        self.emit("crash")

    async def close(self):
        if self.gone != CLOSED:
            self.gone = CLOSED
            self.emit("close")


class FakeContext(Emitter):
    def __init__(self, world):
        super().__init__()
        self.world = world
        self.pages = []
        self.closed = False
        self.browser = None
        self.add_cookies = AsyncMock()
        self.cookies = AsyncMock(return_value=[{"name": "msToken", "value": "page"}])

    async def new_page(self):
        await REAL_SLEEP(0)
        if self.closed or (self.browser and self.browser.closed):
            raise tiktok.PlaywrightError(CLOSED)
        if self.world.page_errors:
            raise self.world.page_errors.pop(0)
        page = FakePage(self.world, self)
        self.pages.append(page)
        self.world.pages.append(page)
        return page

    async def close(self):
        if not self.closed:
            self.closed = True
            for page in self.pages:
                await page.close()
            self.emit("close")


class FakeBrowser(Emitter):
    def __init__(self, world):
        super().__init__()
        self.world = world
        self.contexts = []
        self.closed = False

    async def new_context(self, **options):
        if self.closed:
            raise tiktok.PlaywrightError(CLOSED)
        self.world.context_options.append(options)
        context = FakeContext(self.world)
        context.browser = self
        self.contexts.append(context)
        return context

    async def new_page(self):
        return MagicMock(
            evaluate=AsyncMock(return_value="HeadlessChrome"), close=AsyncMock()
        )

    async def close(self):
        if not self.closed:
            self.closed = True
            for context in self.contexts:
                await context.close()
            self.emit("disconnected")


class World:
    def __init__(self):
        self.pages = []
        self.browsers = []
        self.context_options = []
        self.answers = []
        self.page_errors = []
        self.launch_errors = []
        self.launch_args = []
        self.sleeps = []

    async def launch(self, **options):
        await REAL_SLEEP(0)
        self.launch_args.append(options)
        if self.launch_errors:
            raise self.launch_errors.pop(0)
        self.browsers.append(FakeBrowser(self))
        return self.browsers[-1]


@pytest.fixture
def world(monkeypatch):
    world = World()
    playwright = MagicMock(stop=AsyncMock())
    playwright.chromium.launch = world.launch
    monkeypatch.setattr(
        tiktok,
        "async_playwright",
        lambda: MagicMock(start=AsyncMock(return_value=playwright)),
    )
    monkeypatch.setattr(tiktok, "stealth_async", AsyncMock())

    async def sleep(seconds):
        world.sleeps.append(seconds)
        await REAL_SLEEP(0)

    monkeypatch.setattr(asyncio, "sleep", sleep)
    return world


async def settle():
    for _ in range(50):
        await REAL_SLEEP(0)


async def request(api, **kwargs):
    return await api.make_request(URL, params={}, **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("death", ["close", "crash", "context"])
async def test_one_dead_session_is_replaced_at_the_same_index(world, death):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=3, ms_tokens=["mine"])
        before = list(api.sessions)
        if death == "crash":
            before[1].page.crash()
        elif death == "context":
            await before[1].context.close()
        else:
            await before[1].page.close()

        assert await request(api, session_index=1) == {"status_code": 0}

        assert len(api.sessions) == 3
        assert api.sessions[0] is before[0]
        assert api.sessions[2] is before[2]
        assert api.sessions[1] is not before[1]
        assert api.sessions[1].ms_token == "mine"
        assert api.sessions[1].page.fetches == 1
        assert before[1].context.closed
        assert len(world.browsers) == 1


@pytest.mark.asyncio
async def test_other_requests_do_not_wait_for_the_replacement(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        dead, healthy = api.sessions
        await dead.page.close()

        index, session = await api._get_valid_session_index()
        assert (index, session) == (1, healthy)
        assert api._get_session() == (1, healthy)
        assert len(world.pages) == 2

        await settle()
        assert len(world.pages) == 3
        assert all(session.is_valid for session in api.sessions)


@pytest.mark.asyncio
async def test_a_page_that_dies_during_a_request_is_replaced(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        world.answers = [lambda page: page.crash()]

        assert await request(api) == {"status_code": 0}
        assert len(world.pages) == 2
        assert len(api.sessions) == 1


@pytest.mark.asyncio
async def test_all_dead_sessions_are_replaced(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=3)
        for session in list(api.sessions):
            await session.page.close()

        assert await request(api) == {"status_code": 0}
        assert len(world.pages) == 6
        assert len(api.sessions) == 3
        assert all(session.is_valid for session in api.sessions)
        assert len(world.browsers) == 1


@pytest.mark.asyncio
async def test_a_dead_browser_is_started_again_with_the_same_settings(world):
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=2,
            context_options={"locale": "en"},
            override_browser_args=["--flag"],
            executable_path="/browser",
        )
        await world.browsers[0].close()

        assert await request(api) == {"status_code": 0}
        assert len(world.browsers) == 2
        assert api.browser is world.browsers[1]
        assert len(api.sessions) == 2
        assert world.launch_args[0] == world.launch_args[1]
        assert world.context_options[0] == world.context_options[-1]


@pytest.mark.asyncio
async def test_a_browser_that_cannot_start_is_tried_three_times(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        await world.browsers[0].close()
        world.launch_errors = [tiktok.PlaywrightError("no")] * 20

        with pytest.raises(Exception, match="No sessions created"):
            await request(api)
        assert len(world.launch_args) == 4

        with pytest.raises(Exception, match="No sessions created"):
            await request(api)
        assert len(world.launch_args) == 4
        assert world.sleeps[-2:] == [2, 4]


@pytest.mark.asyncio
async def test_a_failed_attempt_is_followed_by_another(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        await world.browsers[0].close()
        world.launch_errors = [tiktok.PlaywrightError("no")]
        world.page_errors = [tiktok.PlaywrightError("no")]

        assert await request(api) == {"status_code": 0}
        assert len(world.launch_args) == 3
        assert len(api.sessions) == 1


@pytest.mark.asyncio
async def test_a_page_that_cannot_open_is_tried_three_times(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        dead, healthy = api.sessions
        world.page_errors = [tiktok.PlaywrightError("no")] * 20
        await dead.page.close()

        assert await request(api) == {"status_code": 0}
        await settle()
        assert len(world.page_errors) == 17
        assert api.sessions == [healthy]


@pytest.mark.asyncio
async def test_parallel_requests_share_one_replacement(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        await world.browsers[0].close()

        results = await asyncio.gather(*(request(api) for _ in range(20)))

        assert results == [{"status_code": 0}] * 20
        assert len(world.browsers) == 2
        assert len(world.pages) == 4
        assert len(api.sessions) == 2


@pytest.mark.asyncio
async def test_a_cancelled_request_does_not_stop_the_replacement(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        await api.sessions[0].page.close()
        first = asyncio.ensure_future(request(api))
        second = asyncio.ensure_future(request(api))
        await REAL_SLEEP(0)
        first.cancel()

        assert await second == {"status_code": 0}
        assert first.cancelled()
        assert len(world.pages) == 2


@pytest.mark.asyncio
async def test_nothing_is_replaced_when_recovery_is_off(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2, enable_session_recovery=False)
        await world.browsers[0].close()

        for _ in range(3):
            with pytest.raises(Exception):  # noqa: B017
                await request(api)
        await settle()
        assert len(world.pages) == 2
        assert len(world.browsers) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("stop", ["close_sessions", "stop_playwright"])
async def test_nothing_starts_after_close(world, stop):
    api = TikTokApi()
    await api.create_sessions(num_sessions=2)
    await getattr(api, stop)()

    for _ in range(3):
        with pytest.raises(Exception):  # noqa: B017
            await request(api)
    await settle()
    assert len(world.pages) == 2
    assert len(world.browsers) == 1
    assert api._start_browser is None
    assert api._replace_session is None


@pytest.mark.asyncio
@pytest.mark.parametrize("ticks", range(12))
async def test_closing_during_a_replacement_stops_it(world, ticks):
    api = TikTokApi()
    await api.create_sessions(num_sessions=2)
    await world.browsers[0].close()
    pending = asyncio.ensure_future(request(api))
    for _ in range(ticks):
        await REAL_SLEEP(0)

    await api.close_sessions()
    counts = len(world.pages), len(world.launch_args)
    await asyncio.wait({pending})
    await settle()

    assert (len(world.pages), len(world.launch_args)) == counts
    assert all(browser.closed for browser in world.browsers)
    assert api.sessions == []


@pytest.mark.asyncio
async def test_closing_during_create_sessions_keeps_recovery_off(world):
    api = TikTokApi()

    async def open_page(context):
        page = await context.new_page()
        await api.close_sessions()
        page.gone = None
        return page

    await api.create_sessions(num_sessions=1, page_factory=open_page)

    assert api._start_browser is None
    assert api._replace_session is None


@pytest.mark.asyncio
async def test_an_empty_response_does_not_replace_the_session(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        before = list(api.sessions)
        world.answers = [""]

        with pytest.raises(EmptyResponseException):
            await request(api)
        await settle()
        assert api.sessions == before
        assert len(world.pages) == 2


@pytest.mark.asyncio
async def test_a_blocked_request_does_not_replace_the_session(world):
    def blocked(page):
        raise tiktok.PlaywrightError("Page.evaluate: Failed to fetch")

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        world.answers = [blocked, blocked, blocked]

        with pytest.raises(Exception, match="No valid sessions"):
            await request(api)
        await settle()
        assert api.sessions == []
        assert len(world.pages) == 2


@pytest.mark.asyncio
async def test_requests_sharing_a_blocked_page_do_not_replace_it(world):
    def blocked(page):
        raise tiktok.PlaywrightError("Page.evaluate: Failed to fetch")

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        world.answers = [blocked]

        await asyncio.gather(*(request(api) for _ in range(5)), return_exceptions=True)
        await settle()
        assert len(world.pages) == 1


@pytest.mark.asyncio
async def test_a_dead_page_leaves_a_shared_context_open(world):
    context = FakeContext(world)
    factory = AsyncMock(return_value=context)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=3, browser_context_factory=factory)
        world.answers = [lambda page: page.crash()]

        assert await request(api, session_index=0) == {"status_code": 0}
        await settle()

        assert not context.closed
        assert factory.await_count == 1
        assert len(world.pages) == 4
        assert all(session.is_valid for session in api.sessions)


@pytest.mark.asyncio
async def test_a_page_that_cannot_open_leaves_a_shared_context_open(world):
    context = FakeContext(world)
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=2, browser_context_factory=AsyncMock(return_value=context)
        )
        world.page_errors = [tiktok.PlaywrightError("no")]
        await api.sessions[0].page.close()

        assert await request(api, session_index=0) == {"status_code": 0}
        assert not context.closed
        assert len(api.sessions) == 2


@pytest.mark.asyncio
async def test_a_dead_shared_context_is_made_again(world):
    contexts = [FakeContext(world), FakeContext(world)]
    factory = AsyncMock(side_effect=contexts)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2, browser_context_factory=factory)
        await contexts[0].close()

        assert await request(api) == {"status_code": 0}
        assert factory.await_count == 2
        assert [session.context for session in api.sessions] == [contexts[1]] * 2


@pytest.mark.asyncio
async def test_a_video_download_waits_for_a_live_session(world, monkeypatch):
    get = MagicMock(return_value=MagicMock(content=b"mp4"))
    monkeypatch.setattr("TikTokApi.api.video.requests.get", get)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        await world.browsers[0].close()
        video = api.video(id="1")
        video.as_dict = {"video": {"downloadAddr": "https://example.com"}}

        assert await video.bytes() == b"mp4"
        assert len(world.browsers) == 2


PROXY = {
    "server": "http://made-up-host:1",
    "username": "made-up-user",
    "password": "made-up-password",
}
SETTINGS = {
    "ms_tokens": ["made-up-token"],
    "cookies": [{"sid": "made-up-cookie"}],
    "context_options": {"extra_http_headers": {"x-key": "made-up-header"}},
    "override_browser_args": ["--key=made-up-argument"],
}


def leaky_error():
    return tiktok.PlaywrightError(
        "BrowserType.launch: failed made-up-user made-up-password made-up-token "
        "made-up-cookie made-up-header --key=made-up-argument http://made-up-host:1 "
        "http://a:made-up-x@host https://www.tiktok.com/?msToken=made-up-query\n"
        "<launching> /chrome --made-up-flag"
    )


class LeakyProvider:
    def __init__(self):
        self.api_key = "made-up-key"

    def __repr__(self):
        return self.api_key

    def get_proxy(self, algorithm):
        return MagicMock(format=lambda kind: dict(PROXY))


@pytest.mark.asyncio
@pytest.mark.parametrize("source", ["proxies", "proxy_provider"])
async def test_secrets_are_never_shown(world, caplog, source):
    caplog.set_level(logging.DEBUG)
    shown = []
    value = [PROXY] if source == "proxies" else LeakyProvider()
    settings = {**SETTINGS, source: value}
    async with TikTokApi(logging_level=logging.DEBUG) as api:
        if source == "proxies":
            world.launch_errors = [leaky_error()]
            with pytest.raises(tiktok.PlaywrightError) as error:
                await api.create_sessions(**settings)
            shown += [str(error.value), repr(error.value), error.value.message]

        world.page_errors = [leaky_error()]
        with pytest.raises(tiktok.PlaywrightError) as error:
            await api.create_sessions(num_sessions=1, **settings)
        shown += [str(error.value), repr(error.value), error.value.message]

        world.page_errors = [leaky_error()]
        with pytest.raises(Exception, match="minimum required") as error:
            await api.create_sessions(
                num_sessions=1, allow_partial_sessions=True, **settings
            )
        shown += [str(error.value), repr(error.value)]

        await api.create_sessions(num_sessions=1, **settings)
        shown += [repr(api), str(api), repr(vars(api)).replace("made-up-key", "")]
        shown += [repr(api.sessions), str(api.get_resource_stats())]
        shown.append(str(await api.health_check()))

        def fail(page):
            raise leaky_error()

        world.answers = [fail]
        with pytest.raises(tiktok.PlaywrightError) as error:
            await api.run_fetch_script(URL, {})
        shown += [str(error.value), repr(error.value)]

        await api.create_sessions(num_sessions=1, **settings)
        world.launch_errors = [leaky_error(), leaky_error()]
        world.page_errors = [leaky_error()]
        await world.browsers[-1].close()
        with pytest.raises(Exception, match="No sessions created") as error:
            await request(api)
        shown += [str(error.value), repr(error.value)]

    assert len(caplog.records) > 5
    assert "***" in caplog.text
    assert "made-up" not in caplog.text
    assert "made-up" not in "\n".join(shown)
    assert "made-up" not in json.dumps([str(r.args) for r in caplog.records])
