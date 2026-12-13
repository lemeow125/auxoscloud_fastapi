import logging

from tenacity import retry, stop_after_attempt, wait_fixed

from . import Repo
from .endpoints import Endpoint

logger = logging.getLogger(__name__)


class Analytics(Repo):
    """Analytics Actions"""

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1), reraise=True)
    def get_analytics(self):
        try:
            response = self._request(
                "GET",
                Endpoint.PLANT_CURRENT_DATA,
                params={"plantId": self.CONFIG.AUXSOL_INVERTER_ID},
                timeout=3,
            )
            return self._unwrap(response).get("data")
        except Exception as e:
            logger.error(e)
            raise

    @retry(stop=stop_after_attempt(10), wait=wait_fixed(1), reraise=True)
    def get_inverter_report(self):
        try:
            response = self._request(
                "GET",
                Endpoint.INVERTER_REPORT,
                params={"sn": self.CONFIG.AUXSOL_INVERTER_SN},
                timeout=3,
            )
            return self._unwrap(response).get("data")
        except Exception as e:
            logger.error(e)
            raise
