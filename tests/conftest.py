"""Test harness: real config path, fake HTTP boundary.

Two seams are faked and nothing else:

* ``fake_env`` reroutes ``os.getenv`` so the real ``Config``/pydantic path runs
  with seeded values.
* ``mock_http`` is a started ``responses.RequestsMock``; it intercepts at
  ``requests.adapters.HTTPAdapter.send`` so the real ``Session``, ``Repo`` and
  retry logic all run.

Helpers for building/inspecting the fake live in ``tests/fakes/helpers.py``.
"""

from __future__ import annotations

import pytest
import responses
from faker import Faker

from config.models import Config as ConfigModel
from tests.fakes.config import generate_faker_data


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
def mock_http():
    """Fake the HTTP transport via ``responses``; real ``requests`` still runs."""
    with responses.RequestsMock(assert_all_requests_are_fired=False) as mock:
        yield mock


@pytest.fixture(autouse=True)
def clear_token_cache():
    """The token cache is module-global; keep tests independent."""
    from api.auxos.repo import auth as auth_module

    auth_module._TOKEN_CACHE.clear()
    yield
    auth_module._TOKEN_CACHE.clear()
