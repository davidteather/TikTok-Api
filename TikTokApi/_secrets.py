from __future__ import annotations

import contextlib
import json
import logging
import re
import types
from typing import Any
from urllib.parse import quote, quote_plus, unquote

MAX_DEPTH = 4
HARMLESS = {"http", "https", "true", "false"}


def _attributes(value: Any) -> list[str]:
    return [
        *getattr(value, "__dict__", {}),
        *(
            name
            for kind in type(value).__mro__
            for name, member in vars(kind).items()
            if isinstance(member, types.MemberDescriptorType)
        ),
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
        if isinstance(value, dict):
            queue += [(item, depth) for item in list(value.values())]
        elif isinstance(value, (list, tuple, set, frozenset)):
            queue += [(item, depth) for item in list(value)]
        elif depth < MAX_DEPTH:
            queue += [
                (getattr(value, name, None), depth + 1) for name in _attributes(value)
            ]
    return found


def _forms(value: str) -> set[str]:
    parts = {value, value.strip(), *re.findall(r"=([^;&\s]+)", value)}
    for login in re.findall(r"(?:^|://)([^\s@:/]+(?::[^\s@]*)?)@", value):
        parts.update(re.split(r"[:/]", login))
    for host in re.findall(r"://(?:[^\s@]*@)?([^\s/@]+)", value):
        if "tiktok" not in host:
            parts.add(host)
    return {
        form
        for part in parts
        for form in (
            part,
            unquote(part),
            repr(part)[1:-1],
            ascii(part)[1:-1],
            json.dumps(part)[1:-1],
            quote(part),
            quote(part, safe=""),
            quote_plus(part),
        )
        if len(form) > 3 and form not in HARMLESS
    }


def _clean_error(error: BaseException, clean) -> None:
    def clean_value(value):
        if isinstance(value, str):
            return clean(value)
        if isinstance(value, (list, tuple)) and type(value) in (list, tuple):
            return type(value)(clean_value(item) for item in value)
        return value

    args = tuple(
        arg
        if clean(repr(arg)) == repr(arg) and clean(str(arg)) == str(arg)
        else clean(str(arg))
        for arg in error.args
    )
    if args != error.args:
        error.args = args
    for name in {*_attributes(error), "filename", "filename2", "strerror", "object"}:
        value = getattr(error, name, None)
        cleaned = clean_value(value)
        if cleaned != value:
            with contextlib.suppress(AttributeError, TypeError):
                setattr(error, name, cleaned)


def hide_secrets(error: BaseException, *secrets: Any) -> str:
    try:
        forms = {form for value in _strings(secrets) for form in _forms(value)}
        ordered = sorted(forms, key=len, reverse=True)

        def clean(text: str) -> str:
            for form in ordered:
                text = text.replace(form, "***")
            text = re.sub(r"<launching>.*", "<launching> ***", text)
            text = re.sub(r"://[^\s/@\"']*@", "://***@", text)
            text = re.sub(r"(://[^\s?#\"']*)[?#][^\s\"']*", r"\1?***", text)
            return re.sub(r"\?[^\s\"'?]*=[^\s\"']*", "?***", text)

        queue: list[BaseException | None] = [error]
        seen: set[int] = set()
        while queue:
            current = queue.pop()
            if current is None or id(current) in seen:
                continue
            seen.add(id(current))
            _clean_error(current, clean)
            queue += [current.__cause__, current.__context__]
            queue += getattr(current, "exceptions", ())
        return clean(str(error))
    except Exception:
        return type(error).__name__


@contextlib.contextmanager
def hiding_secrets(*secrets: Any):
    try:
        yield
    except Exception as e:
        hide_secrets(e, *secrets)
        raise
