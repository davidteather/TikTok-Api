from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
import traceback
from collections import deque
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from TikTokApi import TikTokApi, tiktok
from TikTokApi._secrets import hide_secrets
from TikTokApi.exceptions import EmptyResponseException, InvalidResponseException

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
        await REAL_SLEEP(0)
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

        with pytest.raises(tiktok.PlaywrightError, match="has been closed"):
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
async def test_a_dead_session_is_not_replaced_when_recovery_is_off(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2, enable_session_recovery=False)
        await api.sessions[0].page.close()

        for _ in range(3):
            assert await request(api) == {"status_code": 0}
        await settle()
        assert len(world.pages) == 2


@pytest.mark.asyncio
async def test_closing_does_not_wait_for_a_stuck_replacement(world):
    opened = []

    async def open_page(context):
        opened.append(context)
        if len(opened) > 1:
            await asyncio.Event().wait()
        return await context.new_page()

    provider = MagicMock()
    api = TikTokApi()
    await api.create_sessions(
        num_sessions=1, page_factory=open_page, proxy_provider=provider
    )
    await api.sessions[0].page.close()
    pending = asyncio.ensure_future(request(api))
    await settle()
    assert len(opened) == 2

    await asyncio.wait_for(api.close_sessions(), 1)
    await asyncio.wait({pending})
    assert api._proxy_provider is None
    assert api._proxy_algorithm is None
    assert api._known_secrets() == ()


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


def cookies_sent(session):
    sent = session.context.add_cookies.await_args.args[0]
    return {cookie["name"]: cookie["value"] for cookie in sent}


@pytest.mark.asyncio
async def test_sessions_sharing_a_cookie_set_keep_their_own_token(world, monkeypatch):
    monkeypatch.setattr(tiktok, "random_choice", lambda items: items and items.pop(0))
    shared = {"sid": "mine"}
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=3, ms_tokens=["a", "b", "c"], cookies=[shared] * 3
        )

        assert sorted(session.ms_token for session in api.sessions) == ["a", "b", "c"]
        for session in api.sessions:
            assert cookies_sent(session) == {"sid": "mine", "msToken": session.ms_token}
        assert shared == {"sid": "mine"}


@pytest.mark.asyncio
async def test_a_replacement_does_not_get_the_token_of_another_session(
    world, monkeypatch
):
    monkeypatch.setattr(tiktok, "random_choice", lambda items: items and items.pop(0))
    shared = {"sid": "mine"}
    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1, ms_tokens=["a", None], cookies=[shared] * 2
        )
        assert cookies_sent(api.sessions[0]) == {"sid": "mine", "msToken": "a"}

        await api.sessions[0].page.close()
        await request(api)

        assert cookies_sent(api.sessions[0]) == {"sid": "mine"}


@pytest.mark.asyncio
async def test_a_video_download_waits_for_a_live_session(world, monkeypatch):
    get = AsyncMock(return_value=MagicMock(content=b"mp4"))
    monkeypatch.setattr("httpx.AsyncClient.get", get)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        await world.browsers[0].close()
        video = api.video(id="1")
        video.as_dict = {"video": {"downloadAddr": "https://example.com"}}

        assert await video.bytes() == b"mp4"
        assert len(world.browsers) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("own_factory", [False, True])
async def test_pages_the_library_was_not_given_stay_open(world, own_factory):
    context = FakeContext(world)
    mine = []

    async def open_page(context):
        return await context.new_page()

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=2,
            browser_context_factory=AsyncMock(return_value=context),
            page_factory=open_page if own_factory else None,
        )

        async def fail(*args):
            mine.append(await context.new_page())
            raise tiktok.PlaywrightError("no")

        new_page = context.new_page

        async def failing_page():
            page = await new_page()
            context.new_page = new_page
            page.mouse.move = fail
            return page

        context.new_page = failing_page
        await api.sessions[0].page.close()

        assert await request(api, session_index=0) == {"status_code": 0}
        still_open = [page for page in context.pages if not page.gone]
        assert len(mine) == 1
        assert {*still_open} == {*mine, *(session.page for session in api.sessions)}


