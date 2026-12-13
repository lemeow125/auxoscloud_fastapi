import logging
from datetime import datetime, timedelta, timezone

from tenacity import retry, stop_after_attempt, wait_fixed

from . import Repo
from .endpoints import Endpoint

logger = logging.getLogger(__name__)


class Archive(Repo):
    """Archive Actions"""

    @retry(stop=stop_after_attempt(10), wait=wait_fixed(1), reraise=True)
    def find_inverter_by_sn_for_view(self, sn: str | None = None):
        sn = sn or self.CONFIG.AUXSOL_INVERTER_SN
        try:
            response = self._request(
                "GET", Endpoint.INVERTER_BY_SN, {"sn": sn}, timeout=3
            )
            return self._unwrap(response).get("data")
        except Exception as e:
            logger.error(e)
            raise

    def get_inverter_health(self, sn: str | None = None):
        data = self.find_inverter_by_sn_for_view(sn)
        last_comm_time = data.get("lastCommTime")
        if not last_comm_time:
            raise ValueError("lastCommTime is missing from inverter archive response")

        try:
            last_comm = datetime.strptime(last_comm_time, "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError) as e:
            raise ValueError(f"Malformed lastCommTime: {last_comm_time}") from e

        last_comm = last_comm.replace(tzinfo=self._parse_timezone(data.get("timeZone")))
        threshold_hours = self.CONFIG.AUXSOL_INVERTER_HEALTH_THRESHOLD_HOURS
        age = datetime.now(timezone.utc) - last_comm.astimezone(timezone.utc)

        return {
            "lastResponded": last_comm.strftime("%Y-%m-%d %I:%M:%S %p"),
            "status": (
                "healthy" if age < timedelta(hours=threshold_hours) else "unhealthy"
            ),
            "thresholdHours": threshold_hours,
        }
