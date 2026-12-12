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


def test_districts_load_and_are_well_formed(api) -> None:
    import json
    import re
    from pathlib import Path

    call_command("load_regions")
    call_command("load_districts")
    call_command("load_districts")  # idempotent
    from ustozjon.geo.models import District, Region

    assert District.objects.count() == 209
    assert all(r.districts.exists() for r in Region.objects.all())
    data = json.loads((Path(__file__).resolve().parents[1] / "data" / "districts.json").read_text(encoding="utf-8"))
    assert data["verification_status"] in {"UNVERIFIED", "VERIFIED"}
    for row in data["districts"]:
        assert "'" not in row["name_uz"], row  # ASCII apostrophe must be normalized
        assert not re.search(r"(?<![OoGg])‘", row["name_uz"]), row
    tk = api.get("/api/v1/geo/regions/TK/districts/", HTTP_ACCEPT_LANGUAGE="ru").json()
    assert len(tk) == 12
    assert all(d["code"].startswith("TK-") for d in tk)


def test_child_district_must_exist(api, make_parent, consent_docs) -> None:
    from conftest import CHILD_PIN, login_parent

    call_command("load_regions")
    call_command("load_districts")
    login_parent(api, make_parent())
    for d in consent_docs:
        if d.locale == "uz":
            api.post("/api/v1/parent/consents/", {"code": d.code, "version": 1}, format="json")
    base = {"display_name": "Lola", "username": "lola01", "pin": CHILD_PIN, "birth_year": 2015, "grade": 4}
    r = api.post("/api/v1/parent/children/", {**base, "district_code": "XX-99"}, format="json")
    assert r.status_code == 400
    r = api.post("/api/v1/parent/children/", {**base, "district_code": "TK-01"}, format="json")
    assert r.status_code == 201
    assert r.json()["district_code"] == "TK-01"
