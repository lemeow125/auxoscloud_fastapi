"""Tests for set_battery_reserve_soc."""

from __future__ import annotations

import re

import pytest
import requests
import responses

from api.auxos import AuxsolClient
from api.auxos.repo.endpoints import Endpoint
from tests.fakes.helpers import (calls_of, json_body, json_response, ok,
                                 url_matcher)


def wire_routes(mock_http, *, send=None):
    """Register login, metadata, timezone and the SOC write for a write."""
    mock_http.add(
        responses.POST,
        url_matcher(Endpoint.LOGIN),
        json=ok({"access_token": "fake-token"}),
    )
    mock_http.add(
        responses.GET,
        url_matcher(Endpoint.PARAMETER_METADATA),
        json=ok(
            {
                "400": [
                    {
                        "dataItemName": "Battery Reserve SOC",
                        "dataItemValue": "20",
                        "unit": "%",
                    }
                ]
            }
        ),
    )
    mock_http.add(
        responses.GET,
        url_matcher(Endpoint.INVERTER_BY_SN),
        json=ok({"timeZone": "+08:00"}),
    )
    if send:
        mock_http.add_callback(
            responses.PUT, url_matcher(Endpoint.PARAMETER_SEND), callback=send
        )
    else:
        mock_http.add(
            responses.PUT,
            url_matcher(Endpoint.PARAMETER_SEND),
            json=ok({"ok": True}),
        )


def test_happy_path_sends_expected_soc_payload(fake_env, mock_http):
    """SOC write hits parameterSendV1 with the value and a tz-formatted time."""
    wire_routes(mock_http)

    with AuxsolClient() as client:
        result = client.inverters.set_battery_reserve_soc(35)
        sn = client.CONFIG.AUXSOL_INVERTER_SN

    assert result["code"] == "AWX-0000"

    puts = calls_of(mock_http, "PUT")
    assert len(puts) == 1
    payload = json_body(puts[0])
    assert payload["sn"] == sn
    assert payload["sendType"] == "set"

    param = payload["parameterDataNew"][0]
    assert param["dataItemName"] == "Battery Reserve SOC"
    assert param["dataItemValue"] == "35"
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \(\+08:00\)",
        param["paramLastTime"],
    ), param["paramLastTime"]


def test_retry_causes_duplicate_writes(fake_env, mock_http):
    """Two timeouts on the PUT mean the non-idempotent write fires three times."""
    attempts = {"n": 0}

    def flaky_send(_request):
        attempts["n"] += 1
        if attempts["n"] <= 2:
            return requests.Timeout("simulated upstream timeout")
        return json_response(ok({"ok": True}))

    wire_routes(mock_http, send=flaky_send)

    with AuxsolClient() as client:
        client.inverters.set_battery_reserve_soc(35)

    puts = calls_of(mock_http, "PUT")
    assert attempts["n"] == 3
    assert len(puts) == 3


def test_server_error_raises_after_retry_budget(fake_env, mock_http, monkeypatch):
    """AWX-500 on the write raises after the 10-attempt safety net."""
    # Keep the 10 real attempts; stub only the 1s waits so the suite stays fast.
    monkeypatch.setattr("time.sleep", lambda *_: None)

    attempts = {"n": 0}

    def rejected_send(_request):
        attempts["n"] += 1
        return json_response({"code": "AWX-500", "msg": "server bad", "data": None})

    wire_routes(mock_http, send=rejected_send)

    with AuxsolClient() as client:
        with pytest.raises(Exception) as exc:
            client.inverters.set_battery_reserve_soc(35)

    assert "AWX-500" in str(exc.value)
    puts = calls_of(mock_http, "PUT")
    assert attempts["n"] == 10
    assert len(puts) == 10
