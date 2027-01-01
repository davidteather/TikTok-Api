from __future__ import annotations

import asyncio
import dataclasses
import datetime
import json
import logging
import random
from typing import Any, Awaitable, Callable, Optional
from urllib.parse import quote, urlencode, urlparse

from playwright.async_api import (
    BrowserContext,
    Page,
    Playwright,
    ProxySettings,
    TimeoutError,
    async_playwright,
)
from playwright.async_api import Error as PlaywrightError
from proxyproviders import ProxyProvider
from proxyproviders.algorithms import Algorithm
from proxyproviders.models.proxy import ProxyFormat

from . import _bound, _secrets
from .api.comment import Comment
from .api.hashtag import Hashtag
from .api.playlist import Playlist
from .api.search import Search
from .api.sound import Sound
from .api.trending import Trending
from .api.user import User
from .api.video import Video
from .exceptions import (
    EmptyResponseException,
    InvalidJSONException,
)
from .helpers import random_choice
from .stealth import stealth_async


@dataclasses.dataclass
class TikTokPlaywrightSession:
    """A TikTok session using Playwright"""

    context: Any
    page: Any
    proxy: ProxySettings | dict[str, Any] | None = dataclasses.field(
        default=None, repr=False, compare=False
    )
    params: dict | None = dataclasses.field(default=None, repr=False, compare=False)
    headers: dict | None = dataclasses.field(default=None, repr=False, compare=False)
    ms_token: str | None = dataclasses.field(default=None, repr=False, compare=False)
    base_url: str = "https://www.tiktok.com"
    is_valid: bool = True
    _died: bool = dataclasses.field(
        default=False, init=False, repr=False, compare=False
    )
    _ignore_https_errors: bool = dataclasses.field(
        default=False, init=False, repr=False, compare=False
    )
    _secrets: Callable[[], tuple] = dataclasses.field(
        default=tuple, init=False, repr=False, compare=False
    )
    _watched: bool = dataclasses.field(
        default=False, init=False, repr=False, compare=False
    )
    _callers_context: bool = dataclasses.field(
        default=False, init=False, repr=False, compare=False
    )

    def __setattr__(self, name, value):
        new_page = name == "page" and self._watched and value is not self.page
        super().__setattr__(name, value)
        if new_page:
            if self._died:
                self._died = False
                self.is_valid = True
            if hasattr(value, "on"):
                self._watch()

    def _watch(self):
        self._watched = True
        page = self.page

        def on_death(*_):
            if self.is_valid and self.page is page:
                self.is_valid = False
                self._died = True

        page.on("close", on_death)
        page.on("crash", on_death)


_ENDPOINTS = {
    "user": User,
    "video": Video,
    "sound": Sound,
    "hashtag": Hashtag,
    "comment": Comment,
    "trending": Trending,
    "search": Search,
    "playlist": Playlist,
}


