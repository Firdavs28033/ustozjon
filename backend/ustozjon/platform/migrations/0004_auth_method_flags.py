from django.db import migrations

FLAGS = (
    ("auth_telegram", True, "Parent sign-in with Telegram one-click confirmation (ADR-0012)"),
    ("auth_telegram_otp", True, "Parent sign-in with a code sent by the Telegram bot (ADR-0012)"),
    ("auth_email_otp", True, "Parent sign-in with an e-mail one-time code (ADR-0012)"),
    ("auth_sms", False, "Parent sign-up with phone + SMS OTP: off until an SMS provider is approved"),
    ("auth_google", False, "Google sign-in: not implemented"),
)


def seed(apps, schema_editor):  # type: ignore[no-untyped-def]
    FeatureFlag = apps.get_model("platform", "FeatureFlag")
    for key, enabled, description in FLAGS:
        FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": enabled, "description": description})


class Migration(migrations.Migration):
    dependencies = [("platform", "0003_enable_phase1_flags")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
