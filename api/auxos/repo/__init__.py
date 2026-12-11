__all__ = ["Auth", "Analytics", "Archive", "Battery", "Inverter"]

from datetime import datetime, timezone, tzinfo


class Repo:
    """Base repo"""

    def __init__(self, CONFIG):
        self.CONFIG = CONFIG

    def _validate(self, res):
        """Raise with the upstream body unless the envelope says success."""
        if res.status_code >= 400 or res.json().get("code") != "AWX-0000":
            raise Exception(res.text)

    @staticmethod
    def _parse_timezone(value: str | None) -> tzinfo:
        if not value:
            return timezone.utc

        try:
            parsed = datetime.fromisoformat(f"2000-01-01T00:00:00{value}")
        except (TypeError, ValueError) as e:
            raise ValueError(f"Malformed timeZone: {value}") from e

        return parsed.tzinfo or timezone.utc
