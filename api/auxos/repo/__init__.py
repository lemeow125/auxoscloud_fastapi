__all__ = ["Auth", "Analytics", "Archive", "Battery", "Inverter"]

from datetime import datetime, timezone, tzinfo


class Repo:
    """Base repo"""

    def __init__(self, CONFIG):
        self.CONFIG = CONFIG

    def _unwrap(self, res) -> dict:
        """Validate the response envelope and return its parsed body."""
        body = res.json() if res.status_code < 400 else None
        if body is None or body.get("code") != "AWX-0000":
            raise Exception(res.text)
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
