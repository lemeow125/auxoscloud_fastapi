import logging
import uuid
from datetime import datetime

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

# Menu group holding the battery settings parameters.
BATTERY_PARAM_GROUP = "500"


class Inverter(Repo):
    """Inverter Actions"""

    @retry(
        stop=stop_after_attempt(5) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
    def get_inverter(self):
        try:
            response = self._request(
                "GET",
                Endpoint.INVERTER_BY_PLANT_SN,
                {"sn": self.CONFIG.AUXSOL_INVERTER_SN},
                timeout=3,
            )
            return self._unwrap(response).get("data")
        except Exception as e:
            logger.error(e)
            raise

    def get_inverter_timezone(self):
        """Read the inverter timezone from the archive response."""
        try:
            response = self._request(
                "GET",
                Endpoint.INVERTER_BY_SN,
                {"sn": self.CONFIG.AUXSOL_INVERTER_SN},
                timeout=3,
            )
            data = self._unwrap(response).get("data") or {}
            time_zone = data.get("timeZone")
            if not time_zone:
                raise ValueError("timeZone is missing from inverter archive response")
            return self._parse_timezone(time_zone)
        except Exception as e:
            logger.error(e)
            raise

    # Broken right now Auxsol-side
    @retry(
        stop=stop_after_attempt(5) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
    def get_inverter_details(self):
        try:
            response = self._request(
                "GET",
                Endpoint.PLANT_DETAIL,
                {"sn": self.CONFIG.AUXSOL_INVERTER_SN},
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
    def get_battery_reserve_soc(self):
        """Read the current Battery Reserve SOC."""
        param = self._get_parameter_metadata(
            "Battery Reserve SOC", parent_id=BATTERY_PARAM_GROUP
        )

        raw_value = param.get("dataItemValue")
        if raw_value in (None, ""):
            raw_value = param.get("defaultValue")
        if raw_value in (None, ""):
            raise ValueError("Battery Reserve SOC has no readable value")

        return {
            "value": self._coerce_number(raw_value),
            "lastSetAt": param.get("paramLastTime"),
        }

    @retry(
        stop=stop_after_attempt(10) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
    def set_battery_reserve_soc(self, value: int):
        """Set Battery Reserve SOC using live metadata."""
        param_def = self._get_parameter_metadata(
            "Battery Reserve SOC", parent_id=BATTERY_PARAM_GROUP
        )

        param = param_def.copy()
        param["dataItemValue"] = str(value)
        param["paramLastTime"] = self._format_api_datetime(
            datetime.now(self.get_inverter_timezone())
        )

        payload = {
            "sn": self.CONFIG.AUXSOL_INVERTER_SN,
            "batchNo": uuid.uuid4().hex,
            "sendType": "set",
            "parameterDataNew": [param],
        }

        response = self._request(
            "PUT", Endpoint.PARAMETER_SEND, json=payload, timeout=10
        )
        return self._unwrap(response)

