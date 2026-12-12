import pytest

from conftest import login_parent
from ustozjon.platform import services
from ustozjon.platform.models import FeatureFlag

pytestmark = pytest.mark.django_db


def test_unknown_flag_is_disabled() -> None:
    assert services.is_enabled("does_not_exist") is False


def test_live_and_ai_are_disabled_by_default() -> None:
    assert services.is_enabled("live_classes") is False
    assert services.is_enabled("ai_tutor") is False


def test_disabled_feature_endpoint_returns_404(api) -> None:
    services.set_flag("student_login", enabled=False)
    r = api.post("/api/v1/auth/student/login/", {"username": "abcd", "pin": "135790"}, format="json")
    assert r.status_code == 404
    assert r.json()["code"] == "not_found"
    services.set_flag("student_login", enabled=True)
    r = api.post("/api/v1/auth/student/login/", {"username": "abcd", "pin": "135790"}, format="json")
    assert r.status_code == 401


def test_role_targeting_and_deny_list(make_parent, make_child) -> None:
    parent = make_parent()
    child = make_child(parent)
    services.set_flag("beta_x", enabled=True, roles=["PARENT"])
    assert services.is_enabled("beta_x", parent) is True
    assert services.is_enabled("beta_x", child) is False
    FeatureFlag.objects.filter(key="beta_x").update(deny_user_ids=[parent.pk])
    services.invalidate_cache()
    assert services.is_enabled("beta_x", parent) is False


def test_rollout_percentage_is_deterministic(make_parent) -> None:
    parent = make_parent()
    services.set_flag("half", enabled=True, rollout_percent=50)
    results = {services.is_enabled("half", parent) for _ in range(5)}
    assert len(results) == 1


def test_flag_change_is_audited_and_published() -> None:
    from ustozjon.core.models import AuditEvent, OutboxEvent

    services.set_flag("x_flag", enabled=True)
    assert AuditEvent.objects.filter(action="platform.flag.changed").exists()
    assert OutboxEvent.objects.filter(topic="flag.changed").exists()


def test_me_flags_reports_evaluated_flags(api, make_parent) -> None:
    login_parent(api, make_parent())
    flags = api.get("/api/v1/me/flags/").json()["flags"]
    assert flags["live_classes"] is False
    assert flags["parent_registration"] is True
