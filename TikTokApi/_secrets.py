from __future__ import annotations

import contextlib
import json
import logging
import re
import types
from collections import deque
from collections.abc import Mapping
from typing import Any
from urllib.parse import quote, quote_plus, unquote

import httpx

MAX_DEPTH = 4
HARMLESS = {"http", "https", "true", "false", "www.tiktok.com"}

logging.getLogger("httpcore.socks").addFilter(
    lambda record: "auth=" not in record.getMessage()
)


def _get(value: Any, name: str, default: Any = None) -> Any:
    try:
        return getattr(value, name, default)
    except Exception:
        return default


def _attributes(value: Any) -> list[str]:
    return [
        *_get(value, "__dict__", {}),
        *(
            name
            for kind in type(value).__mro__
            for name, member in vars(kind).items()
            if isinstance(member, types.MemberDescriptorType)
        ),
    ]


def _class_values(value: Any) -> list:
    return [
        member
        for kind in type(value).__mro__
        for name, member in vars(kind).items()
        if not name.startswith("__")
        and isinstance(member, (str, bytes, dict, list, tuple, set, frozenset, deque))
    ]


def _strings(values: Any) -> set[str]:
    found: set[str] = set()
    seen: set[int] = set()
    queue: list[tuple[Any, int]] = [(values, 0)]
    while queue:
        value, depth = queue.pop()
        if isinstance(value, bytes):
            value = value.decode("latin-1")
        if isinstance(value, str):
            found.add(value)
            continue
        if id(value) in seen or isinstance(
            value, (type, types.ModuleType, logging.Logger)
        ):
            continue
        seen.add(id(value))
        if isinstance(value, Mapping):
            queue += [(item, depth) for item in list(value.values())]
        elif isinstance(value, (list, tuple, set, frozenset, deque)):
            queue += [(item, depth) for item in list(value)]
        elif depth < MAX_DEPTH:
            queue += [(_get(value, name), depth + 1) for name in _attributes(value)]
            queue += [(item, depth + 1) for item in _class_values(value)]
    return found


def _forms(value: str) -> set[str]:
    parts = {
        value,
        value.strip(),
        *re.findall(r"=([^;&\s]+)", value),
        *re.findall(r"^\w+ (\S+)$", value),
    }
    for login in re.findall(
        r"(?:^|://)([^\s@:/]+(?::[^\s@]*)?|[^\s@]*[^\s@/])@", value
    ):
        parts.update(re.split(r"[:/?#\\]", login))
    for host in re.findall(r"://(?:[^\s@]*@)?([^\s/@]+)", value):
        if "tiktok" not in host:
            name = re.sub(r":\d+$", "", host)
            parts.update({host, name})
            with contextlib.suppress(httpx.InvalidURL, UnicodeError):
                sent = httpx.URL(f"http://{name}").raw_host.decode()
                parts.add(sent.rstrip("."))
    return {
        form
        for part in parts
        for form in (
            part,
            unquote(part),
            repr(part)[1:-1],
            ascii(part)[1:-1],
            json.dumps(part)[1:-1],
            quote(part, errors="replace"),
            quote(part, safe="", errors="replace"),
            quote_plus(part, errors="replace"),
        )
        if len(form) > 3 and form not in HARMLESS
    }


def _clean_error(error: BaseException, clean, seen: set[int]) -> None:
    if id(error) in seen:
        return
    seen.add(id(error))
    attributes = {name: _get(error, name) for name in _attributes(error)}
    for nested in [
        *error.args,
        *attributes.values(),
        *getattr(error, "exceptions", ()),
        error.__cause__,
        error.__context__,
    ]:
        if isinstance(nested, BaseException):
            _clean_error(nested, clean, seen)

    def clean_value(value):
        if isinstance(value, str):
            return clean(value)
        if type(value) in (list, tuple):
            return type(value)(clean_value(item) for item in value)
        if type(value) is dict:
            return {key: clean_value(item) for key, item in value.items()}
        return value

    args = tuple(
        arg
        if clean(repr(arg)) == repr(arg) and clean(str(arg)) == str(arg)
        else clean(str(arg))
        for arg in error.args
    )
    if args != error.args:
        BaseException.__setattr__(error, "args", args)
    for name, value in attributes.items():
        with contextlib.suppress(Exception):
            cleaned = clean_value(value)
            if cleaned != value:
                BaseException.__setattr__(error, name, cleaned)


def hide_secrets(error: BaseException, *secrets: Any) -> str:
    try:
        forms = {form for value in _strings(secrets) for form in _forms(value)}
        patterns = [
            re.compile(re.escape(form), re.IGNORECASE)
            for form in sorted(forms, key=len, reverse=True)
        ]

        def clean(text: str) -> str:
            for pattern in patterns:
                text = pattern.sub("***", text)
            text = re.sub(r"<launching>.*", "<launching> ***", text)
            text = re.sub(r"://[^\s/@\"']*@", "://***@", text)
            text = re.sub(r"(://[^\s?#\"']*)[?#][^\s\"']*", r"\1?***", text)
            return re.sub(r"\?[^\s\"'?]*=[^\s\"']*", "?***", text)

        _clean_error(error, clean, set())
        return clean(str(error))
    except Exception:
        with contextlib.suppress(Exception):
            BaseException.__setattr__(error, "args", ("***",))
        return type(error).__name__


@contextlib.contextmanager
def hiding_secrets(*secrets: Any):
    try:
        yield
    except Exception as e:
        hide_secrets(e, *secrets)
        raise
