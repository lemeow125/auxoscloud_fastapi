from api.auxos.repo.analytics import Analytics
from api.auxos.repo.archive import Archive
from api.auxos.repo.auth import Auth
from api.auxos.repo.battery import Battery
from api.auxos.repo.inverter import Inverter
from config import Config


class AuxsolClient:
    def __init__(self):
        self.CONFIG = Config().get_config()
        self.auth = None
        self.analytics = None
        self.archive = None
        self.inverters = None
        self.batteries = None

    def __enter__(self):
        """Create connection and session"""
        try:
            self.auth = Auth(self.CONFIG)
            self.auth.login()
            self.analytics = Analytics(self.CONFIG, auth=self.auth)
            self.archive = Archive(self.CONFIG, auth=self.auth)
            self.inverters = Inverter(self.CONFIG, auth=self.auth)
            self.batteries = Battery(self.CONFIG, auth=self.auth)
            return self
        except BaseException:
            self.CONFIG.SESSION.close()
            raise

    def __exit__(self, exc_type, exc_aval, exc_tb):
        """Close session"""
        self.CONFIG.SESSION.close()
