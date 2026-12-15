from django.db import migrations

FLAGS = (
    ("media_library", True, "Studio image uploads for lessons (F-17); rollback switch for Phase 2"),
    ("learning_content", True, "Students read published lessons (Phase 2 CMS)"),
)


def seed(apps, schema_editor):  # type: ignore[no-untyped-def]
    FeatureFlag = apps.get_model("platform", "FeatureFlag")
    for key, enabled, description in FLAGS:
        FeatureFlag.objects.get_or_create(key=key, defaults={"enabled": enabled, "description": description})


class Migration(migrations.Migration):
    dependencies = [("platform", "0004_auth_method_flags")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
