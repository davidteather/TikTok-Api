from __future__ import annotations

import copy
import copyreg
import functools
from typing import Any


class Bound:
    def __init_subclass__(cls, **kwargs):
        if public_class(cls) is cls:
            super().__init_subclass__(**kwargs)

    def __reduce_ex__(self, protocol):
        reduced: Any = super().__reduce_ex__(protocol)
        if protocol <= 2 or isinstance(reduced, str):
            return reduced
        new, args, *state = reduced
        split = 1 if args and isinstance(args[0], type) else 0
        return (_Rebuild(new, *args[:split]), args[split:], *state)


class _Rebuild(functools.partial):
    def __reduce__(self):
        return functools.partial, tuple(map(public_class, (self.func, *self.args)))


def public_class(value):
    if isinstance(value, type):
        return vars(value).get("_tiktokapi_public", value)
    return value


def _reduce_class(cls):
    public = public_class(cls)
    return cls.__qualname__ if public is cls else (copy.copy, (public,))


@functools.lru_cache(maxsize=None)
def picklable(metaclass):
    picklable: Any = type(metaclass.__name__, (metaclass,), {})
    copyreg.pickle(picklable, _reduce_class)
    return picklable
