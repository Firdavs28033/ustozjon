"""Migration plan step 1 (ADR-0012): every parent whose phone was verified by OTP gets a PHONE identity.

Phone + password sign-in keeps working; parents add Telegram or e-mail from the cabinet. Unverified e-mail addresses
are deliberately NOT turned into identities (no automatic linking on unverified data).
"""

from django.db import migrations
from django.utils import timezone


def backfill(apps, schema_editor):  # type: ignore[no-untyped-def]
    from ustozjon.identity import crypto

    User = apps.get_model("identity", "User")
    AuthIdentity = apps.get_model("identity", "AuthIdentity")
    parents = User.objects.filter(kind="PARENT", phone_e164__isnull=False, parent_profile__verified_phone_at__isnull=False)
    for user in parents.iterator():
        AuthIdentity.objects.get_or_create(
            user=user,
            provider="PHONE",
            defaults={
                "subject_hash": crypto.keyed_hash(user.phone_e164, "auth:PHONE"),
                "subject_encrypted": crypto.encrypt(user.phone_e164),
                "verified_at": user.parent_profile.verified_phone_at or timezone.now(),
            },
        )


class Migration(migrations.Migration):
    dependencies = [("identity", "0005_passwordless_auth")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