@pytest.mark.asyncio
async def test_a_session_that_dies_late_gets_its_own_attempts(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=3)
        first, second, third = api.sessions
        world.page_errors = [tiktok.PlaywrightError("no")] * 4
        await first.page.close()
        recovery = asyncio.ensure_future(api._recover_sessions())
        for _ in range(50):
            if len(world.page_errors) > 2:
                await REAL_SLEEP(0)
        assert len(world.page_errors) == 2
        await second.page.close()
        await recovery
        assert not any(session is first for session in api.sessions)

        assert await request(api, session_index=0) == {"status_code": 0}
        assert len(api.sessions) == 2
        assert api.sessions[1] is third


@pytest.mark.asyncio
async def test_a_page_that_dies_before_it_can_sign_is_replaced(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        page = api.sessions[0].page

        async def die(*args, **kwargs):
            page.crash()
            raise tiktok.PlaywrightError("Target crashed")

        page.wait_for_function = die
        assert await request(api) == {"status_code": 0}
        assert len(world.pages) == 2


@pytest.mark.asyncio
async def test_a_rejected_second_call_keeps_recovery_on(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        with pytest.raises(ValueError):
            await api.create_sessions(proxies=[{}], proxy_provider=MagicMock())
        await api.sessions[0].page.close()
        assert await request(api) == {"status_code": 0}


@pytest.mark.asyncio
async def test_video_info_waits_for_a_live_session(world, monkeypatch):
    get = AsyncMock(return_value=MagicMock(status_code=500, text=""))
    monkeypatch.setattr("httpx.AsyncClient.get", get)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        await api.sessions[0].page.close()
        video = api.video(id="1")
        video.url = "https://www.tiktok.com/@a/video/1"
        with pytest.raises(InvalidResponseException):
            await video.info()
        assert api.sessions[0].is_valid
        assert len(world.pages) == 2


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
        with pytest.raises(tiktok.PlaywrightError, match="has been closed") as error:
            await request(api)
        shown += [str(error.value), repr(error.value)]

    assert len(caplog.records) > 5
    assert "***" in caplog.text
    assert "made-up" not in caplog.text
    assert "made-up" not in "\n".join(shown)
    assert "made-up" not in json.dumps([str(r.args) for r in caplog.records])


def everything(error):
    lines = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    chain = [error, error.__cause__, error.__context__]
    return "\n".join([lines, *(f"{e} {e!r} {vars(e)}" for e in chain if e is not None)])


class CustomError(Exception):
    def __init__(self, detail):
        super().__init__("failed")
        self.detail = detail

    def __str__(self):
        return str(self.detail)


class Holder:
    pass


class SlottedHolder:
    __slots__ = ("key", "__private")

    def __init__(self, key):
        self.key = None
        self.__private = key


@dataclasses.dataclass
class Account:
    key: str


def hold(kind, secret):
    if kind == "class":
        return type("ClassHolder", (), {"API_KEY": secret})()
    if kind == "deque":
        holder = Holder()
        holder.keys = deque([secret])
        return holder
    if kind == "slots":
        return SlottedHolder(secret)
    if kind == "dataclass":
        return Account(secret)
    holder = Holder()
    holder.client = Holder()
    holder.client.key = secret
    holder.client.owner = holder
    return holder


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["nested", "slots", "dataclass", "class", "deque"])
@pytest.mark.parametrize("partial", [False, True])
async def test_provider_errors_hide_the_provider_key(world, caplog, kind, partial):
    key = "made-up-key"

    class Provider:
        def __init__(self):
            self.inner = hold(kind, key)

        def get_proxy(self, algorithm):
            raise CustomError(f"bad key {key}")

    async with TikTokApi() as api:
        with pytest.raises(Exception) as error:  # noqa: B017
            await api.create_sessions(
                num_sessions=1,
                proxy_provider=Provider(),
                allow_partial_sessions=partial,
            )

    assert partial or isinstance(error.value, CustomError)
    assert "bad key ***" in str(error.value)
    assert key not in everything(error.value)
    assert "made-up" not in caplog.text


@pytest.mark.parametrize(
    "secret, shown",
    [
        ("made-up-key\n", repr("made-up-key\n")),
        ("made/up+key==", "/list?token=made%2Fup%2Bkey%3D%3D"),
        ("made/up+key==", "token made%2Fup%2Bkey%3D%3D"),
        ('made"up\tkey', json.dumps('made"up\tkey')),
        ("http://user:made-up@host:1", "login user:made-up"),
        ("http://user:made/up@host:1", "Failed to parse: 'made'"),
        ("http://user:made#up@host:1", "Failed to parse: 'user:made'"),
        ("http://user:made?up@host:1", "Failed to parse: 'user:made'"),
        ("http://user:made\\up@host:1", "Failed to parse: 'user:made'"),
        ("http://MADE/up@host:1", "Failed to resolve 'made'"),
        ("http://user:pass@made-up-host:1", "Failed to resolve 'made-up-host'"),
        ("http://made-up-host:1", "refused by made-up-host:1"),
        ("--key=made-up", "key made-up"),
        ("sid=made-up; a=b", "cookie made-up"),
        (b"made-up-bytes", "bytes made-up-bytes"),
        ("Bearer made-up", "token made-up"),
        (["\udcff", "made-up"], "key made-up"),
        ("made-up\udcff", "key made-up\udcff"),
    ],
)
def test_every_form_of_a_secret_is_hidden(secret, shown):
    error = RuntimeError(shown)
    text = hide_secrets(error, secret)
    assert "made" not in text
    assert "made" not in everything(error)


def test_errors_that_do_not_use_args_are_cleaned():
    secret = "/made-up/path.json"
    errors = [
        OSError(2, "No such file", secret),
        CustomError(f"cannot read {secret}"),
        UnicodeEncodeError("latin-1", secret, 0, 1, "ordinal not in range"),
        KeyError(secret),
        RuntimeError(OSError(2, "No such file", secret)),
        tiktok.PlaywrightError(f"cannot read {secret}"),
        CustomError({"path": secret}),
    ]
    for error in errors:
        outer = RuntimeError("outer")
        outer.__cause__ = error
        outer.__context__ = OSError(2, "No such file", secret)
        hide_secrets(outer, {"path": secret})
        assert "made-up" not in everything(outer)
        assert "made-up" not in everything(error)


def test_hiding_keeps_the_useful_parts_of_an_error():
    error = tiktok.PlaywrightError(
        "TypeError: no made-up-token at https://www.tiktok.com/@user/video/1"
    )
    setattr(error, "_name" if hasattr(error, "_name") else "name", "TypeError")
    secrets = {"token": "made-up-token", "protocols": ["https"]}
    secrets["self"] = secrets

    assert (
        hide_secrets(error, secrets)
        == error.message
        == "TypeError: no *** at https://www.tiktok.com/@user/video/1"
    )
    assert error.name == "TypeError"


@pytest.mark.asyncio
async def test_a_creation_that_outlives_close_still_hides_its_secrets(world, caplog):
    release = asyncio.Event()
    calls = []

    async def open_page(context):
        calls.append(context)
        if len(calls) == 1:
            raise tiktok.PlaywrightError("no")
        await release.wait()
        raise tiktok.PlaywrightError("bad made-up-cookie")

    api = TikTokApi()
    creation = asyncio.ensure_future(
        api.create_sessions(num_sessions=2, page_factory=open_page, **SETTINGS)
    )
    await settle()
    await api.close_sessions()
    assert api._known_secrets() == ()
    release.set()
    with pytest.raises(tiktok.PlaywrightError, match="no"):
        await creation

    assert "bad ***" in caplog.text
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [ValueError("first"), asyncio.CancelledError()])
async def test_a_failed_creation_waits_for_the_others(world, error):
    calls = []

    async def open_page(context):
        calls.append(context)
        call = len(calls)
        if call == 3:
            raise error
        if call > 1:
            await settle()
        if call == 2:
            raise tiktok.PlaywrightError("second")
        return await FakeContext(world).new_page()

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, page_factory=open_page)
        earlier = api.sessions[0]
        with pytest.raises(type(error)):
            await api.create_sessions(num_sessions=3, page_factory=open_page)
        assert len(api.sessions) == 2
        assert api.sessions[0] is earlier
        for index, session in enumerate(list(api.sessions)):
            assert await request(api, session_index=index) == {"status_code": 0}
            assert session.page.fetches == 1

    await settle()
    await settle()
    assert api.sessions == []
    assert all(page.gone for page in world.pages)


