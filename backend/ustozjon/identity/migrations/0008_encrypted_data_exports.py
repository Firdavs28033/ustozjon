# Exports are encrypted at rest from now on (F-05). Plaintext exports that were READY are expired and wiped rather
# than converted: parents can request a new export, and no plaintext copy survives the migration.

from django.db import migrations, models


def expire_plaintext_exports(apps, schema_editor):
    DataRequest = apps.get_model("identity", "DataRequest")
    DataRequest.objects.filter(kind="EXPORT", status="READY").update(status="EXPIRED", export_json=None)


class Migration(migrations.Migration):

    dependencies = [
        ("identity", "0007_guardian_invite_recipient"),
    ]

    operations = [
        migrations.RunPython(expire_plaintext_exports, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="datarequest",
            name="export_json",
        ),
        migrations.AddField(
            model_name="datarequest",
            name="export_ciphertext",
            field=models.BinaryField(blank=True, null=True, editable=False),
        ),
        migrations.AddField(
            model_name="datarequest",
            name="export_key_id",
            field=models.CharField(blank=True, max_length=32),
        ),
    ]
