from django.db import migrations


def enable(apps, schema_editor):  # type: ignore[no-untyped-def]
    FeatureFlag = apps.get_model("platform", "FeatureFlag")
    for key, description in (
        ("guardian_invites", "Invite a second guardian (FR-005)"),
        ("data_requests", "Parent data export and deletion requests (FR-009)"),
    ):
        FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": True, "description": description})


class Migration(migrations.Migration):
    dependencies = [("platform", "0002_seed_flags")]
    operations = [migrations.RunPython(enable, migrations.RunPython.noop)]
