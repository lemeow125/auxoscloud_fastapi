"""Auxsol API paths.

No HTTP verb: the API is inconsistent about them, so the verb stays next to
the call that makes it. ``{placeholder}`` segments are filled from
``path_params``.
"""

from enum import StrEnum


class Endpoint(StrEnum):
    """A path per endpoint, named the way we talk about the operation."""

    LOGIN = "/auth/login"

    PARAMETER_METADATA = "/analysis/inverterParam/queryParameterDataMeun"
    PARAMETER_SEND = "/analysis/inverterParam/parameterSendV1"

    INVERTER_BY_PLANT_SN = "/archive/inverter/getPlantByInverterSN/{sn}"
    INVERTER_BY_SN = "/archive/inverter/findInverterBySnForView/{sn}"
    PLANT_DETAIL = "/archive/plant/findPlantDetail/{sn}"

    PLANT_CURRENT_DATA = "/analysis/plantReport/queryPlantCurrentDataAll"
    INVERTER_REPORT = "/analysis/inverterReport/findInverterRealTimeInfoBySnV1"
