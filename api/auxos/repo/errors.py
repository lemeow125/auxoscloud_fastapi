"""Typed errors so retry policies can tell transient failures from permanent ones."""

import requests


class AuxsolError(Exception):
    """Base error for Auxsol API failures."""


class AuxsolTransientError(AuxsolError):
    """Transient failure (network/server) — safe to retry."""


class AuxsolClientError(AuxsolError):
    """Permanent failure (auth/client) — retrying will not help."""


# Only these are worth retrying; everything else fails fast.
RETRYABLE = (AuxsolTransientError, requests.Timeout, requests.ConnectionError)
