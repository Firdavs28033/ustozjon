"""Seeded roles and permission codes. Data, extended per phase; applied by a data migration."""

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "SUPER_ADMIN": ["studio.access", "platform.flags.manage", "audit.read", "identity.staff.manage"],
    "HEAD_TEACHER": ["studio.access"],
    "TEACHER": ["studio.access"],
    "CONTENT_EDITOR": ["studio.access"],
    "MODERATOR": ["studio.access", "moderation.queue"],
    "SUPPORT": ["studio.access", "support.parent_metadata"],
    "PARENT": ["parent.children.manage"],
    "STUDENT": ["student.learn"],
}
