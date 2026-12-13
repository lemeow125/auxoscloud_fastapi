"""Helpers for the HTTP-boundary fake built on ``responses``.

``responses`` intercepts at the ``requests`` adapter layer, so the real
``Session``, ``Repo._request``/``_unwrap`` and tenacity retries all still run.
Only the transport is faked.
"""

from __future__ import annotations

import json
import re
from urllib.parse import parse_qsl, urlsplit

import responses

# Auxsol signals success in the body, not the HTTP status.
AWX_OK = "AWX-0000"


def url_matcher(path: str) -> re.Pattern[str]:
    """Match the full wire URL (host, query and real SN aren't in the template)."""
    static = path.split("{", 1)[0]
    return re.compile(r".*" + re.escape(static) + r".*")


def ok(data: object) -> dict:
    """Auxsol success body: HTTP 200 + code AWX-0000 (errors use AWX-500)."""
    return {"code": AWX_OK, "data": data}


def json_response(body: object, status: int = 200):
    """``responses`` callback return value; callbacks can't use ``json=``."""
    return (status, {"Content-Type": "application/json"}, json.dumps(body))


def calls_of(mock: responses.RequestsMock, method: str) -> list:
    """Filter recorded calls by method (retry tests count PUTs)."""
    return [c for c in mock.calls if c.request.method == method.upper()]


def json_body(call) -> dict:
    """``requests`` stores the outgoing body as a JSON string, not a dict."""
    return json.loads(call.request.body)


def query(call) -> dict:
    """``requests`` folds query params into the URL, not a dict."""
    return dict(parse_qsl(urlsplit(call.request.url).query))
