import logging

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    stop_after_delay,
    wait_exponential,
)

from . import Repo
from .endpoints import Endpoint
from .errors import RETRYABLE

logger = logging.getLogger(__name__)


class Analytics(Repo):
    """Analytics Actions"""

    @retry(
        stop=stop_after_attempt(5) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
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

    @retry(
        stop=stop_after_attempt(5) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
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
