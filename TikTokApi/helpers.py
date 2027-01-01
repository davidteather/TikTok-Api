from __future__ import annotations

import contextlib
import dataclasses
import random
import re
import threading
import warnings
from typing import Any, Callable, Iterator, TypeVar
from urllib.parse import quote
from urllib.request import getproxies

import httpx
import requests
from requests.utils import resolve_proxies, select_proxy
from urllib3.exceptions import InsecureRequestWarning

from .exceptions import EmptyResponseException, InvalidResponseException


def extract_video_id_from_url(url, headers=None, proxy=None):
    client = _socks_session(proxy) or requests
    url = client.head(
        url=url,
        allow_redirects=True,
        headers=headers,
        timeout=10,
        **_request_options(proxy),
    ).url
    if "@" in url and "/video/" in url:
        return url.split("/video/")[1].split("?")[0]
    else:
        raise TypeError(
            "URL format not supported. Below is an example of a supported url.\n"
            "https://www.tiktok.com/@therock/video/6829267836783971589"
        )


def _clean_proxy(proxy) -> dict[str, Any]:
    if isinstance(proxy, str):
        proxy = {"server": proxy}
    server = ((proxy or {}).get("server") or "").strip()
    if not server:
        return proxy or {}
    scheme, _, address = server.rpartition("://")
    scheme = {"": "http", "socks": "socks5"}.get(scheme.lower(), scheme.lower())
    if proxy.get("username") or proxy.get("password"):
        address = address.rpartition("@")[2]
    return {**proxy, "server": f"{scheme}://{address}"}


def _request_options(proxy) -> dict[str, Any]:
    proxy = _clean_proxy(proxy)
    options: dict[str, Any] = {"proxies": proxy}
    if proxy.get("server"):
        scheme, _, address = proxy["server"].partition("://")
        login = [proxy.get("username") or "", proxy.get("password") or ""]
        if any(login):
            user, password = (
                quote(
                    x if scheme.startswith("socks") else x.encode().decode("latin-1"),
                    safe="",
                )
                for x in login
            )
            address = f"{user}:{password}@{address}"
        server = f"{'socks5h' if scheme == 'socks5' else scheme}://{address}"
        options["proxies"] = {"http": server, "https": server}
    if proxy.get("ignore_https_errors"):
        options["verify"] = False
    return options


class _SocksSession(requests.Session):
    def rebuild_proxies(self, prepared_request, proxies):
        return resolve_proxies(prepared_request, proxies, self.trust_env)


def _socks_session(proxy):
    proxies = {**getproxies(), **_request_options(proxy)["proxies"]}
    if any(re.match("socks.*@", str(x), re.IGNORECASE) for x in proxies.values()):
        return _SocksSession()


_warnings_lock = threading.Lock()
_hiding: list[warnings.catch_warnings] = []


@contextlib.contextmanager
def _hiding_certificate_warnings(proxy):
    if not proxy.get("ignore_https_errors"):
        yield
        return
    with _warnings_lock:
        saved = _hiding[0] if _hiding else warnings.catch_warnings()
        if not _hiding:
            saved.__enter__()
            warnings.simplefilter("ignore", InsecureRequestWarning)
        _hiding.append(saved)
    try:
        yield
    finally:
        with _warnings_lock:
            _hiding.pop()
            if not _hiding:
                saved.__exit__(None, None, None)


def _httpx_proxy(url, proxy):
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


def _read_details(item, model: str) -> Any:
    try:
        import pydantic

        if tuple(map(int, pydantic.VERSION.split(".")[:2])) < (2, 5):
            raise ImportError(f"Pydantic {pydantic.VERSION} is too old")
        from . import models
    except (ImportError, ValueError) as error:
        raise AttributeError(
            "details needs Pydantic 2.5 or later. Install it with: pip install 'TikTokApi[models]'"
        ) from error
    return getattr(models, model).from_raw_data(getattr(item, "as_dict", None))


_Item = TypeVar("_Item")


def _with_details(model: str) -> Callable[[type[_Item]], type[_Item]]:
    def add_details(cls: Any) -> Any:
        def __getattribute__(self, name):
            try:
                return super(cls, self).__getattribute__(name)
            except AttributeError:
                if name != "details" or any(
                    vars(c).keys() & {"details", "__getattr__"}
                    for c in type(self).__mro__
                ):
                    raise
            return _read_details(self, model)

        cls.__getattribute__ = __getattribute__
        return cls

    return add_details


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
