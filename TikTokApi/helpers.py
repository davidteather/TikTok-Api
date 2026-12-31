from __future__ import annotations

import contextlib
import random

import httpx
from requests.utils import get_environ_proxies, select_proxy

from .exceptions import EmptyResponseException, InvalidResponseException


def extract_video_id_from_url(url, headers=None, proxy=None):
    with httpx.Client(
        transport=httpx.HTTPTransport(proxy=_httpx_proxy(url, proxy)),
        follow_redirects=True,
    ) as client:
        url = str(client.head(url, headers=headers, timeout=10).url)
    if "@" in url and "/video/" in url:
        return url.split("/video/")[1].split("?")[0]
    else:
        raise TypeError(
            "URL format not supported. Below is an example of a supported url.\n"
            "https://www.tiktok.com/@therock/video/6829267836783971589"
        )


def _httpx_proxy(url, proxy):
    proxy = {**get_environ_proxies(url), **(proxy or {})}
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


def _count_empty_page(response, empty_pages, found):
    if empty_pages == 4:
        raise EmptyResponseException(
            response,
            f"TikTok sent 5 empty pages in a row but says there are more. You already got {found} items from this list.",
        )
    return empty_pages + 1