class TikTokApi:
    """The main TikTokApi class that contains all the endpoints.

    Example:
        .. code-block:: python

            from TikTokApi import TikTokApi
            api = TikTokApi()
    """

    user = User
    video = Video
    sound = Sound
    hashtag = Hashtag
    comment = Comment
    trending = Trending
    search = Search
    playlist = Playlist

    def __init__(
        self, logging_level: int = logging.WARN, logger_name: str | None = None
    ):
        """
        Create a TikTokApi object.

        Args:
            logging_level (int): The logging level you want to use.
            logger_name (str): The name of the logger you want to use.
        """
        self.sessions = []
        self._session_recovery_enabled = True
        self._start_browser: Callable[[], Awaitable[None]] | None = None
        self._replace_session: (
            Callable[[TikTokPlaywrightSession], Awaitable[None]] | None
        ) = None
        self._recovery_task: asyncio.Task | None = None
        self._replaced: asyncio.Future | None = None
        self._browser_closed = False
        self._known_secrets: Callable[[], tuple] = tuple
        self._cleanup_called = False
        self._auto_cleanup_dead_sessions = True
        self._proxy_provider: Optional[ProxyProvider] = None
        self._proxy_algorithm: Optional[Algorithm] = None

        if logger_name is None:
            logger_name = __name__
        self.__create_logger(logger_name, logging_level)

        User.parent = self
        Video.parent = self
        Sound.parent = self
        Hashtag.parent = self
        Comment.parent = self
        Trending.parent = self
        Search.parent = self
        Playlist.parent = self
        self.__bind_classes()

        self.browser: Any = None
        self.playwright: Playwright | None = None

    def __bind_classes(self):
        for name, endpoint in _ENDPOINTS.items():
            cls = _bound.public_class(vars(self).get(name, getattr(type(self), name)))
            if isinstance(cls, type) and issubclass(cls, endpoint):
                namespace = {
                    "parent": self,
                    "_tiktokapi_public": cls,
                    "__module__": cls.__module__,
                    "__qualname__": cls.__qualname__,
                    "__doc__": cls.__doc__,
                }
                bound = _bound.picklable(type(cls))
                bases = (cls,) if issubclass(cls, _bound.Bound) else (_bound.Bound, cls)
                setattr(self, name, bound(cls.__name__, bases, namespace))

    def __setstate__(self, state):
        attributes, slots = state if isinstance(state, tuple) else (state, None)
        vars(self).update(attributes)
        for name, value in (slots or {}).items():
            setattr(self, name, value)
        self.__bind_classes()

    def __create_logger(self, name: str, level: int = logging.DEBUG):
        """Create a logger for the class."""
        self.logger: logging.Logger = logging.getLogger(name)
        self.logger.setLevel(level)
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def __del__(self):
        """
        Destructor to ensure cleanup happens even if user forgets.

        Warning: This is a safety net. Users should still call close_sessions() explicitly
        in async contexts. This will log a warning if cleanup wasn't called properly.
        """
        if not self._cleanup_called:
            if self.sessions or self.browser or self.playwright:
                self.logger.warning(
                    "TikTokApi object is being destroyed but cleanup was not called. "
                    "Please use 'async with TikTokApi()' or call 'await api.close_sessions()' and "
                    "'await api.stop_playwright()' explicitly to avoid resource leaks. "
                    f"Leaked resources: {len(self.sessions)} sessions, "
                    f"browser={'exists' if self.browser else 'none'}, "
                    f"playwright={'exists' if self.playwright else 'none'}"
                )

    async def __set_session_params(self, session: TikTokPlaywrightSession):
        """Set the session params for a TikTokPlaywrightSession"""
        user_agent = await session.page.evaluate("() => navigator.userAgent")
        language = await session.page.evaluate(
            "() => navigator.language || navigator.userLanguage"
        )
        platform = await session.page.evaluate("() => navigator.platform")
        device_id = str(random.randint(10**18, 10**19 - 1))  # Random device id
        history_len = str(random.randint(1, 10))  # Random history length
        screen_height = str(random.randint(600, 1080))  # Random screen height
        screen_width = str(random.randint(800, 1920))  # Random screen width
        timezone = await session.page.evaluate(
            "() => Intl.DateTimeFormat().resolvedOptions().timeZone"
        )

        session_params = {
            "aid": "1988",
            "app_language": language,
            "app_name": "tiktok_web",
            "browser_language": language,
            "browser_name": "Mozilla",
            "browser_online": "true",
            "browser_platform": platform,
            "browser_version": user_agent,
            "channel": "tiktok_web",
            "cookie_enabled": "true",
            "device_id": device_id,
            "device_platform": "web_pc",
            "focus_state": "true",
            "from_page": "user",
            "history_len": history_len,
            "is_fullscreen": "false",
            "is_page_visible": "true",
            "language": language,
            "os": platform,
            "priority_region": "",
            "referer": "",
            "region": "US",  # TODO: TikTokAPI option
            "screen_height": screen_height,
            "screen_width": screen_width,
            "tz_name": timezone,
            "webcast_language": language,
        }
        session.params = session_params

    def __secrets(self, session: TikTokPlaywrightSession) -> tuple:
        return (
            getattr(session, "ms_token", None),
            getattr(session, "proxy", None),
            getattr(session, "headers", None),
            getattr(session, "_secrets", tuple)(),
        )

    def __hide_secrets(self, error: Exception, session: TikTokPlaywrightSession) -> str:
        return _secrets.hide_secrets(error, *self.__secrets(session))

    async def __close_session(self, session: TikTokPlaywrightSession):
        try:
            if session.page:
                await session.page.close()
        except Exception as e:
            self.logger.debug(f"Error closing page: {self.__hide_secrets(e, session)}")

        shared = (
            getattr(session, "_callers_context", False)
            or session.context is self.browser
            or any(
                other.context is session.context
                for other in self.sessions
                if other is not session
            )
        )
        try:
            if session.context and not shared:
                await session.context.close()
        except Exception as e:
            self.logger.debug(
                f"Error closing context: {self.__hide_secrets(e, session)}"
            )

    async def _is_session_valid(self, session: TikTokPlaywrightSession) -> bool:
        """
        Check if a session is still valid/alive.

        Args:
            session: The session to check

        Returns:
            bool: True if session is valid, False otherwise
        """
        if not session.is_valid:
            return False

        try:
            # Quick validation - try to get page URL
            # This will fail immediately if the page/context/browser is closed
            _ = session.page.url
            return True
        except (PlaywrightError, AttributeError) as e:
            self.logger.warning(
                f"Session validation failed: {self.__hide_secrets(e, session)}"
            )
            session.is_valid = False
            return False

    async def _mark_session_invalid(self, session: TikTokPlaywrightSession):
        """
        Mark a session as invalid and attempt cleanup.

        Args:
            session: The session to mark as invalid
        """
        session.is_valid = False
        await self.__close_session(session)

        if self._replace_session is not None and getattr(session, "_died", False):
            return

        # Immediately remove from sessions list if auto-cleanup is enabled
        # This prevents memory leaks from accumulating dead sessions
        if self._auto_cleanup_dead_sessions:
            self.sessions[:] = [s for s in self.sessions if s is not session]
            self.logger.debug(
                f"Automatically removed dead session from pool. Remaining: {len(self.sessions)}"
            )

    async def _get_valid_session_index(
        self, **kwargs
    ) -> tuple[int, TikTokPlaywrightSession]:
        """
        Get a valid session, with automatic recovery if needed.

        Args:
            session_index (int, optional): Specific session index to use

        Returns:
            tuple: (index, session)

        Raises:
            Exception: If no valid sessions available and recovery fails
        """
        max_attempts = 3

        for attempt in range(max_attempts):
            # First, try to get a valid session
            if kwargs.get("session_index") is not None:
                i = kwargs["session_index"]
                if i < len(self.sessions):
                    session = self.sessions[i]
                    if await self._is_session_valid(session):
                        return i, session
                    else:
                        self.logger.warning(f"Requested session {i} is invalid")
            else:
                # Try to find any valid session
                valid_sessions = []
                for idx, session in enumerate(self.sessions):
                    if await self._is_session_valid(session):
                        valid_sessions.append((idx, session))

                if valid_sessions:
                    if self._replace_session and any(
                        getattr(s, "_died", False) for s in self.sessions
                    ):
                        self.__start_recovery()
                    return random.choice(valid_sessions)

            # No valid sessions found - attempt recovery if enabled
            if self._session_recovery_enabled and attempt < max_attempts - 1:
                self.logger.warning(
                    f"No valid sessions found, attempting recovery (attempt {attempt + 1}/{max_attempts})"
                )
                await self.__wait_for_replacement(kwargs.get("session_index"))
            else:
                break

        raise Exception(
            "No valid sessions available. All sessions appear to be dead. "
            "Please call create_sessions() again or restart the API."
        )

    def __start_recovery(self) -> asyncio.Task:
        if self._recovery_task is None or self._recovery_task.done():
            self._replaced = None
            self._recovery_task = asyncio.create_task(self.__replace_dead_sessions())
        return self._recovery_task

    async def _recover_sessions(self):
        """
        Replace the sessions whose page, context or browser died, and drop the
        ones that stopped working for any other reason.
        """
        await asyncio.wait({self.__start_recovery()})

    async def __wait_for_replacement(self, session_index: int | None):
        recovery = self.__start_recovery()
        while not recovery.done():
            if session_index is None:
                wanted = self.sessions
            else:
                wanted = self.sessions[session_index : session_index + 1]
            if any(getattr(s, "is_valid", True) for s in wanted):
                return
            if self._replaced is None or self._replaced.done():
                self._replaced = asyncio.get_running_loop().create_future()
            await asyncio.wait(
                {recovery, self._replaced}, return_when=asyncio.FIRST_COMPLETED
            )

    async def _pick_session(self, **kwargs) -> tuple[int, Any]:
        known = list(self.sessions)
        try:
            return await self._get_valid_session_index(**kwargs)
        except Exception:
            index = kwargs.get("session_index")
            for i, session in enumerate(known):
                if index in (None, i) and getattr(session, "_died", False):
                    return i, session
            # Fallback to old method for backwards compatibility
            return self._get_session(**kwargs)

    async def __stop_recovery(self):
        self._start_browser = None
        self._replace_session = None
        if self._recovery_task is not None and not self._recovery_task.done():
            self._recovery_task.cancel()
            await asyncio.wait({self._recovery_task})
        self._recovery_task = None

    async def __replace_dead_sessions(self):
        max_attempts = 3
        replace_session = self._replace_session
        start_browser = self._start_browser
        self.sessions[:] = [
            s
            for s in self.sessions
            if getattr(s, "is_valid", True)
            or (replace_session is not None and getattr(s, "_died", False))
        ]
        if replace_session is None or start_browser is None:
            return

        waiting = [s for s in self.sessions if getattr(s, "_died", False)]
        for attempt in range(max_attempts):
            dead = [s for s in self.sessions if getattr(s, "_died", False)]
            if not dead:
                return
            if attempt > 0:
                await asyncio.sleep(2**attempt)
            self.logger.info(
                f"Replacing {len(dead)} dead session(s) (attempt {attempt + 1}/{max_attempts})"
            )
            for session in dead:
                if session._died:
                    await self.__close_session(session)
            try:
                if self._browser_closed:
                    await start_browser()
            except Exception as e:
                self.logger.warning(
                    f"Failed to restart the browser: {type(e).__name__}"
                )
                continue
            await asyncio.gather(
                *(replace_session(session) for session in dead if session._died),
                return_exceptions=True,
            )

        dropped = [
            s for s in waiting if s._died and any(s is other for other in self.sessions)
        ]
        if dropped:
            self.sessions[:] = [
                s for s in self.sessions if not any(s is d for d in dropped)
            ]
            self.logger.warning(
                f"Gave up replacing {len(dropped)} dead session(s) after {max_attempts} attempts"
            )

    async def __create_session(
        self,
        url: str = "https://www.tiktok.com",
        ms_token: str | None = None,
        proxy: dict[str, Any] | ProxySettings | None = None,
        context_options: dict[str, Any] | None = None,
        sleep_after: int = 1,
        cookies: dict[str, Any] | None = None,
        suppress_resource_load_types: list[str] | None = None,
        timeout: int = 30000,
        page_factory: Callable[[BrowserContext], Awaitable[Page]] | None = None,
        browser_context_factory: (
            Callable[[Playwright], Awaitable[BrowserContext]] | None
        ) = None,
        replaces: TikTokPlaywrightSession | None = None,
    ):
        secrets = self._known_secrets
        try:
            """Create a TikTokPlaywrightSession"""
            if ms_token is not None:
                cookies = dict((cookies or {}).items(), msToken=ms_token)

            if self._proxy_provider is not None:
                proxy_obj = self._proxy_provider.get_proxy(self._proxy_algorithm)
                proxy = proxy_obj.format(ProxyFormat.PLAYWRIGHT)

            if browser_context_factory is not None:
                context = self.browser
            else:
                context = await self.browser.new_context(
                    proxy=proxy, **(context_options or {})
                )
            if cookies is not None:
                formatted_cookies = [
                    {"name": k, "value": v, "domain": urlparse(url).netloc, "path": "/"}
                    for k, v in cookies.items()
                    if v is not None
                ]
                await context.add_cookies(formatted_cookies)

            async def _apply_suppression(page):
                if suppress_resource_load_types is None:
                    return
                await page.route(
                    "**/*",
                    lambda route, request: (
                        route.abort()
                        if request.resource_type in suppress_resource_load_types
                        else route.continue_()
                    ),
                )

            if page_factory:
                page = await page_factory(context)
            else:
                page = await context.new_page()
                limit = timeout
                if isinstance(timeout, datetime.timedelta):
                    limit = timeout / datetime.timedelta(milliseconds=1)
                if browser_context_factory is None and (
                    limit == 0 or 30000 < (limit or 0) < 2**31
                ):
                    page.set_default_navigation_timeout(float(limit))
                await stealth_async(page)
                await _apply_suppression(page)
                _ = await page.goto(url)

            if "tiktok" not in page.url:
                _ = await page.goto("https://www.tiktok.com")

            # Get the request headers to the url
            request_headers = None

            def handle_request(request):
                nonlocal request_headers
                request_headers = request.headers

            page.once("request", handle_request)

            if page_factory:
                await _apply_suppression(page)

            page.set_default_navigation_timeout(timeout)

            # by doing this, we are simulate scroll event using mouse to `avoid` bot detection
            x, y = random.randint(0, 50), random.randint(0, 50)
            a, b = random.randint(1, 50), random.randint(100, 200)

            await page.mouse.move(x, y)
            try:
                await page.wait_for_load_state("networkidle")
            except TimeoutError:
                signing = page.evaluate("window.byted_acrawler !== undefined")
                try:
                    ready = await asyncio.wait_for(signing, 5)
                    await asyncio.wait_for(page.mouse.move(a, b), 5)
                except (asyncio.TimeoutError, PlaywrightError):
                    ready = False
                if not ready or request_headers is None:
                    raise
                self.logger.info("TikTok is still loading, continuing anyway")
            else:
                await page.mouse.move(a, b)

            session = TikTokPlaywrightSession(
                context,
                page,
                ms_token=ms_token,
                proxy=proxy,
                headers=request_headers,
                base_url=url,
                is_valid=True,
            )
            session._secrets = secrets
            session._callers_context = browser_context_factory is not None
            session._ignore_https_errors = bool(
                proxy and (context_options or {}).get("ignore_https_errors")
            )
            session._watch()

            if ms_token is None:
                await asyncio.sleep(
                    sleep_after
                )  # TODO: Find a better way to wait for msToken
                cookies = await self.get_session_cookies(session)
                ms_token = cookies.get("msToken")
                session.ms_token = ms_token
                if ms_token is None:
                    self.logger.info(
                        f"Failed to get msToken on session index {len(self.sessions)}, you should consider specifying ms_tokens"
                    )
            await self.__set_session_params(session)
            if replaces is None:
                self.sessions.append(session)
                return
            for i, existing in enumerate(self.sessions):
                if existing is replaces and replaces._died:
                    self.sessions[i] = session
                    if self._replaced is not None and not self._replaced.done():
                        self._replaced.set_result(None)
                    return
            await self.__close_session(session)
        except Exception as e:
            # clean up
            error = _secrets.hide_secrets(e, ms_token, proxy, *secrets())
            self.logger.error(f"Failed to create session: {error}")
            # Cleanup resources if they were partially created
            if "page" in locals():
                try:
                    await page.close()
                except Exception:
                    pass
            if "context" in locals() and browser_context_factory is None:
                try:
                    await context.close()
                except Exception:
                    pass
            raise  # Re-raise the exception after cleanup

    async def create_sessions(
        self,
        num_sessions: int = 5,
        headless: bool = True,
        ms_tokens: str | list[str] | None = None,
        proxies: list[dict[str, Any] | ProxySettings] | None = None,
        proxy_provider: Optional[ProxyProvider] = None,
        proxy_algorithm: Optional[Algorithm] = None,
        sleep_after: int = 1,
        starting_url: str = "https://www.tiktok.com",
        context_options: dict[str, Any] | None = None,
        override_browser_args: list[str] | None = None,
        cookies: list[dict[str, Any]] | None = None,
        suppress_resource_load_types: list[str] | None = None,
        browser: str = "chromium",
        executable_path: str | None = None,
        page_factory: Callable[[BrowserContext], Awaitable[Page]] | None = None,
        browser_context_factory: (
            Callable[[Playwright], Awaitable[BrowserContext]] | None
        ) = None,
        timeout: int = 30000,
        enable_session_recovery: bool = True,
        allow_partial_sessions: bool = False,
        min_sessions: int | None = None,
    ):
        """
        Create sessions for use within the TikTokApi class.

        These sessions are what will carry out requesting your data from TikTok.

        Args:
            num_sessions (int): The amount of sessions you want to create.
            headless (bool): Whether or not you want the browser to be headless.
            ms_tokens (str | list[str]): One msToken or a list of msTokens to use for the sessions, you can get these from your cookies after visiting TikTok.
                                   If you don't provide any, the sessions will try to get them themselves, but this is not guaranteed to work.
            proxies (list): **DEPRECATED - Use proxy_provider instead.** A list of proxies to use for the sessions.
                           This parameter is maintained for backwards compatibility but will be removed in a future version.
            proxy_provider (ProxyProvider | None): A ProxyProvider instance for smart proxy rotation.
                                                   See examples/proxy_provider_example.py for usage examples. Full documentation: https://go.dteather.com/proxyproviders-docs?src=tiktokapi&placement=proxy-docs
            proxy_algorithm (Algorithm | None): Algorithm for proxy selection (RoundRobin, Random, First, or custom) per session.
                                               Only used with proxy_provider. Defaults to RoundRobin if not specified.
            sleep_after (int): The amount of time to sleep after creating a session, this is to allow the msToken to be generated.
            starting_url (str): The url to start the sessions on, this is usually https://www.tiktok.com.
            context_options (dict): Options to pass to the playwright context.
            override_browser_args (list[str]): Command line arguments to pass to the browser.
            cookies (list[dict]): Sets of cookies such as {'name': 'value'}. Each session picks one set at random.
            suppress_resource_load_types (list[str]): Types of resources to suppress playwright from loading, excluding more types will make playwright faster.. Types: document, stylesheet, image, media, font, script, textrack, xhr, fetch, eventsource, websocket, manifest, other.
            browser (str): firefox, chromium, or webkit; default is chromium
            executable_path (str): Path to the browser executable
            page_factory (Callable[[BrowserContext], Awaitable[Page]]) | None: Optional async function for instantiating pages.
            browser_context_factory (Callable[[Playwright], Awaitable[BrowserContext]]) | None: Optional async function for creating browser contexts. When provided, you can choose any browser (chromium/firefox/webkit) inside the factory, and the 'browser' parameter is ignored.
            timeout (int): The timeout in milliseconds for page navigation
            enable_session_recovery (bool): Replace a session whose page, context or browser died, reusing these settings (default: True). A session that TikTok blocks is never replaced. False turns this off.
            allow_partial_sessions (bool): If True, succeed even if some sessions fail to create. If False (default), fail if any session fails
            min_sessions (int | None): Minimum number of sessions required. Only used if allow_partial_sessions=True. If None, defaults to 1.

        Example:
            .. code-block:: python

                from TikTokApi import TikTokApi

                async with TikTokApi() as api:
                    await api.create_sessions(num_sessions=5, ms_tokens=['msToken1', 'msToken2'])

        Proxy Provider Usage:
            For proxy provider examples with different algorithms and configurations,
            see examples/proxy_provider_example.py

        Custom Launchers:
            To set up the browser or page yourself when the session is being created,
            you may use the keyword arguments `browser_context_factory` and `page_factory`.
            These arguments are callable functions that TikTok-Api will use to launch your browser and pages,
            and allow you to perform custom actions on the page before the session is created.
            You can find examples in the test file: tests/test_custom_launchers.py
        """
        if isinstance(ms_tokens, str):
            ms_tokens = [ms_tokens] if ms_tokens else None

        if proxies is not None and proxy_provider is not None:
            raise ValueError(
                "Cannot use both 'proxies' and 'proxy_provider' parameters. "
                "Please use 'proxy_provider' (recommended) or 'proxies' (deprecated)."
            )

        await self.__stop_recovery()
        for session in [s for s in self.sessions if getattr(s, "_died", False)]:
            await self.__close_session(session)
            self.sessions[:] = [s for s in self.sessions if s is not session]
        self._session_recovery_enabled = enable_session_recovery
        self._proxy_provider = proxy_provider
        self._proxy_algorithm = proxy_algorithm
        self._known_secrets = lambda: (
            ms_tokens,
            proxies,
            proxy_provider,
            proxy_algorithm,
            cookies,
            context_options,
            override_browser_args,
        )

        playwright = await async_playwright().start()
        self.playwright = playwright

        async def start_browser():
            nonlocal context_options, override_browser_args, headless
            if browser_context_factory is not None:
                self.browser = await browser_context_factory(playwright)
            elif browser == "chromium":
                context_options = context_options or {}
                if "--ignore-certificate-errors" in (override_browser_args or []):
                    context_options = {"ignore_https_errors": True, **context_options}
                hide_headless = headless and "user_agent" not in context_options
                if headless and override_browser_args is None:
                    override_browser_args = ["--headless=new"]
                    headless = False  # managed by the arg
                self.browser = await playwright.chromium.launch(
                    headless=headless,
                    args=override_browser_args,
                    proxy=random_choice(proxies),
                    executable_path=executable_path,
                )
                if hide_headless:
                    page = await self.browser.new_page()
                    user_agent = await page.evaluate("navigator.userAgent")
                    await page.close()
                    context_options = {
                        **context_options,
                        "user_agent": user_agent.replace("HeadlessChrome", "Chrome"),
                    }
            elif browser == "firefox":
                self.browser = await playwright.firefox.launch(
                    headless=headless,
                    args=override_browser_args,
                    proxy=random_choice(proxies),
                    executable_path=executable_path,
                )
            elif browser == "webkit":
                self.browser = await playwright.webkit.launch(
                    headless=headless,
                    args=override_browser_args,
                    proxy=random_choice(proxies),
                    executable_path=executable_path,
                )
            else:
                raise ValueError("Invalid browser argument passed")

            launched: Any = self.browser

            def on_closed(*_):
                if self.browser is launched:
                    self._browser_closed = True

            self._browser_closed = False
            launched.on(
                "disconnected" if browser_context_factory is None else "close",
                on_closed,
            )

        async def create_session(replaces: TikTokPlaywrightSession | None = None):
            await self.__create_session(
                proxy=random_choice(proxies) if proxy_provider is None else None,
                ms_token=random_choice(ms_tokens),
                url=starting_url,
                context_options=context_options,
                sleep_after=sleep_after,
                cookies=random_choice(cookies),
                suppress_resource_load_types=suppress_resource_load_types,
                timeout=timeout,
                page_factory=page_factory,
                browser_context_factory=browser_context_factory,
                replaces=replaces,
            )

        with _secrets.hiding_secrets(*self._known_secrets()):
            await start_browser()

        # Create sessions concurrently
        # Use return_exceptions only if partial sessions are allowed
        if allow_partial_sessions:
            results = await asyncio.gather(
                *(create_session() for _ in range(num_sessions)),
                return_exceptions=True,
            )

            # Count failures and provide feedback
            failed_count = sum(1 for r in results if isinstance(r, Exception))
            success_count = len(self.sessions)
            minimum_required = min_sessions if min_sessions is not None else 1

            if success_count < minimum_required:
                # Didn't meet minimum requirements
                error_messages = [
                    _secrets.hide_secrets(r, *self._known_secrets())
                    for r in results
                    if isinstance(r, Exception)
                ]
                raise Exception(
                    f"Failed to create minimum required sessions. "
                    f"Created {success_count}/{num_sessions}, needed at least {minimum_required}.\n"
                    f"Errors: {error_messages[:3]}"  # Show first 3 errors
                )
            elif failed_count > 0:
                # Some sessions failed but we have enough - log warning and continue
                self.logger.warning(
                    f"Created {success_count}/{num_sessions} sessions successfully. "
                    f"{failed_count} session(s) failed to create."
                )
                # Log individual errors at debug level
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        error = _secrets.hide_secrets(result, *self._known_secrets())
                        self.logger.debug(f"Session {i} creation failed: {error}")
        else:
            creations = [
                asyncio.ensure_future(create_session()) for _ in range(num_sessions)
            ]
            try:
                await asyncio.gather(*creations)
            except (Exception, asyncio.CancelledError):
                await asyncio.gather(*creations, return_exceptions=True)
                raise

        if enable_session_recovery and self.playwright is playwright:
            self._start_browser = start_browser
            self._replace_session = create_session

    async def close_sessions(self):
        """
        Close all the sessions. Should be called when you're done with the TikTokApi object

        This is called automatically when using the TikTokApi with "with"
        """
        await self.__stop_recovery()
        self._proxy_provider = None
        self._proxy_algorithm = None
        self.logger.debug(f"Closing {len(self.sessions)} sessions...")

        for session in list(self.sessions):
            try:
                if session.page:
                    await session.page.close()
            except Exception as e:
                self.logger.debug(
                    f"Error closing page: {self.__hide_secrets(e, session)}"
                )

            try:
                if session.context:
                    await session.context.close()
            except Exception as e:
                self.logger.debug(
                    f"Error closing context: {self.__hide_secrets(e, session)}"
                )

        self.sessions.clear()

        try:
            if self.browser:
                await self.browser.close()
                self.browser = None
        except Exception as e:
            self.logger.debug(
                f"Error closing browser: {_secrets.hide_secrets(e, *self._known_secrets())}"
            )

        try:
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
        except Exception as e:
            self.logger.debug(
                f"Error stopping playwright: {_secrets.hide_secrets(e, *self._known_secrets())}"
            )

        self._known_secrets = tuple
        self._cleanup_called = True
        self.logger.debug("All sessions and browser resources closed successfully")

    def generate_js_fetch(self, method: str, url: str, headers: dict) -> str:
        """Generate a javascript fetch function for use in playwright"""
        headers_js = json.dumps(headers)
        return f"""
            () => {{
                return new Promise((resolve, reject) => {{
                    fetch('{url}', {{ method: '{method}', headers: {headers_js} }})
                        .then(response => response.text())
                        .then(data => resolve(data))
                        .catch(error => reject(error.message));
                }});
            }}
        """

    def _get_session(self, **kwargs):
        """Get a random session

        DEPRECATED: Use _get_valid_session_index() for better error handling

        Args:
            session_index (int): The index of the session you want to use, if not provided a random session will be used.

        Returns:
            int: The index of the session.
            TikTokPlaywrightSession: The session.
        """
        if len(self.sessions) == 0:
            raise Exception("No sessions created, please create sessions first")

        if kwargs.get("session_index") is not None:
            i = kwargs["session_index"]
        else:
            valid = [
                i for i, s in enumerate(self.sessions) if getattr(s, "is_valid", True)
            ]
            i = random.choice(valid or range(len(self.sessions)))
        return i, self.sessions[i]

    async def set_session_cookies(self, session, cookies):
        """
        Set the cookies for a session

        Args:
            session (TikTokPlaywrightSession): The session to set the cookies for.
            cookies (list[dict]): The cookies to set for the session, in Playwright's format.
        """
        with _secrets.hiding_secrets(cookies, *self.__secrets(session)):
            await session.context.add_cookies(cookies)

    async def get_session_cookies(self, session):
        """
        Get the cookies for a session

        Args:
            session (TikTokPlaywrightSession): The session to get the cookies for.

        Returns:
            dict: The cookies for the session.
        """
        with _secrets.hiding_secrets(*self.__secrets(session)):
            cookies = await session.context.cookies()
        return {cookie["name"]: cookie["value"] for cookie in cookies}

    async def run_fetch_script(self, url: str, headers: dict, **kwargs):
        """
        Execute a javascript fetch function in a session

        Args:
            url (str): The url to fetch.
            headers (dict): The headers to use for the fetch.

        Returns:
            any: The result of the fetch. Seems to be a string or dict
        """
        js_script = self.generate_js_fetch("GET", url, headers)

        _, session = await self._pick_session(**kwargs)

        try:
            result = await session.page.evaluate(js_script)
            return result
        except PlaywrightError as e:
            # Session died during operation
            error = _secrets.hide_secrets(e, headers, *self.__secrets(session))
            self.logger.error(f"Session failed during fetch: {error}")
            await self._mark_session_invalid(session)
            raise

    async def _wait_for_page_signing(self, session: TikTokPlaywrightSession):
        max_attempts = 5
        attempts = 0
        while attempts < max_attempts:
            attempts += 1
            try:
                timeout_time = random.randint(5000, 20000)
                await session.page.wait_for_function(
                    "window.byted_acrawler !== undefined", timeout=timeout_time
                )
                break
            except TimeoutError as e:
                if attempts == max_attempts:
                    raise TimeoutError(
                        f"Failed to load tiktok after {max_attempts} attempts, consider using a proxy"
                    ) from e

                try_urls = [
                    "https://www.tiktok.com/foryou",
                    "https://www.tiktok.com",
                    "https://www.tiktok.com/@tiktok",
                    "https://www.tiktok.com/foryou",
                ]

                with _secrets.hiding_secrets(*self.__secrets(session)):
                    await session.page.goto(random.choice(try_urls))
            except PlaywrightError as e:
                # Session died
                error = self.__hide_secrets(e, session)
                self.logger.error(f"Session died waiting for page signing: {error}")
                await self._mark_session_invalid(session)
                raise

    async def generate_x_bogus(self, url: str, **kwargs):
        """Generate the X-Bogus header for a url"""
        _, session = await self._pick_session(**kwargs)

        await self._wait_for_page_signing(session)

        try:
            result = await session.page.evaluate(
                f'() => {{ return window.byted_acrawler.frontierSign("{url}") }}'
            )
            return result
        except PlaywrightError as e:
            # Session died during operation
            error = self.__hide_secrets(e, session)
            self.logger.error(f"Session died during x-bogus evaluation: {error}")
            await self._mark_session_invalid(session)
            raise

    async def sign_url(self, url: str, **kwargs):
        """Sign a url"""
        # TODO: Would be nice to generate msToken here

        # Add X-Bogus to url
        x_bogus = (await self.generate_x_bogus(url, **kwargs)).get("X-Bogus")
        if x_bogus is None:
            raise Exception("Failed to generate X-Bogus")

        if "?" in url:
            url += "&"
        else:
            url += "?"
        url += f"X-Bogus={x_bogus}"

        return url

    async def make_request(
        self,
        url: str,
        headers: dict | None = None,
        params: dict | None = None,
        retries: int = 3,
        exponential_backoff: bool = True,
        **kwargs,
    ):
        """
        Makes a request to TikTok through a session.

        Args:
            url (str): The url to make the request to. End it with a slash, or TikTok's page won't sign the request.
            headers (dict): The headers to use for the request.
            params (dict): The params to use for the request. Pass an empty dict if you have none.
            retries (int): The total attempts for invalid JSON, or for a session that breaks during the request. Empty responses are not retried.
            exponential_backoff (bool): Whether or not to use exponential backoff when retrying the request.
            session_index (int): The index of the session you want to use, if not provided a random session will be used.

        Returns:
            dict: The json response from TikTok. It can be an error from TikTok, so check status_code.

        Raises:
            EmptyResponseException: If TikTok refuses the request.
            Exception: If the request fails.
        """
        i, session = await self._pick_session(**kwargs)
        already_dead = getattr(session, "_died", False)

        params = {**(session.params or {}), **(params or {})}

        if headers is not None:
            headers = {**(session.headers or {}), **headers}
        else:
            headers = session.headers or {}

        params = {k: v for k, v in params.items() if k not in ("msToken", "X-Bogus")}
        request_url = f"{url}?{urlencode(params, safe='=', quote_via=quote)}"
        try:
            await self._wait_for_page_signing(session)
        except PlaywrightError:
            if (
                already_dead
                or self._replace_session is None
                or not getattr(session, "_died", False)
            ):
                raise
            i, session = await self._pick_session(**kwargs)
            await self._wait_for_page_signing(session)

        retry_count = 0
        while retry_count < retries:
            retry_count += 1
            try:
                if not getattr(session, "is_valid", True):
                    i, session = await self._pick_session(**kwargs)
                    await self._wait_for_page_signing(session)
                i = next((n for n, s in enumerate(self.sessions) if s is session), i)
                result = await self.run_fetch_script(
                    request_url, headers=headers, session_index=i
                )

                if result is None:
                    raise Exception("TikTokApi.run_fetch_script returned None")

                if result == "":
                    raise EmptyResponseException(
                        result,
                        "TikTok returned an empty response. They are detecting you're a bot. Wait a few minutes and try again, or consider using a proxy. See https://davidteather.github.io/TikTok-Api/troubleshooting.html",
                    )

                try:
                    data = json.loads(result)
                    if data.get("status_code") != 0:
                        self.logger.error(f"Got an unexpected status code: {data}")
                    return data
                except json.decoder.JSONDecodeError as e:
                    if retry_count == retries:
                        self.logger.error(f"Failed to decode json response: {result}")
                        raise InvalidJSONException(
                            result, "TikTok returned invalid JSON."
                        ) from e

                    self.logger.info(
                        f"Failed a request, retrying ({retry_count}/{retries})"
                    )
                    if exponential_backoff:
                        await asyncio.sleep(2**retry_count)
                    else:
                        await asyncio.sleep(1)
            except PlaywrightError as e:
                # Session died during request
                error = self.__hide_secrets(e, session)
                self.logger.error(f"Playwright error during request: {error}")

                if retry_count < retries:
                    self.logger.info(
                        f"Retrying with a new session ({retry_count}/{retries})"
                    )
                    # Get a new valid session for the retry
                    try:
                        i, session = await self._get_valid_session_index(**kwargs)
                        await self._wait_for_page_signing(session)
                    except Exception as session_error:
                        self.logger.error(
                            f"Failed to get valid session: {session_error}"
                        )
                        raise
                else:
                    raise

    async def stop_playwright(self):
        """
        Stop the playwright browser.

        Note: It's better to use close_sessions() which calls this automatically.
        """
        await self.__stop_recovery()
        try:
            if self.browser:
                await self.browser.close()
                self.browser = None
        except Exception as e:
            self.logger.debug(
                f"Error closing browser: {_secrets.hide_secrets(e, *self._known_secrets())}"
            )

        try:
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
        except Exception as e:
            self.logger.debug(
                f"Error stopping playwright: {_secrets.hide_secrets(e, *self._known_secrets())}"
            )

    async def get_session_content(self, url: str, **kwargs):
        """Get the HTML of the page the session has open. The url is not used."""
        _, session = await self._pick_session(**kwargs)

        try:
            return await session.page.content()
        except PlaywrightError as e:
            error = self.__hide_secrets(e, session)
            self.logger.error(f"Session died during get_session_content: {error}")
            await self._mark_session_invalid(session)
            raise

    def get_resource_stats(self) -> dict:
        """
        Get statistics about current resource usage.

        Useful for monitoring and detecting potential memory leaks.

        Returns:
            dict: Statistics including session count, browser status, etc.
        """
        valid_sessions = sum(1 for s in self.sessions if s.is_valid)
        invalid_sessions = len(self.sessions) - valid_sessions

        return {
            "total_sessions": len(self.sessions),
            "valid_sessions": valid_sessions,
            "invalid_sessions": invalid_sessions,
            "has_browser": self.browser is not None,
            "has_playwright": self.playwright is not None,
            "cleanup_called": self._cleanup_called,
            "auto_cleanup_enabled": self._auto_cleanup_dead_sessions,
            "recovery_enabled": self._session_recovery_enabled,
        }

    async def health_check(self) -> dict:
        """
        Perform a health check on all resources.

        This actively validates all sessions and returns detailed health info.
        Useful for monitoring and debugging.

        Returns:
            dict: Health check results
        """
        health = self.get_resource_stats()

        # Actively validate all sessions
        session_health = []
        for i, session in enumerate(self.sessions):
            is_valid = await self._is_session_valid(session)
            session_health.append(
                {
                    "index": i,
                    "valid": is_valid,
                    "marked_valid": session.is_valid,
                }
            )

        health["session_details"] = session_health
        health["healthy_sessions"] = sum(1 for s in session_health if s["valid"])

        # Check for potential leaks
        if health["invalid_sessions"] > 0 and not self._auto_cleanup_dead_sessions:
            health["warning"] = (
                f"{health['invalid_sessions']} invalid sessions accumulating (auto-cleanup disabled)"
            )

        return health

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        """Ensure cleanup happens when exiting context manager"""
        await self.close_sessions()
        # stop_playwright is already called by close_sessions, but call it again for safety
        if not self._cleanup_called:
            await self.stop_playwright()
