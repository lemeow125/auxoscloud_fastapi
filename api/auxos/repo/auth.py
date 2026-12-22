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
from .errors import RETRYABLE, AuxsolClientError

logger = logging.getLogger(__name__)

# Cached on (account, base_url) so a region or account switch cannot reuse it.
_TOKEN_CACHE: dict[tuple[str, str], str] = {}


def _cache_key(config) -> tuple[str, str]:
    return (config.AUXSOL_AUTH_USER, config.AUXSOL_BASE_URL)


# The cache is an optimisation: if the backend fails we log in instead of
# failing the request, so a cache outage costs a round trip, not the API.
def _cache_get(key):
    try:
        return _TOKEN_CACHE.get(key)
    except Exception:
        logger.warning("token cache read failed", exc_info=True)
        return None


def _cache_set(key, value) -> None:
    try:
        _TOKEN_CACHE[key] = value
    except Exception:
        logger.warning("token cache write failed", exc_info=True)


def _cache_drop(key) -> None:
    try:
        _TOKEN_CACHE.pop(key, None)
    except Exception:
        logger.warning("token cache delete failed", exc_info=True)


class Auth(Repo):
    """Auth Actions"""

    def _apply_token(self, token: str) -> None:
        self.CONFIG.SESSION.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "token": token,
                "language": "2",
            }
        )

    @retry(
        stop=stop_after_attempt(5) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
    def _authenticate(self) -> str:
        """Log in for real and return the token."""
        try:
            response = self._request(
                "POST",
                Endpoint.LOGIN,
                json={
                    "account": self.CONFIG.AUXSOL_AUTH_USER,
                    "password": self.CONFIG.AUXSOL_AUTH_PASSWORD,
                    "lang": "en-US",
                },
                timeout=3,
            )

            body = self._unwrap(response)
            token = (body.get("data") or {}).get("access_token")
            if not token:
                raise AuxsolClientError(f"Login Failed: {body}")
            return token
        except Exception as e:
            logger.error(e)
            raise

    def login(self, force: bool = False):
        """Make sure the session carries a usable token.

        ``force`` skips the cache, for after the API has rejected our token.
        A cached token that the API later rejects is handled by ``_request``
        re-authenticating, so the cache needs no expiry of its own.
        """
        key = _cache_key(self.CONFIG)
        if not force:
            cached = _cache_get(key)
            if cached:
                self._apply_token(cached)
                return

        token = self._authenticate()
        _cache_set(key, token)
        self._apply_token(token)
