# Phase 2: Studio/CMS permission codes (rbac.ROLE_PERMISSIONS). Idempotent; adds only missing grants.

from django.db import migrations


def seed(apps, schema_editor):  # type: ignore[no-untyped-def]
    from ustozjon.identity.rbac import ROLE_PERMISSIONS

    Role = apps.get_model("identity", "Role")
    Permission = apps.get_model("identity", "Permission")
    RolePermission = apps.get_model("identity", "RolePermission")
    for role_code, perms in ROLE_PERMISSIONS.items():
        role, _ = Role.objects.get_or_create(code=role_code, defaults={"name_key": f"role.{role_code.lower()}"})
        for code in perms:
            perm, _ = Permission.objects.get_or_create(code=code)
            RolePermission.objects.get_or_create(role=role, permission=perm)


class Migration(migrations.Migration):
    dependencies = [("identity", "0008_encrypted_data_exports")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
