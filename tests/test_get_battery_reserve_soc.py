"""Tests for get_battery_reserve_soc."""

from __future__ import annotations

import pytest
import responses

from api.auxos import AuxsolClient
from api.auxos.repo.endpoints import Endpoint
from tests.fakes.helpers import ok, query, url_matcher


def battery_param(**overrides):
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


def wire_routes(mock_http, groups):
    """Register the login + parameter-metadata responses for a read."""
    mock_http.add(
        responses.POST,
        url_matcher(Endpoint.LOGIN),
        json=ok({"access_token": "fake-token"}),
    )
    mock_http.add(
        responses.GET,
        url_matcher(Endpoint.PARAMETER_METADATA),
        json=ok(groups),
    )


def test_reads_value_from_default_when_data_item_value_is_null(fake_env, mock_http):
    """The live value arrives in ``defaultValue``; ``dataItemValue`` is null."""
    wire_routes(mock_http, {"500": [battery_param()]})

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result == {
        "value": 70,
        "lastSetAt": "2026-12-13 17:34:14 (+08:00)",
    }


def test_prefers_data_item_value_when_populated(fake_env, mock_http):
    """If the API ever fills ``dataItemValue``, it wins over the default."""
    wire_routes(mock_http, {"500": [battery_param(dataItemValue="45")]})

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result["value"] == 45


def test_scans_sibling_groups_when_parent_is_not_honoured(fake_env, mock_http):
    """Parameters nested under a different group id are still found."""
    wire_routes(
        mock_http,
        {
            "500": [{"dataItemName": "SOC Reserve Function", "defaultValue": "1"}],
            "559": [battery_param()],
        },
    )

    with AuxsolClient() as client:
        result = client.inverters.get_battery_reserve_soc()

    assert result["value"] == 70


def test_requests_readset_template_for_configured_sn(fake_env, mock_http):
    """The read hits queryParameterDataMeun with paramType=readset."""
    wire_routes(mock_http, {"500": [battery_param()]})

    with AuxsolClient() as client:
        client.inverters.get_battery_reserve_soc()
        sn = client.CONFIG.AUXSOL_INVERTER_SN

    gets = [
        c
        for c in mock_http.calls
        if c.request.method == "GET" and Endpoint.PARAMETER_METADATA in c.request.url
    ]
    assert len(gets) == 1
    params = query(gets[0])
    assert params["sn"] == sn
    assert params["paramType"] == "readset"
    assert params["parameterParentId"] == "500"


def test_missing_value_raises_instead_of_returning_a_default(
    fake_env, mock_http, monkeypatch
):
    """No value at all is an error, never a silently fabricated number."""
    # Keep the 10 real attempts; stub only the 1s waits so the suite stays fast.
    monkeypatch.setattr("time.sleep", lambda *_: None)
    wire_routes(mock_http, {"500": [battery_param(defaultValue=None)]})

    with AuxsolClient() as client:
        with pytest.raises(ValueError, match="no readable value"):
            client.inverters.get_battery_reserve_soc()
