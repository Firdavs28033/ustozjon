"""Seeded roles and permission codes. Data, extended per phase; applied by data migrations."""

_CMS_AUTHOR = ["cms.content.read", "cms.content.edit", "cms.media.upload"]

ROLE_PERMISSIONS: dict[str, list[str]] = {
    # SUPER_ADMIN is a technical role: it can read content but not author, review or publish it (CONTENT_POLICY §3).
    "SUPER_ADMIN": [
        "studio.access",
        "platform.flags.manage",
        "audit.read",
        "identity.staff.manage",
        "cms.content.read",
    ],
    # Head teacher: content owner. Manages the structure and is the only publisher (CONTENT_POLICY §3).
    "HEAD_TEACHER": [
        "studio.access",
        *_CMS_AUTHOR,
        "cms.content.review",
        "cms.content.publish",
        "cms.structure.manage",
        "cms.structure.publish",
    ],
    "TEACHER": ["studio.access", *_CMS_AUTHOR],
    "CONTENT_EDITOR": ["studio.access", *_CMS_AUTHOR, "cms.content.review"],
    "MODERATOR": ["studio.access", "moderation.queue"],
    "SUPPORT": ["studio.access", "support.parent_metadata"],
    "PARENT": ["parent.children.manage"],
    "STUDENT": ["student.learn"],
}
