from __future__ import annotations

import contextlib
import dataclasses
import random
import re

import requests
from playwright.async_api import Error as PlaywrightError

from .exceptions import InvalidResponseException


def extract_video_id_from_url(url, headers=None, proxy=None):
    url = requests.head(
        url=url, allow_redirects=True, headers=headers, proxies=proxy, timeout=10
    ).url
    if "@" in url and "/video/" in url:
        return url.split("/video/")[1].split("?")[0]
    else:
        raise TypeError(
            "URL format not supported. Below is an example of a supported url.\n"
            "https://www.tiktok.com/@therock/video/6829267836783971589"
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


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)
    elif dataclasses.is_dataclass(value):
        yield from _strings(vars(value))


def _hide_secrets(error, *secrets):
    values = sorted({v for v in _strings(secrets) if len(v) > 3}, key=len, reverse=True)
    current, seen = error, set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        original = text = str(current)
        for value in values:
            text = text.replace(value, "***")
        text = re.sub(r"<launching>.*", "<launching> ***", text)
        text = re.sub(r"://[^\s/@\"']*@", "://***@", text)
        text = re.sub(r"(://[^\s?#\"']*)[?#][^\s\"']*", r"\1?***", text)
        if text != original:
            if isinstance(current, PlaywrightError):
                PlaywrightError.__init__(current, text)
            else:
                current.args = (text,)
        current = current.__cause__ or current.__context__
    return str(error)


@contextlib.contextmanager
def _hiding_secrets(*secrets):
    try:
        yield
    except Exception as e:
        _hide_secrets(e, *secrets)
        raise
