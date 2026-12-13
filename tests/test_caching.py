"""Tests for cache behaviour, independent of what the cache stores."""

from __future__ import annotations

from api.auxos.repo import auth as auth_module
from tests.fakes.cache import ExplodingCache


def test_broken_cache_does_not_implode(monkeypatch):
    """A dead backend never reaches the caller; the cache simply misses."""
    monkeypatch.setattr(auth_module, "_TOKEN_CACHE", ExplodingCache())

    assert auth_module._cache_get(("k",)) is None
    auth_module._cache_set(("k",), ("token", 0.0))
    auth_module._cache_drop(("k",))