@pytest.mark.asyncio
async def test_a_creation_can_be_dropped_while_sessions_open(world):
    release = asyncio.Event()

    async def open_page(context):
        await release.wait()
        return await context.new_page()

    async with TikTokApi() as api:
        creation = api.create_sessions(num_sessions=2, page_factory=open_page)
        task = asyncio.ensure_future(creation)
        await settle()
        creation.close()
        release.set()
        with pytest.raises(RuntimeError, match="already awaited"):
            await task


@pytest.mark.asyncio
async def test_every_session_method_hides_secrets(world, caplog):
    async def fail(*args, **kwargs):
        raise leaky_error()

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=5, proxies=[PROXY], **SETTINGS)
        old = api.sessions[0]
        await api.create_sessions(num_sessions=0)
        calls = [
            (old.context, "cookies", lambda: api.get_session_cookies(old)),
            (old.context, "add_cookies", lambda: api.set_session_cookies(old, [])),
            (
                old.page,
                "evaluate",
                lambda: api.run_fetch_script(URL, {}, session_index=0),
            ),
        ]
        for target, name, call in calls:
            monkey = getattr(target, name)
            setattr(target, name, fail)
            with pytest.raises(tiktok.PlaywrightError) as error:
                await call()
            setattr(target, name, monkey)
            assert "***" in str(error.value)
            assert "made-up" not in str(error.value)

        for name, call in [
            ("evaluate", lambda: api.generate_x_bogus(URL, session_index=0)),
            ("content", lambda: api.get_session_content(URL, session_index=0)),
            ("wait_for_function", lambda: api.generate_x_bogus(URL, session_index=0)),
        ]:
            setattr(api.sessions[0].page, name, fail)
            with pytest.raises(tiktok.PlaywrightError) as error:
                await call()
            assert "made-up" not in str(error.value)

    assert caplog.text.count("***") > 3
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
async def test_headers_passed_to_a_request_are_hidden(world, caplog):
    def fail(page):
        raise tiktok.PlaywrightError("bad header made-up-header")

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        world.answers = [fail]
        with pytest.raises(Exception):  # noqa: B017
            await request(api, headers={"x-key": "made-up-header"})
    assert "bad header ***" in caplog.text
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("header", ["made-up-key\n", "made-up-kéy€"])
async def test_download_errors_hide_the_session_headers(world, header):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        api.sessions[0].headers = {"x-key": header}
        video = api.video(id="1")
        video.url = "http://127.0.0.1:9/video/1"
        video.as_dict = {"video": {"downloadAddr": "http://127.0.0.1:9/"}}

        async def stream():
            return [chunk async for chunk in await video.bytes(stream=True)]

        for call in (video.info, video.bytes, stream):
            with pytest.raises(Exception) as error:  # noqa: B017
                await call()
            assert "made-up" not in f"{error.value} {error.value!r}"


