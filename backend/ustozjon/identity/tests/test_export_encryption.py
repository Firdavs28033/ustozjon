"""Authenticated encryption of data exports at rest (F-05). Synthetic data only."""

import json
from datetime import timedelta

import pytest
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from conftest import login_child, login_parent, login_staff
from ustozjon.core.models import AuditEvent
from ustozjon.identity import export_crypto, privacy
from ustozjon.identity.checks import data_export_keys_configured
from ustozjon.identity.models import DataRequest, RoleCode

pytestmark = pytest.mark.django_db

OLD_RING = "k1:first-long-random-secret-for-export-tests-1234567890"
NEW_RING = "k2:second-long-random-secret-for-export-tests-123456789," + OLD_RING


def _ready_export(parent, child=None) -> DataRequest:  # type: ignore[no-untyped-def]
    data_request = DataRequest.objects.create(
        requested_by=parent.parent_profile,
        kind=DataRequest.Kind.EXPORT,
        subject=DataRequest.Subject.CHILD if child else DataRequest.Subject.ACCOUNT,
        student=child.student_profile if child else None,
    )
    privacy.complete_export(data_request.pk)
    data_request.refresh_from_db()
    return data_request


def _download(client: APIClient, data_request: DataRequest):  # type: ignore[no-untyped-def]
    return client.get(f"/api/v1/parent/data-requests/{data_request.public_id}/download/")


def test_ready_export_is_stored_only_as_ciphertext(make_parent, make_child) -> None:
    parent = make_parent()
    child = make_child(parent)
    data_request = _ready_export(parent)
    assert data_request.status == "READY"
    blob = bytes(data_request.export_ciphertext)
    assert blob.startswith(export_crypto.MAGIC)
    assert data_request.export_key_id == export_crypto.parse_key_ring(settings.DATA_EXPORT_KEYS)[0][0]
    # Nothing identifying is readable in the stored column: not the phone, the child's login or the format marker.
    with connection.cursor() as cursor:
        cursor.execute("SELECT export_ciphertext FROM data_request WHERE id = %s", [data_request.pk])
        raw = bytes(cursor.fetchone()[0])
    for needle in [parent.phone_e164, child.username, "ustozjon.data-export.v1"]:
        assert needle.encode() not in raw


def test_requester_downloads_the_decrypted_export(api, make_parent, make_child) -> None:
    parent = make_parent()
    make_child(parent)
    data_request = _ready_export(parent)
    login_parent(api, parent)
    r = _download(api, data_request)
    assert r.status_code == 200, r.content
    assert r.json()["format"] == "ustozjon.data-export.v1"
    assert r.json()["parent"]["phone"] == parent.phone_e164
    assert "attachment" in r["Content-Disposition"]
    assert r["Cache-Control"] == "no-store"
    assert AuditEvent.objects.filter(action="identity.data_export.downloaded", object_id=str(data_request.public_id))


def test_nobody_else_can_download(make_parent, make_child, make_staff) -> None:
    parent = make_parent()
    child = make_child(parent)
    data_request = _ready_export(parent)
    other_parent = APIClient()
    login_parent(other_parent, make_parent())
    assert _download(other_parent, data_request).status_code == 404
    as_child = APIClient()
    login_child(as_child, child)
    assert _download(as_child, data_request).status_code in (401, 403, 404)
    for role in [RoleCode.SUPER_ADMIN, RoleCode.SUPPORT, RoleCode.HEAD_TEACHER]:
        staff = APIClient()
        login_staff(staff, make_staff(role))
        assert _download(staff, data_request).status_code in (401, 403, 404)
    assert _download(APIClient(), data_request).status_code in (401, 403)


