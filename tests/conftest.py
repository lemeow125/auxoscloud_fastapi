"""Test harness: faker-backed real config + HTTP-boundary fake.

The whole production path runs — ``AuxsolClient`` -> ``Config().get_config()``
-> ``auth.login()`` -> repo method. Only ``requests.Session.request`` is
stubbed, so ``_unwrap``, timezone parsing, payload building and tenacity
retries are all exercised for real.
"""

from __future__ import annotations

import pytest
import requests
from faker import Faker

from config.models import Config as ConfigModel
from config.testing import generate_faker_data

from tests.fakes.http import FakeSession


@pytest.fixture
def fake_env(monkeypatch):
    """Reroute ``os.getenv`` to seeded faker values for every config field."""
    Faker.seed(0)

    def getenv(name, default=None):
        field_name = name[len("BACKEND_") :] if name.startswith("BACKEND_") else name
        field_info = ConfigModel.model_fields.get(field_name)
        if field_info is None:
            return default
        return generate_faker_data(field_name, field_info)

    monkeypatch.setattr("config.os.getenv", getenv)
    return getenv


@pytest.fixture
def http(monkeypatch):
    """Fake the HTTP boundary: every ``Session.request`` call is recorded."""
    fake = FakeSession()
    monkeypatch.setattr(requests.Session, "request", fake.request)
    return fake