@pytest.mark.asyncio
async def test_a_stand_in_session_still_works():
    class Session:
        is_valid = True
        page = MagicMock(
            evaluate=AsyncMock(side_effect=tiktok.PlaywrightError("no")),
            close=AsyncMock(),
        )
        context = MagicMock(
            cookies=AsyncMock(return_value=[{"name": "a", "value": "b"}]),
            add_cookies=AsyncMock(),
            close=AsyncMock(),
        )

    api = TikTokApi()
    session = Session()
    api.sessions = [session]
    await api.set_session_cookies(session, [])
    assert await api.get_session_cookies(session) == {"a": "b"}
    with pytest.raises(tiktok.PlaywrightError):
        await api.run_fetch_script(URL, {})
    assert api.sessions == []


@pytest.mark.asyncio
async def test_a_stand_in_session_keeps_its_error_while_recovery_is_on(world):
    class Session:
        is_valid = True
        page = MagicMock(
            evaluate=AsyncMock(side_effect=tiktok.PlaywrightError("no")),
            wait_for_function=AsyncMock(side_effect=tiktok.PlaywrightError("no")),
            close=AsyncMock(),
        )
        context = MagicMock(close=AsyncMock())
        params = headers = None

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        for call in (
            lambda: api.run_fetch_script(URL, {}, session_index=1),
            lambda: request(api, session_index=1),
        ):
            api.sessions.append(Session())
            with pytest.raises(tiktok.PlaywrightError, match="no"):
                await call()
            assert len(api.sessions) == 1


