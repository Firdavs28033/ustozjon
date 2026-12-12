from django.db import migrations


def seed(apps, schema_editor):  # type: ignore[no-untyped-def]
    from ustozjon.platform.flags import KNOWN_FLAGS

    FeatureFlag = apps.get_model("platform", "FeatureFlag")
    for key, enabled, description in KNOWN_FLAGS:
        FeatureFlag.objects.get_or_create(key=key, defaults={"enabled": enabled, "description": description})


class Migration(migrations.Migration):
    dependencies = [("platform", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
