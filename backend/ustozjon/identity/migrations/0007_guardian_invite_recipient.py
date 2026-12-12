"""Guardian invitations by e-mail (ADR-0012): the recipient may be an e-mail address or, with `auth_sms`, a phone."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("identity", "0006_backfill_phone_identities")]
    operations = [
        migrations.RenameField(model_name="guardianinvite", old_name="phone_hash", new_name="recipient_hash"),
        migrations.AddField(
            model_name="guardianinvite",
            name="channel",
            field=models.CharField(
                choices=[("EMAIL", "Email"), ("PHONE", "Phone")], default="PHONE", max_length=8
            ),
        ),
    ]
