__all__ = [
    "Auth",
    "Analytics",
    "Archive",
    "Battery",
    "Inverter",
    "Endpoint",
    "AuxsolError",
    "AuxsolTransientError",
    "AuxsolClientError",
]

from datetime import datetime, timezone, tzinfo

from .endpoints import Endpoint
from .errors import AuxsolClientError, AuxsolError, AuxsolTransientError


class Repo:
    """Base repo: shared mechanics for talking to the Auxsol API."""

    def __init__(self, CONFIG):
        self.CONFIG = CONFIG

    def _request(self, method: str, endpoint: Endpoint, path_params=None, **kwargs):
        """Call ``endpoint`` and return the raw response."""
        path = endpoint.format(**(path_params or {}))
        url = f"{self.CONFIG.AUXSOL_BASE_URL}{path}"
        return self.CONFIG.SESSION.request(method, url, **kwargs)

    def _unwrap(self, res) -> dict:
        """Validate the response envelope and return its parsed body.

        Raises a typed error so the retry policy can tell transient
        (server/network) failures from permanent (auth/client) ones.
        """
        if res.status_code >= 500:
            raise AuxsolTransientError(res.text)
        body = res.json() if res.status_code < 400 else None
        if body is None:
            raise AuxsolClientError(res.text)
        code = body.get("code")
        if code != "AWX-0000":
            if code == "AWX-500":
                raise AuxsolTransientError(res.text)
            raise AuxsolClientError(res.text)
        return body

    @staticmethod
    def _parse_timezone(value: str | None) -> tzinfo:
        if not value:
            return timezone.utc

        try:
            parsed = datetime.fromisoformat(f"2000-01-01T00:00:00{value}")
        except (TypeError, ValueError) as e:
            raise ValueError(f"Malformed timeZone: {value}") from e

        return parsed.tzinfo or timezone.utc

    @staticmethod
    def _coerce_number(value):
        """Best-effort numeric parse; leaves non-numeric values untouched."""
        try:
            number = float(value)
        except (TypeError, ValueError):
            return value
        return int(number) if number.is_integer() else number

    @staticmethod
    def _format_api_datetime(value: datetime) -> str:
        """Render a datetime the way the API wants it: 2026-12-13 18:16:28 (+08:00)."""
        value = value.replace(microsecond=0)
        iso_value = value.isoformat(sep=" ")
        return f"{iso_value[:19]} ({iso_value[19:]})"

    def _get_parameter_metadata(
        self, parameter_name: str, parent_id: str, param_type: str = "readset"
    ):
        """
        Fetch a single parameter from the inverter parameter menu.

        ``parameterParentId`` selects a menu group, but the response nests
        several groups side by side (e.g. "500" and "559") and the requested
        parent is not reliably honoured, so every group is scanned.

        The live value is surfaced in ``defaultValue``: ``dataItemValue`` comes
        back null even when a value has been set.
        """
        sn = self.CONFIG.AUXSOL_INVERTER_SN
        params = {
            "parameterParentId": parent_id,
            "paramType": param_type,
            "sn": sn,
        }

        response = self._request(
            "GET", Endpoint.PARAMETER_METADATA, params=params, timeout=10
        )
        data = self._unwrap(response).get("data", {})
        for group in data.values():
            for param in group or []:
                if param.get("dataItemName") == parameter_name:
                    return param
        raise ValueError(f"Parameter '{parameter_name}' not found for inverter {sn}")

