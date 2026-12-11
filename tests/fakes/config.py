"""Seeded fake config values."""

import requests
from faker import Faker

# Deterministic values so URL/payload assertions are reproducible.
Faker.seed(0)


def generate_faker_data(field_name: str, field_info) -> object:
    """Generate placeholder config data based on field name and type."""
    fake = Faker()
    field_type = field_info.annotation

    if field_name == "AUXSOL_BASE_URL":
        return "https://eu.auxsolcloud.com/auxsol-api"
    elif field_name == "AUXSOL_HOME_URL":
        return "https://www.auxsolcloud.com"
    elif field_name == "AUXSOL_AUTH_USER":
        return fake.email()
    elif field_name == "AUXSOL_AUTH_PASSWORD":
        return fake.password(length=16, special_chars=True)
    elif field_name == "AUXSOL_INVERTER_ID":
        return str(fake.random_number(digits=8))
    elif field_name == "AUXSOL_INVERTER_SN":
        return "".join(fake.random_letters())
    elif field_name == "AUXSOL_INVERTER_HEALTH_THRESHOLD_HOURS":
        return 1
    elif field_name == "SESSION":
        return requests.Session()

    if field_type is str:
        return fake.word()
    elif field_type is int:
        return fake.random_int(min=1, max=65535)
    elif field_type is bool:
        return fake.boolean()
    elif field_type is list:
        return []

    return None
