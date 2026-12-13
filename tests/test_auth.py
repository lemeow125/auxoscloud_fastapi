"""Tests for the token cache and re-authentication."""

from __future__ import annotations

import responses

from api.auxos import AuxsolClient
from api.auxos.repo import auth as auth_module
from api.auxos.repo.endpoints import Endpoint
from tests.fakes.cache import ExplodingCache
from tests.fakes.helpers import calls_of, json_response, ok, url_matcher

AUTH_FAILURE = {"code": "AWX-0400", "msg": "expired", "success": False}


def metadata_ok():
    return ok(
        {
            "500": [
                {
                    "dataItemName": "Battery Reserve SOC",
                    "dataItemValue": None,
                    "defaultValue": "70",
                }
            ]
        }
    )


def test_rejected_token_relogs_once_and_retries(fake_env, mock_http):
    """A cached token the API rejects is replaced, then the call is resent."""
    mock_http.add(
        responses.POST,
        url_matcher(Endpoint.LOGIN),
        json=ok({"access_token": "fake-token", "expires_in": 43200}),
    )

    seen = {"n": 0}

    def metadata(_request):
        seen["n"] += 1
        if seen["n"] == 1:
            return json_response(AUTH_FAILURE)
        return json_response(metadata_ok())

    mock_http.add_callback(
        responses.GET, url_matcher(Endpoint.PARAMETER_METADATA), callback=metadata
    )

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result["value"] == 70
    assert len(calls_of(mock_http, "POST")) == 2
    assert seen["n"] == 2


def test_cached_token_is_reused_across_clients(fake_env, mock_http, monkeypatch):
    """A second client with the same identity reuses the cached token."""
    # Two clients would otherwise get different faker accounts and, correctly,
    # two cache entries. Pin the key so this test is only about reuse.
    monkeypatch.setattr(auth_module, "_cache_key", lambda config: ("same",))

    mock_http.add(
        responses.POST,
        url_matcher(Endpoint.LOGIN),
        json=ok({"access_token": "fake-token", "expires_in": 43200}),
    )
    mock_http.add(
        responses.GET,
        url_matcher(Endpoint.PARAMETER_METADATA),
        json=metadata_ok(),
    )

    for _ in range(2):
        with AuxsolClient() as client:
            client.inverters.get_battery_reserve_soc()

    assert len(calls_of(mock_http, "POST")) == 1


def test_broken_cache_still_gets_its_own_token(fake_env, mock_http, monkeypatch):
    """A dead cache is irrelevant: the client logs in and serves the request."""
    monkeypatch.setattr(auth_module, "_TOKEN_CACHE", ExplodingCache())

    mock_http.add(
        responses.POST,
        url_matcher(Endpoint.LOGIN),
        json=ok({"access_token": "fake-token", "expires_in": 43200}),
    )
    mock_http.add(
        responses.GET,
        url_matcher(Endpoint.PARAMETER_METADATA),
        json=metadata_ok(),
    )

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result["value"] == 70
    assert len(calls_of(mock_http, "POST")) == 1
