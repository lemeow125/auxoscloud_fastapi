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
from .errors import AuxsolClientError, RETRYABLE

logger = logging.getLogger(__name__)


class Auth(Repo):
    """Auth Actions"""

    @retry(
        stop=stop_after_attempt(5) | stop_after_delay(30),
        wait=wait_exponential(multiplier=1, min=1),
        retry=retry_if_exception_type(RETRYABLE),
        reraise=True,
    )
    def login(self):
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
            if token:
                self.CONFIG.SESSION.headers.update(
                    {
                        "Authorization": f"Bearer {token}",
                        "token": token,
                        "language": "2",
                    }
                )
            else:
                raise AuxsolClientError(f"Login Failed: {body}")
        except Exception as e:
            logger.error(e)
            raise