@pytest.mark.asyncio
async def test_closing_hides_the_secrets_of_every_session(world, caplog):
    caplog.set_level(logging.DEBUG)
    api = TikTokApi(logging_level=logging.DEBUG)
    await api.create_sessions(num_sessions=1, proxies=[PROXY], **SETTINGS)
    await api.create_sessions(num_sessions=1)
    session = api.sessions[0]
    session.page.close = AsyncMock(side_effect=leaky_error())
    session.context.close = AsyncMock(side_effect=leaky_error())
    await api.close_sessions()
    assert caplog.text.count("***") > 1
    assert "made-up" not in caplog.text


@pytest.mark.asyncio
async def test_health_check_reports_a_dead_session_when_recovery_is_off(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2, enable_session_recovery=False)
        await api.sessions[0].page.close()
        health = await api.health_check()
        assert [s["valid"] for s in health["session_details"]] == [False, True]


def test_errors_inside_an_error_keep_their_type():
    inner = OSError(2, "No such file", "/made-up/path.json")
    outer = RuntimeError(inner)
    hide_secrets(outer, "/made-up/path.json")
    assert outer.args[0] is inner
    assert "made-up" not in everything(outer)


@pytest.mark.asyncio
async def test_a_bad_video_url_hides_the_session_proxy(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        api.sessions[0].proxy = {"http": "http://user:made/up@host:1"}
        with pytest.raises(Exception) as error:  # noqa: B017
            api.video(url="http://127.0.0.1:9/video/1")
        assert "made" not in f"{error.value} {error.value!r}"


@pytest.mark.asyncio
async def test_a_blocked_page_is_not_replaced_while_waiting_to_sign(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        for session in api.sessions:
            session.page.wait_for_function = AsyncMock(
                side_effect=tiktok.PlaywrightError("navigated away")
            )
        with pytest.raises(tiktok.PlaywrightError, match="navigated away"):
            await request(api)
        await settle()
        assert len(world.pages) == 2
        assert len(api.sessions) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("shared", [False, True])
async def test_a_session_given_a_new_page_keeps_working(world, shared):
    factory = AsyncMock(return_value=FakeContext(world)) if shared else None
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, browser_context_factory=factory)
        session = api.sessions[0]
        await session.page.close()
        assert not session.is_valid
        session.page = await session.context.new_page()

        assert await request(api) == {"status_code": 0}
        await settle()
        assert api.sessions == [session]
        assert session.is_valid
        assert session.page.fetches == 1
        assert not session.page.gone
        assert len(world.pages) == 2

        await session.page.close()
        assert await request(api) == {"status_code": 0}
        assert api.sessions[0] is not session
        assert len(world.pages) == 3


@pytest.mark.asyncio
async def test_closing_the_old_page_of_a_session_keeps_the_session(world):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        session = api.sessions[0]
        old_page = session.page
        session.page = await session.context.new_page()
        await old_page.close()

        assert session.is_valid
        assert await request(api) == {"status_code": 0}
        assert api.sessions[0] is session
        assert session.page.fetches == 1
        assert len(world.pages) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["remove", "new page"])
async def test_a_session_changed_during_its_replacement_is_kept(world, change):
    release = asyncio.Event()
    context = FakeContext(world)

    async def open_page(context):
        if len(world.pages) > 1:
            await release.wait()
        return await context.new_page()

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=2,
            page_factory=open_page,
            browser_context_factory=AsyncMock(return_value=context),
        )
        first, second = api.sessions
        await first.page.close()
        await request(api)
        await settle()
        if change == "remove":
            api.sessions[:] = [second]
            expected = [second]
        else:
            first.page = await context.new_page()
            expected = [first, second]
        release.set()
        await settle()

        assert [*map(id, api.sessions)] == [*map(id, expected)]
        still_open = {page for page in context.pages if not page.gone}
        assert still_open == {session.page for session in expected}


@pytest.mark.asyncio
@pytest.mark.parametrize("kwargs", [{}, {"session_index": 0}])
async def test_a_request_does_not_wait_for_every_replacement(world, kwargs):
    opened = []

    async def open_page(context):
        opened.append(context)
        if len(opened) == 5:
            await asyncio.Event().wait()
        return await context.new_page()

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=3, page_factory=open_page)
        await world.browsers[0].close()

        results = await asyncio.wait_for(
            asyncio.gather(*(request(api, **kwargs) for _ in range(5))), 1
        )
        assert results == [{"status_code": 0}] * 5
        assert len(opened) == 6


