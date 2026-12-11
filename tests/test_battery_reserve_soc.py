"""Blackbox tests for the only hardware-mutating path: set_battery_reserve_soc.

These drive the real entry point end to end: ``AuxsolClient`` builds the config
via ``Config().get_config()``, logs in, and exposes the repo objects. Only the
HTTP boundary (``Session.request``) is faked.
"""

from __future__ import annotations

import re

import pytest
import requests

from api.auxos import AuxsolClient
from tests.fakes.http import response

AUTH_PATH = "/auth/login"
METADATA_PATH = "/analysis/inverterParam/queryParameterDataMeun"
TIMEZONE_PATH = "/archive/inverter/findInverterBySnForView"
SEND_PATH = "/analysis/inverterParam/parameterSendV1"


def _wire(http, *, send=None):
    http.add(
        "POST",
        AUTH_PATH,
        lambda **_: response(
            {"code": "AWX-0000", "data": {"access_token": "fake-token"}}
        ),
    )
    http.add(
        "GET",
        METADATA_PATH,
        lambda **_: response(
            {
                "code": "AWX-0000",
                "data": {
                    "400": [
                        {
                            "dataItemName": "Battery Reserve SOC",
                            "dataItemValue": "20",
                            "unit": "%",
                        }
                    ]
                },
            }
        ),
    )
    http.add(
        "GET",
        TIMEZONE_PATH,
        lambda **_: response({"code": "AWX-0000", "data": {"timeZone": "+08:00"}}),
    )
    http.add(
        "PUT",
        SEND_PATH,
        send or (lambda **_: response({"code": "AWX-0000", "data": {"ok": True}})),
    )


def test_happy_path_sends_expected_soc_payload(fake_env, http):
    """SOC write hits parameterSendV1 with the value and a tz-formatted time."""
    _wire(http)

    with AuxsolClient() as client:
        result = client.inverters.set_battery_reserve_soc(35)
        sn = client.CONFIG.AUXSOL_INVERTER_SN

    assert result["code"] == "AWX-0000"

    puts = [c for c in http.calls if c.method == "PUT"]
    assert len(puts) == 1
    payload = puts[0].kwargs["json"]
    assert payload["sn"] == sn
    assert payload["sendType"] == "set"

    param = payload["parameterDataNew"][0]
    assert param["dataItemName"] == "Battery Reserve SOC"
    assert param["dataItemValue"] == "35"
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \(\+08:00\)",
        param["paramLastTime"],
    ), param["paramLastTime"]


def test_retry_causes_duplicate_writes(fake_env, http):
    """Two timeouts on the PUT mean the non-idempotent write fires three times."""
    attempts = {"n": 0}

    def flaky_send(**_):
        attempts["n"] += 1
        if attempts["n"] <= 2:
            raise requests.Timeout("simulated upstream timeout")
        return response({"code": "AWX-0000", "data": {"ok": True}})

    _wire(http, send=flaky_send)

    with AuxsolClient() as client:
        client.inverters.set_battery_reserve_soc(35)

    puts = [c for c in http.calls if c.method == "PUT"]
    assert attempts["n"] == 3
    assert len(puts) == 3


def test_server_error_raises_after_retry_budget(fake_env, http, monkeypatch):
    """AWX-500 on the write raises after the 10-attempt safety net."""
    # Keep the 10 real attempts; stub only the 1s waits so the suite stays fast.
    monkeypatch.setattr("time.sleep", lambda *_: None)

    attempts = {"n": 0}

    def rejected_send(**_):
        attempts["n"] += 1
        return response({"code": "AWX-500", "msg": "server bad", "data": None})

    _wire(http, send=rejected_send)

    with AuxsolClient() as client:
        with pytest.raises(Exception) as exc:
            client.inverters.set_battery_reserve_soc(35)

    assert "AWX-500" in str(exc.value)
    puts = [c for c in http.calls if c.method == "PUT"]
    assert attempts["n"] == 10
    assert len(puts) == 10
