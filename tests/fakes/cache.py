"""Fake cache backends."""

from __future__ import annotations


class ExplodingCache(dict):
    """A cache whose backend raises, like a dead Redis."""

    def get(self, key, default=None):
        raise ConnectionError("cache backend is down")

    def __setitem__(self, key, value):
        raise ConnectionError("cache backend is down")

    def pop(self, key, default=None):
        raise ConnectionError("cache backend is down")
