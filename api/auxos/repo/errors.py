"""Typed errors so retry policies can tell transient failures from permanent ones."""

import requests

# Auxsol signals a missing/expired token in the body, not the HTTP status.
AUTH_FAILURE_CODE = "AWX-0400"


class AuxsolError(Exception):
    """Base error for Auxsol API failures."""


class AuxsolTransientError(AuxsolError):
    """Transient failure (network/server) - safe to retry."""


class AuxsolClientError(AuxsolError):
    """Permanent failure (auth/client) - retrying will not help."""


class AuxsolAuthError(AuxsolError):
    """The token was rejected - a re-login may fix it, a plain retry will not."""


# Only these are worth retrying; everything else fails fast.
RETRYABLE = (AuxsolTransientError, requests.Timeout, requests.ConnectionError)