@pytest.mark.asyncio
@pytest.mark.parametrize("dies", [0, 1])
async def test_a_session_lost_between_retries_does_not_end_the_request(
    world, monkeypatch, dies
):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=2)
        sessions = list(api.sessions)
        monkeypatch.setattr(tiktok.random, "choice", lambda options: options[-1])
        world.answers = ["not json"]
        sleep = asyncio.sleep

        async def sleep_and_die(seconds):
            monkeypatch.setattr(asyncio, "sleep", sleep)
            world.page_errors = [tiktok.PlaywrightError("no")] * 3
            await sessions[dies].page.close()
            await api._recover_sessions()

        monkeypatch.setattr(asyncio, "sleep", sleep_and_die)
        assert await request(api) == {"status_code": 0}
        assert [*map(id, api.sessions)] == [id(sessions[1 - dies])]


@pytest.mark.asyncio
@pytest.mark.parametrize("still_closing", [False, True])
@pytest.mark.parametrize(
    ("num_sessions", "recovery", "kwargs", "expected"),
    [
        (2, True, {}, "{'status_code': 0}"),
        (2, False, {}, "{'status_code': 0}"),
        (2, True, {"session_index": 0}, "{'status_code': 0}"),
        (2, True, {"session_index": 1}, "IndexError("),
        (1, True, {}, "Exception('No sessions created"),
    ],
)
async def test_a_session_another_request_removed_is_not_used_again(
    world, monkeypatch, still_closing, num_sessions, recovery, kwargs, expected
):
    def blocked(page):
        raise tiktok.PlaywrightError("Page.evaluate: Failed to fetch")

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=num_sessions, enable_session_recovery=recovery
        )
        healthy = list(api.sessions)
        lost = healthy.pop(kwargs.get("session_index", -1))
        monkeypatch.setattr(tiktok.random, "choice", lambda options: options[-1])
        world.answers = ["not json", blocked]
        sleep = asyncio.sleep
        close = lost.context.close
        release = asyncio.Event()
        others = []

        async def slow_close():
            await release.wait()
            await close()

        if still_closing:
            lost.context.close = slow_close

        async def sleep_and_lose(seconds):
            monkeypatch.setattr(asyncio, "sleep", sleep)
            others.append(asyncio.ensure_future(request(api, retries=1, **kwargs)))
            await settle()
            assert others[0].done() is not still_closing
            assert not lost._died

        monkeypatch.setattr(asyncio, "sleep", sleep_and_lose)
        [result] = await asyncio.gather(
            asyncio.wait_for(request(api, **kwargs), 1), return_exceptions=True
        )
        release.set()
        assert repr(result).startswith(expected)
        with pytest.raises(tiktok.PlaywrightError, match="Failed to fetch"):
            await others[0]
        assert [*map(id, api.sessions)] == [*map(id, healthy)]
        for session in healthy:
            page = session.page
            assert page.wait_for_function.await_count == page.fetches


@pytest.mark.asyncio
async def test_a_context_from_an_earlier_factory_stays_open(world):
    context = FakeContext(world)

    def blocked(page):
        raise tiktok.PlaywrightError("Page.evaluate: Failed to fetch")

    async with TikTokApi() as api:
        await api.create_sessions(
            num_sessions=1, browser_context_factory=AsyncMock(return_value=context)
        )
        mine = await context.new_page()
        await api.create_sessions(
            num_sessions=1,
            browser_context_factory=AsyncMock(return_value=FakeContext(world)),
        )
        world.answers = [blocked]
        assert await request(api, session_index=0) == {"status_code": 0}
        assert len(api.sessions) == 1
        assert not context.closed
        assert not mine.gone


@pytest.mark.asyncio
async def test_creating_sessions_again_does_not_revive_dead_ones(world):
    async with TikTokApi() as api:
        for _ in range(3):
            await api.create_sessions(num_sessions=2)
            assert await request(api) == {"status_code": 0}
            await settle()
            assert len(api.sessions) == 2
            await world.browsers[-1].close()


