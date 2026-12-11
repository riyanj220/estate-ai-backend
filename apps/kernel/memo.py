"""Reference reads answered once per piece of work.

One assistant turn asks for the same catalogue lists several times, and each ask is a round trip
to the database (over 100 ms when it is far away). Inside `with memo.once():` a function marked
`@memo.remembered` runs once per set of arguments; outside it behaves as always, so nothing is
ever remembered between requests and nothing needs to be invalidated.
"""

import functools
from contextlib import contextmanager
from contextvars import ContextVar

_held: ContextVar[dict | None] = ContextVar("memo", default=None)


@contextmanager
def once():
    if _held.get() is not None:  # already inside one: share it
        yield
        return
    token = _held.set({})
    try:
        yield
    finally:
        _held.reset(token)


def remembered(function):
    """For reads of data that does not change during one request. Arguments must be hashable."""

    @functools.wraps(function)
    def read(*args):
        held = _held.get()
        if held is None:
            return function(*args)
        key = (function, args)
        if key not in held:
            held[key] = function(*args)
        return held[key]

    return read
