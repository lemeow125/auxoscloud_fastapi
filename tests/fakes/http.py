"""HTTP-boundary fakes: a recording Session and a real Response factory.

Only the transport is faked. Real request/response objects are used so the
production code path (``_unwrap``, ``res.json()``, ``res.text``) runs unmodified.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

import requests

Handler = Callable[..., requests.Response]


@dataclass
class Call:
    """A single recorded HTTP call."""

    method: str
    url: str
    kwargs: dict[str, Any] = field(default_factory=dict)


def response(body: Any, status_code: int = 200) -> requests.Response:
    """Build a real ``requests.Response`` carrying ``body`` as JSON."""
    resp = requests.Response()
    resp.status_code = status_code
    resp._content = json.dumps(body).encode("utf-8")
    resp.headers["Content-Type"] = "application/json"
    resp.encoding = "utf-8"
    resp.url = "https://fake.invalid/"
    return resp


class FakeSession(requests.Session):
    """Session that records calls and serves canned responses.

    Routes are matched by ``(METHOD, url-substring)``. Any request that does
    not match a route raises, so tests fail loudly on unexpected traffic.
    """

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[Call] = []
        self._routes: list[tuple[str, str, Handler]] = []

    def add(self, method: str, match: str, handler: Handler) -> "FakeSession":
        """Register a handler for ``method`` requests whose URL contains ``match``."""
        self._routes.append((method.upper(), match, handler))
        return self

    def request(self, method, url, **kwargs):  # type: ignore[override]
        method = method.upper()
        self.calls.append(Call(method=method, url=url, kwargs=kwargs))
        for route_method, match, handler in self._routes:
            if route_method == method and match in url:
                return handler(method=method, url=url, **kwargs)
        raise AssertionError(f"Unhandled HTTP call: {method} {url}")
