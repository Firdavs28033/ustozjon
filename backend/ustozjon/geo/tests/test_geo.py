import pytest
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_regions_load_and_are_localized(api) -> None:
    call_command("load_regions")
    call_command("load_regions")  # idempotent
    uz = api.get("/api/v1/geo/regions/", HTTP_ACCEPT_LANGUAGE="uz").json()
    ru = api.get("/api/v1/geo/regions/", HTTP_ACCEPT_LANGUAGE="ru").json()
    assert len(uz) == len(ru) == 14
    tk_uz = next(r for r in uz if r["code"] == "TK")
    tk_ru = next(r for r in ru if r["code"] == "TK")
    assert tk_uz["name"] == "Toshkent shahri"
    assert tk_ru["name"] == "город Ташкент"