@pytest.mark.asyncio
async def test_video_info_works_when_nothing_can_be_replaced(world, monkeypatch):
    data = {"id": "1", "author": "me"}
    state = json.dumps({"ItemModule": {"1": data}})
    text = f'<script id="SIGI_STATE" type="application/json">{state}</script>'
    request = httpx.Request("GET", "https://www.tiktok.com/@a/video/1")
    get = AsyncMock(return_value=httpx.Response(200, text=text, request=request))
    monkeypatch.setattr("httpx.AsyncClient.get", get)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        context = api.sessions[0].context
        context.add_cookies = AsyncMock(side_effect=tiktok.PlaywrightError(CLOSED))
        world.page_errors = [tiktok.PlaywrightError("no")] * 3
        await api.sessions[0].page.close()
        video = api.video(id="1")
        video.url = "https://www.tiktok.com/@a/video/1"
        assert await video.info() == data
        assert world.page_errors == []


@pytest.mark.asyncio
async def test_video_info_raises_the_cookie_error_when_recovery_is_off(
    world, monkeypatch
):
    state = json.dumps({"ItemModule": {"1": {"id": "1", "author": "me"}}})
    text = f'<script id="SIGI_STATE" type="application/json">{state}</script>'
    request = httpx.Request("GET", "https://www.tiktok.com/@a/video/1")
    get = AsyncMock(return_value=httpx.Response(200, text=text, request=request))
    monkeypatch.setattr("httpx.AsyncClient.get", get)
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, enable_session_recovery=False)
        context = api.sessions[0].context
        context.add_cookies = AsyncMock(side_effect=tiktok.PlaywrightError(CLOSED))
        await context.close()
        video = api.video(id="1")
        video.url = "https://www.tiktok.com/@a/video/1"
        with pytest.raises(tiktok.PlaywrightError, match="has been closed"):
            await video.info()
        assert get.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "call",
    ["make_request", "run_fetch_script", "generate_x_bogus", "sign_url", "content"],
)
async def test_a_failed_recovery_raises_the_playwright_error(world, call):
    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1)
        api.sessions[0].page.content = AsyncMock(
            side_effect=tiktok.PlaywrightError(CLOSED)
        )
        world.launch_errors = [tiktok.PlaywrightError("no")] * 3
        await world.browsers[0].close()
        calls = {
            "make_request": lambda: request(api),
            "run_fetch_script": lambda: api.run_fetch_script(URL, {}),
            "generate_x_bogus": lambda: api.generate_x_bogus(URL),
            "sign_url": lambda: api.sign_url(URL),
            "content": lambda: api.get_session_content(URL),
        }
        with pytest.raises(tiktok.PlaywrightError, match="has been closed"):
            await calls[call]()
        assert world.launch_errors == []


@pytest.mark.asyncio
async def test_a_stand_in_session_needs_no_is_valid():
    class Session:
        page = MagicMock(
            evaluate=AsyncMock(return_value='{"status_code": 0}'),
            wait_for_function=AsyncMock(),
        )
        params = headers = None

    api = TikTokApi()
    api.sessions = [Session()]
    assert await request(api) == {"status_code": 0}


def test_an_error_that_cannot_be_cleaned_is_not_shown():
    class Broken:
        @property
        def __dict__(self):
            raise RuntimeError("unbound")

    class Stubborn(Exception):
        def __setattr__(self, name, value):
            raise ValueError

    error = RuntimeError("bad made-up-key")
    assert hide_secrets(error, Broken(), "made-up-key") == "bad ***"
    assert str(error) == "bad ***"

    class Unprintable:
        def __str__(self):
            raise ValueError

        def __repr__(self):
            return "made-up-key"

    error = RuntimeError(Unprintable())
    assert hide_secrets(error, "made-up-key") == "RuntimeError"
    assert "made-up" not in repr(error)

    error = Stubborn("bad made-up-key")
    hide_secrets(error, "made-up-key")
    assert "made-up" not in str(error)


@pytest.mark.asyncio
async def test_the_proxy_algorithm_is_secret(world):
    class Algorithm:
        token = "made-up-token"

        def select(self, proxies):
            raise RuntimeError("bad made-up-token")

    class Provider:
        def get_proxy(self, algorithm):
            return algorithm.select([])

    async with TikTokApi() as api:
        with pytest.raises(RuntimeError, match=r"bad \*\*\*"):
            await api.create_sessions(
                num_sessions=1, proxy_provider=Provider(), proxy_algorithm=Algorithm()
            )
