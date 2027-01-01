from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import contextvars
import dataclasses
import random
import threading
from fnmatch import fnmatch
from typing import Any, Iterator
from urllib.parse import quote, urlparse
from weakref import WeakValueDictionary

import httpx
import requests
from requests.utils import get_environ_proxies, select_proxy

from .exceptions import EmptyResponseException, InvalidResponseException

_thread_locks: WeakValueDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = (
    WeakValueDictionary()
)


def extract_video_id_from_url(url, headers=None, proxy=None, verify=True):
    url = requests.head(
        url=url,
        allow_redirects=True,
        headers=headers,
        proxies=_requests_proxies(url, proxy),
        timeout=10,
        verify=verify,
    ).url
    if "@" in url and "/video/" in url:
        return url.split("/video/")[1].split("?")[0]
    else:
        raise TypeError(
            "URL format not supported. Below is an example of a supported url.\n"
            "https://www.tiktok.com/@therock/video/6829267836783971589"
        )


async def _in_thread(function, *args, **kwargs):
    future: concurrent.futures.Future = concurrent.futures.Future()
    future.set_running_or_notify_cancel()

    def run():
        try:
            future.set_result(function(*args, **kwargs))
        except BaseException as error:
            future.set_exception(error)

    async with _thread_locks.setdefault(asyncio.get_running_loop(), asyncio.Lock()):
        context = contextvars.copy_context()
        threading.Thread(target=context.run, args=(run,), daemon=True).start()
        return await asyncio.wrap_future(future)


def _proxy_for(url, proxy) -> dict[str, Any]:
    if isinstance(proxy, str):
        return {"server": proxy}
    for rule in ((proxy or {}).get("bypass") or "").lower().split(","):
        rule = rule.strip()
        pattern = f"*{rule}" if rule.startswith(".") else rule
        if rule and fnmatch(urlparse(url).hostname or "", pattern):
            return {}
    return proxy or {}


def _requests_proxies(url, proxy) -> dict[str, Any]:
    proxy = _proxy_for(url, proxy)
    server = (proxy.get("server") or "").strip()
    if not server:
        return proxy
    scheme, _, address = server.rpartition("://")
    login = [proxy.get("username") or "", proxy.get("password") or ""]
    if any(login):
        user, password = (quote(x.encode().decode("latin-1"), safe="") for x in login)
        address = f"{user}:{password}@{address.rpartition('@')[2]}"
    scheme = {"": "http", "socks5": "socks5h"}.get(scheme.lower(), scheme)
    return {"http": f"{scheme}://{address}", "https": f"{scheme}://{address}", **proxy}


def _httpx_proxy(url, proxy):
    proxy = {**get_environ_proxies(url), **_proxy_for(url, proxy)}
    server = (proxy.get("server") or select_proxy(url, proxy) or "").strip()
    if not server:
        return None
    auth = (proxy.get("username") or "", proxy.get("password") or "")
    with contextlib.suppress(ValueError, httpx.InvalidURL):
        return httpx.Proxy(
            server if "://" in server else f"http://{server}",
            auth=auth if any(auth) else None,
        )
    raise ValueError(
        "The proxy address is not valid. Use http://host:port, https://host:port or socks5://host:port."
    )


def random_choice(choices: list | None):
    """Return a random choice from a list, or None if the list is empty"""
    if choices is None or len(choices) == 0:
        return None
    return random.choice(choices)


def requests_cookie_to_playwright_cookie(req_c):
    c = {
        "name": req_c.name,
        "value": req_c.value,
        "domain": req_c.domain,
        "path": req_c.path,
        "secure": req_c.secure,
    }
    if req_c.expires:
        c["expires"] = req_c.expires
    return c


def _get_data(response, key, found=0):
    data = response.get(key)
    error_code = response.get("statusCode") or response.get("status_code")
    if error_code and not data and not found:
        raise InvalidResponseException(
            response,
            "TikTok returned an error. This may not exist or may not be public.",
            error_code=error_code,
        )
    return data


@dataclasses.dataclass
class _Pages:
    count: int
    cursor: Any = None
    found: int = 0
    empty_pages: int = 0
    has_more: bool = True

    def wants_more(self) -> bool:
        return self.has_more and self.found < self.count

    def read(
        self, response: dict[str, Any] | None, items_key: str, has_more_key: str
    ) -> Iterator[Any]:
        if response is None:
            raise InvalidResponseException(
                response, "TikTok returned an invalid response."
            )

        items = _get_data(response, items_key, self.found) or []
        for item in items:
            yield item
            self.found += 1
            if self.found >= self.count:
                return

        self.has_more = bool(self.found and response.get(has_more_key))
        if not self.has_more:
            return

        self.empty_pages = 0 if items else self.empty_pages + 1
        if self.empty_pages == 5:
            raise EmptyResponseException(
                response,
                f"TikTok sent 5 empty pages in a row but says there are more. You already got {self.found} items from this list.",
            )
        self.cursor = response.get("cursor")
