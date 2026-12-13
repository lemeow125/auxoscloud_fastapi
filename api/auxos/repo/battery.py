import logging

from tenacity import retry, stop_after_attempt, wait_fixed

from . import Repo
from .endpoints import Endpoint

logger = logging.getLogger(__name__)


class Battery(Repo):
    """Battery Actions"""

    @retry(stop=stop_after_attempt(10), wait=wait_fixed(1), reraise=True)
    def get_battery_details(self):
        try:
            response = self._request(
                "GET",
                Endpoint.INVERTER_REPORT,
                params={"sn": self.CONFIG.AUXSOL_INVERTER_SN},
                timeout=3,
            )
            return self._unwrap(response).get("data").get("batteryData")
        except Exception as e:
            logger.error(e)
            raise
