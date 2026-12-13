"""Tests for get_battery_reserve_soc."""

from __future__ import annotations

import pytest

from api.auxos import AuxsolClient
from api.auxos.repo.endpoints import Endpoint
from tests.fakes.http import response


def _param(**overrides):
    """A Battery Reserve SOC parameter shaped like the real readset payload."""
    param = {
        "dataItemName": "Battery Reserve SOC",
        "dataItemId": "02028059",
        "paramId": "28059",
        "dataItemValue": None,
        "defaultValue": "70",
        "unit": "%",
        "readBlock": "02028058,3",
        "writeBlock": "02028058,2",
        "paramLastTime": "2026-12-13 17:34:14 (+08:00)",
    }
    param.update(overrides)
    return param


def _wire(http, groups):
    http.add(
        "POST",
        Endpoint.LOGIN,
        lambda **_: response(
            {"code": "AWX-0000", "data": {"access_token": "fake-token"}}
        ),
    )
    http.add(
        "GET",
        Endpoint.PARAMETER_METADATA,
        lambda **_: response({"code": "AWX-0000", "data": groups}),
    )


def test_reads_value_from_default_when_data_item_value_is_null(fake_env, http):
    """The live value arrives in ``defaultValue``; ``dataItemValue`` is null."""
    _wire(http, {"500": [_param()]})

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result == {
        "value": 70,
        "lastSetAt": "2026-12-13 17:34:14 (+08:00)",
    }


def test_prefers_data_item_value_when_populated(fake_env, http):
    """If the API ever fills ``dataItemValue``, it wins over the default."""
    _wire(http, {"500": [_param(dataItemValue="45")]})

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result["value"] == 45


def test_scans_sibling_groups_when_parent_is_not_honoured(fake_env, http):
    """Parameters nested under a different group id are still found."""
    _wire(
        http,
        {
            "500": [{"dataItemName": "SOC Reserve Function", "defaultValue": "1"}],
            "559": [_param()],
        },
    )

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result["value"] == 70


def test_requests_readset_template_for_configured_sn(fake_env, http):
    """The read hits queryParameterDataMeun with paramType=readset."""
    _wire(http, {"500": [_param()]})

    with AuxsolClient() as client:
        client.inverters.get_battery_reserve_soc()
        sn = client.CONFIG.AUXSOL_INVERTER_SN

    gets = [
        c
        for c in http.calls
        if c.method == "GET" and Endpoint.PARAMETER_METADATA in c.url
    ]
    assert len(gets) == 1
    assert gets[0].kwargs["params"]["sn"] == sn
    assert gets[0].kwargs["params"]["paramType"] == "readset"
    assert gets[0].kwargs["params"]["parameterParentId"] == "500"


def test_missing_value_raises_instead_of_returning_a_default(
    fake_env, http, monkeypatch
):
    """No value at all is an error, never a silently fabricated number."""
    # Keep the 10 real attempts; stub only the 1s waits so the suite stays fast.
    monkeypatch.setattr("time.sleep", lambda *_: None)
    _wire(http, {"500": [_param(defaultValue=None)]})

    with AuxsolClient() as client:
        with pytest.raises(ValueError, match="no readable value"):
            client.inverters.get_battery_reserve_soc()
