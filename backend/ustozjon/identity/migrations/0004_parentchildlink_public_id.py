from django.db import migrations, models

import ustozjon.core.models


def fill(apps, schema_editor):  # type: ignore[no-untyped-def]
    Link = apps.get_model("identity", "ParentChildLink")
    for link in Link.objects.filter(public_id__isnull=True):
        link.public_id = ustozjon.core.models.new_public_id()
        link.save(update_fields=["public_id"])


class Migration(migrations.Migration):
    dependencies = [("identity", "0003_invites_and_data_requests")]

    operations = [
        migrations.AddField(
            model_name="parentchildlink", name="public_id", field=models.UUIDField(null=True, editable=False)
        ),
        migrations.RunPython(fill, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="parentchildlink",
            name="public_id",
            field=models.UUIDField(default=ustozjon.core.models.new_public_id, editable=False, unique=True),
        ),
    ]