def test_expired_export_cannot_be_downloaded_even_before_the_cleanup_job(api, make_parent) -> None:
    parent = make_parent()
    data_request = _ready_export(parent)
    DataRequest.objects.filter(pk=data_request.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
    login_parent(api, parent)
    r = _download(api, data_request)
    assert r.status_code == 410
    assert r.json()["code"] == "export_unavailable"
    privacy.process_due()
    data_request.refresh_from_db()
    assert data_request.status == "EXPIRED"
    assert data_request.export_ciphertext is None
    assert data_request.export_key_id == ""
    assert _download(api, data_request).status_code == 404  # no longer READY


def test_tampered_ciphertext_is_refused(api, make_parent) -> None:
    parent = make_parent()
    data_request = _ready_export(parent)
    blob = bytearray(bytes(data_request.export_ciphertext))
    blob[-1] ^= 0x01
    DataRequest.objects.filter(pk=data_request.pk).update(export_ciphertext=bytes(blob))
    login_parent(api, parent)
    r = _download(api, data_request)
    assert r.status_code == 410
    assert AuditEvent.objects.filter(action="identity.data_export.unreadable").exists()


def test_ciphertext_moved_to_another_request_does_not_decrypt(api, make_parent) -> None:
    """Associated data binds the ciphertext to its request and requester."""
    victim, attacker = make_parent(), make_parent()
    victim_export = _ready_export(victim)
    attacker_export = _ready_export(attacker)
    DataRequest.objects.filter(pk=attacker_export.pk).update(
        export_ciphertext=bytes(victim_export.export_ciphertext), export_key_id=victim_export.export_key_id
    )
    login_parent(api, attacker)
    r = _download(api, attacker_export)
    assert r.status_code == 410
    assert victim.phone_e164 not in r.content.decode()


def test_key_rotation_keeps_old_exports_readable_and_uses_the_new_key(api, make_parent) -> None:
    parent = make_parent()
    login_parent(api, parent)
    with override_settings(DATA_EXPORT_KEYS=OLD_RING):
        old = _ready_export(parent)
    assert old.export_key_id == "k1"
    with override_settings(DATA_EXPORT_KEYS=NEW_RING):
        new = _ready_export(parent)
        assert new.export_key_id == "k2"
        assert _download(api, old).status_code == 200
        assert _download(api, new).status_code == 200
    # After the old key is removed, exports it encrypted fail closed instead of being readable.
    with override_settings(DATA_EXPORT_KEYS=NEW_RING.split(",")[0]):
        assert _download(api, old).status_code == 410
        assert _download(api, new).status_code == 200


def test_crypto_primitives() -> None:
    aad = export_crypto.associated_data("req", "user")
    with override_settings(DATA_EXPORT_KEYS=OLD_RING):
        key_id, blob = export_crypto.encrypt_payload({"a": "Oʻzbekcha, русский"}, aad=aad)
        _, blob2 = export_crypto.encrypt_payload({"a": "Oʻzbekcha, русский"}, aad=aad)
        assert blob != blob2  # fresh nonce per encryption
        assert export_crypto.decrypt_payload(key_id, blob, aad=aad) == {"a": "Oʻzbekcha, русский"}
        with pytest.raises(export_crypto.ExportIntegrityError):
            export_crypto.decrypt_payload(key_id, blob, aad=b"other")
        with pytest.raises(export_crypto.ExportIntegrityError):
            export_crypto.decrypt_payload(key_id, b"UZX1short", aad=aad)
        with pytest.raises(export_crypto.ExportKeyUnavailable):
            export_crypto.decrypt_payload("nope", blob, aad=aad)
        assert json.dumps({"a": 1}).encode() not in blob


@pytest.mark.parametrize("raw", ["", "nocolon", "k1:", ":secret", "bad id!:secret", "k1:a,k1:b"])
def test_malformed_key_ring_is_rejected(raw: str) -> None:
    with pytest.raises(export_crypto.ExportKeyConfigError):
        export_crypto.parse_key_ring(raw)
    with override_settings(DATA_EXPORT_KEYS=raw):
        assert [e.id for e in data_export_keys_configured(None)] == ["ustozjon.E010"]


def test_production_refuses_placeholder_or_short_secrets() -> None:
    with override_settings(ENVIRONMENT="production", DATA_EXPORT_KEYS="dev1:local-dev-only-data-export-secret"):
        assert [e.id for e in data_export_keys_configured(None)] == ["ustozjon.E011"]
    with override_settings(ENVIRONMENT="production", DATA_EXPORT_KEYS="p1:too-short"):
        assert [e.id for e in data_export_keys_configured(None)] == ["ustozjon.E011"]
    with override_settings(ENVIRONMENT="production", DATA_EXPORT_KEYS=OLD_RING):
        assert data_export_keys_configured(None) == []


def test_erasure_clears_the_ciphertext(make_parent) -> None:
    parent = make_parent()
    data_request = _ready_export(parent)
    deletion = DataRequest.objects.create(
        requested_by=parent.parent_profile,
        kind=DataRequest.Kind.DELETE,
        subject=DataRequest.Subject.ACCOUNT,
        status=DataRequest.Status.SCHEDULED,
        scheduled_for=timezone.now() - timedelta(minutes=1),
    )
    privacy.process_due()
    deletion.refresh_from_db()
    data_request.refresh_from_db()
    assert deletion.status == "COMPLETED"
    # The export of an erased account must not keep a readable copy either.
    assert data_request.status == "EXPIRED"
    assert data_request.export_ciphertext is None


def test_child_erasure_wipes_exports_that_contain_the_child(make_parent, make_child) -> None:
    parent = make_parent()
    child = make_child(parent)
    account_export = _ready_export(parent)
    child_export = _ready_export(parent, child)
    DataRequest.objects.create(
        requested_by=parent.parent_profile,
        kind=DataRequest.Kind.DELETE,
        subject=DataRequest.Subject.CHILD,
        student=child.student_profile,
        status=DataRequest.Status.SCHEDULED,
        scheduled_for=timezone.now() - timedelta(minutes=1),
    )
    privacy.process_due()
    for export in (account_export, child_export):
        export.refresh_from_db()
        assert export.status == "EXPIRED"
        assert export.export_ciphertext is None


def test_system_check_runs_via_manage_py() -> None:
    call_command("check")
