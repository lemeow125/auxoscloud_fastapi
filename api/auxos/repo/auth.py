import logging

from tenacity import retry, stop_after_attempt, wait_fixed

from . import Repo
from .endpoints import Endpoint

logger = logging.getLogger(__name__)


class Auth(Repo):
    """Auth Actions"""

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1), reraise=True)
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
                raise Exception(f"Login Failed: {body}")
        except Exception as e:
            logger.error(e)
            raise
