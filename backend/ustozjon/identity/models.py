"""Identity: users, roles/permissions, parent and student profiles, links, consent, sessions, OTP and MFA."""

from typing import Any, ClassVar

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models.functions import Lower

from ustozjon.core.models import AppendOnlyModel, PublicIdModel, TimeStampedModel

username_validator = RegexValidator(r"^[a-z][a-z0-9_.]{3,29}$", code="invalid_username")
phone_validator = RegexValidator(r"^\+998\d{9}$", code="invalid_phone")


class UserKind(models.TextChoices):
    STUDENT = "STUDENT"
    PARENT = "PARENT"
    STAFF = "STAFF"


class RoleCode(models.TextChoices):
    SUPER_ADMIN = "SUPER_ADMIN"
    HEAD_TEACHER = "HEAD_TEACHER"
    TEACHER = "TEACHER"
    CONTENT_EDITOR = "CONTENT_EDITOR"
    MODERATOR = "MODERATOR"
    SUPPORT = "SUPPORT"
    PARENT = "PARENT"
    STUDENT = "STUDENT"


STAFF_ROLES = frozenset(
    {
        RoleCode.SUPER_ADMIN,
        RoleCode.HEAD_TEACHER,
        RoleCode.TEACHER,
        RoleCode.CONTENT_EDITOR,
        RoleCode.MODERATOR,
        RoleCode.SUPPORT,
    }
)


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True


class User(AbstractBaseUser, PublicIdModel):
    """One table for all actors. Students have neither phone nor e-mail; their password field holds the PIN hash."""

    kind = models.CharField(max_length=16, choices=UserKind.choices)
    phone_e164 = models.CharField(max_length=16, null=True, blank=True, validators=[phone_validator])  # noqa: DJ001 (NULL keeps uniqueness)
    email = models.EmailField(null=True, blank=True)  # noqa: DJ001 (NULL keeps uniqueness)
    username = models.CharField(max_length=30, null=True, blank=True, validators=[username_validator])  # noqa: DJ001 (NULL keeps uniqueness)
    preferred_locale = models.CharField(max_length=5, choices=[("uz", "uz"), ("ru", "ru")], default="uz")
    is_active = models.BooleanField(default=True)
    failed_login_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)  # e.g. consent withdrawn, deletion pending
    deleted_at = models.DateTimeField(null=True, blank=True)  # personal data erased (anonymized row kept)

    objects = UserManager()

    USERNAME_FIELD = "public_id"
    REQUIRED_FIELDS: ClassVar[list[str]] = []
    pii_fields: ClassVar[frozenset[str]] = frozenset({"phone_e164", "email"})

    class Meta:
        db_table = "user"
        constraints = [
            models.UniqueConstraint(fields=["phone_e164"], name="user_phone_unique"),
            models.UniqueConstraint(Lower("email"), name="user_email_lower_unique"),
            models.UniqueConstraint(fields=["username"], name="user_username_unique"),
            models.CheckConstraint(
                condition=~models.Q(kind="STUDENT")
                | (models.Q(phone_e164__isnull=True) & models.Q(email__isnull=True)),
                name="student_has_no_contact",
            ),
            models.CheckConstraint(
                condition=~models.Q(kind="STUDENT") | models.Q(username__isnull=False),
                name="student_has_username",
            ),
            models.CheckConstraint(condition=models.Q(kind__in=["STUDENT", "PARENT", "STAFF"]), name="user_kind_valid"),
        ]

    def __str__(self) -> str:
        return f"{self.kind}:{self.public_id}"

    def role_codes(self) -> set[str]:
        cached = getattr(self, "_role_codes", None)
        if cached is None:
            cached = set(self.user_roles.values_list("role__code", flat=True))
            self._role_codes = cached
        return cached

    def permission_codes(self) -> set[str]:
        cached = getattr(self, "_permission_codes", None)
        if cached is None:
            cached = set(
                RolePermission.objects.filter(role__user_roles__user=self).values_list("permission__code", flat=True)
            )
            self._permission_codes = cached
        return cached

    @property
    def is_staff_user(self) -> bool:
        return self.kind == UserKind.STAFF


class Role(TimeStampedModel):
    code = models.CharField(max_length=32, unique=True, choices=RoleCode.choices)
    name_key = models.CharField(max_length=64)

    class Meta:
        db_table = "role"

    def __str__(self) -> str:
        return self.code


class Permission(TimeStampedModel):
    code = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "permission"

    def __str__(self) -> str:
        return self.code


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)

    class Meta:
        db_table = "role_permission"
        constraints = [models.UniqueConstraint(fields=["role", "permission"], name="role_permission_unique")]


class UserRole(TimeStampedModel):
    class ScopeType(models.TextChoices):
        GLOBAL = "GLOBAL"
        SUBJECT = "SUBJECT"
        COURSE = "COURSE"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="user_roles")
    scope_type = models.CharField(max_length=16, choices=ScopeType.choices, default=ScopeType.GLOBAL)
    scope_id = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "user_role"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "role", "scope_type", "scope_id"], name="user_role_unique", nulls_distinct=False
            )
        ]


class ParentProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="parent_profile")
    full_name = models.CharField(max_length=150)
    verified_phone_at = models.DateTimeField(null=True, blank=True)

    pii_fields: ClassVar[frozenset[str]] = frozenset({"full_name"})

    class Meta:
        db_table = "parent_profile"


class StudentProfile(TimeStampedModel):
    class RankingVisibility(models.TextChoices):
        PUBLIC_PSEUDONYM = "PUBLIC_PSEUDONYM"
        HIDDEN = "HIDDEN"

    class ModerationStatus(models.TextChoices):
        PENDING = "PENDING"
        APPROVED = "APPROVED"
        REJECTED = "REJECTED"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    display_name = models.CharField(max_length=30)
    display_name_status = models.CharField(
        max_length=16, choices=ModerationStatus.choices, default=ModerationStatus.PENDING
    )
    first_name = models.CharField(max_length=50, blank=True)
    avatar_config_json = models.JSONField(default=dict, blank=True)
    birth_year = models.PositiveSmallIntegerField()  # validated in services (age range)
    grade = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(11)])
    district = models.ForeignKey("geo.District", on_delete=models.PROTECT, null=True, blank=True)
    ranking_visibility = models.CharField(
        max_length=24, choices=RankingVisibility.choices, default=RankingVisibility.HIDDEN
    )

    pii_fields: ClassVar[frozenset[str]] = frozenset({"first_name"})

    class Meta:
        db_table = "student_profile"
        constraints = [models.UniqueConstraint(Lower("display_name"), name="student_display_name_unique")]


class ParentChildLink(PublicIdModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        PENDING_INVITE = "PENDING_INVITE"
        REVOKED = "REVOKED"

    class CreatedVia(models.TextChoices):
        CREATED_CHILD = "CREATED_CHILD"
        GUARDIAN_INVITE = "GUARDIAN_INVITE"

    parent = models.ForeignKey(ParentProfile, on_delete=models.CASCADE, related_name="child_links")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="parent_links")
    relation = models.CharField(max_length=16, default="GUARDIAN")
    is_primary = models.BooleanField(default=False)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_via = models.CharField(max_length=16, choices=CreatedVia.choices)

    class Meta:
        db_table = "parent_child_link"
        constraints = [models.UniqueConstraint(fields=["parent", "student"], name="parent_child_unique")]


class ConsentDocument(TimeStampedModel):
    """Immutable, versioned, per-locale consent text. Draft texts must be replaced after legal review."""

    code = models.CharField(max_length=50)
    version = models.PositiveIntegerField()
    locale = models.CharField(max_length=5)
    title = models.CharField(max_length=200)
    body_md = models.TextField()
    is_legal_draft = models.BooleanField(default=True)
    required_for_child_profile = models.BooleanField(default=False)
    effective_at = models.DateTimeField()

    class Meta:
        db_table = "consent_document"
        constraints = [models.UniqueConstraint(fields=["code", "version", "locale"], name="consent_document_unique")]


class ConsentRecord(AppendOnlyModel, PublicIdModel):
    """Append-only: only withdrawn_at may be set once."""

    mutable_fields: ClassVar[frozenset[str]] = frozenset({"withdrawn_at", "updated_at"})

    parent = models.ForeignKey(ParentProfile, on_delete=models.PROTECT, related_name="consents")
    student = models.ForeignKey(StudentProfile, on_delete=models.PROTECT, null=True, blank=True)
    document = models.ForeignKey(ConsentDocument, on_delete=models.PROTECT)
    granted_at = models.DateTimeField()
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    ip_hash = models.CharField(max_length=64, blank=True)
    user_agent_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "consent_record"


class UserSession(PublicIdModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    session_key_hash = models.CharField(max_length=64, unique=True)
    device_label = models.CharField(max_length=100, blank=True)
    last_seen_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "user_session"


class OtpChallenge(TimeStampedModel):
    """One-time code sent by SMS. The phone and the code are stored only as keyed hashes."""

    class Purpose(models.TextChoices):
        REGISTER = "REGISTER"

    phone_hash = models.CharField(max_length=64, db_index=True)
    purpose = models.CharField(max_length=16, choices=Purpose.choices)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "otp_challenge"


class MfaDevice(TimeStampedModel):
    class Type(models.TextChoices):
        TOTP = "TOTP"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="mfa_devices")
    type = models.CharField(max_length=8, choices=Type.choices, default=Type.TOTP)
    secret_encrypted = models.TextField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_used_step = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "mfa_device"


class StudentLoginHandoff(TimeStampedModel):
    """Short-lived, single-use token: a parent hands their device to the child (OD-05)."""

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    created_by = models.ForeignKey(ParentProfile, on_delete=models.CASCADE)
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "student_login_handoff"


class GuardianInvite(PublicIdModel):
    """Primary parent invites a second guardian (FR-005). Token and recipient are stored only as keyed hashes.

    The recipient is an e-mail address (default, ADR-0012) or, only while `auth_sms` is on, a phone number. The
    invitee must hold a verified sign-in method for exactly that address to accept.
    """

    class Status(models.TextChoices):
        PENDING = "PENDING"
        ACCEPTED = "ACCEPTED"
        REVOKED = "REVOKED"
        EXPIRED = "EXPIRED"

    class Channel(models.TextChoices):
        EMAIL = "EMAIL"
        PHONE = "PHONE"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="guardian_invites")
    invited_by = models.ForeignKey(ParentProfile, on_delete=models.CASCADE, related_name="sent_guardian_invites")
    channel = models.CharField(max_length=8, choices=Channel.choices, default=Channel.PHONE)
    recipient_hash = models.CharField(max_length=64)
    token_hash = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    expires_at = models.DateTimeField()
    accepted_by = models.ForeignKey(
        ParentProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="accepted_guardian_invites"
    )
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "guardian_invite"


class StaffInvite(PublicIdModel):
    """Invitation-only staff accounts (F-06). Token stored as keyed hash; e-mail kept to create the account."""

    class Status(models.TextChoices):
        PENDING = "PENDING"
        ACCEPTED = "ACCEPTED"
        REVOKED = "REVOKED"

    email = models.EmailField()
    role = models.CharField(max_length=32, choices=RoleCode.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    expires_at = models.DateTimeField()
    invited_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="sent_staff_invites")
    accepted_user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="accepted_staff_invite"
    )
    accepted_at = models.DateTimeField(null=True, blank=True)

    pii_fields: ClassVar[frozenset[str]] = frozenset({"email"})

    class Meta:
        db_table = "staff_invite"


class DataRequest(PublicIdModel):
    """Parent data export or deletion request (FR-009, FR-222)."""

    class Kind(models.TextChoices):
        EXPORT = "EXPORT"
        DELETE = "DELETE"

    class Subject(models.TextChoices):
        ACCOUNT = "ACCOUNT"  # the parent account and children without another active guardian
        CHILD = "CHILD"

    class Status(models.TextChoices):
        PENDING = "PENDING"
        READY = "READY"  # export available
        SCHEDULED = "SCHEDULED"  # deletion waiting for the grace period
        COMPLETED = "COMPLETED"
        CANCELLED = "CANCELLED"
        EXPIRED = "EXPIRED"

    requested_by = models.ForeignKey(ParentProfile, on_delete=models.CASCADE, related_name="data_requests")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    subject = models.CharField(max_length=8, choices=Subject.choices)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    # Ready export, encrypted with AES-256-GCM (export_crypto). Never stored in plaintext; cleared on expiry/erasure.
    export_ciphertext = models.BinaryField(null=True, blank=True, editable=False)
    export_key_id = models.CharField(max_length=32, blank=True)

    class Meta:
        db_table = "data_request"
        indexes = [models.Index(fields=["status", "scheduled_for"])]


# ---------------------------------------------------------------- passwordless authentication (ADR-0012)


class AuthProvider(models.TextChoices):
    TELEGRAM = "TELEGRAM"
    EMAIL = "EMAIL"
    PHONE = "PHONE"  # verified by SMS OTP (adapter kept behind the disabled `auth_sms` flag)
    GOOGLE = "GOOGLE"  # reserved; not implemented (flag `auth_google` off)


class AuthIdentity(PublicIdModel):
    """A verified login method of a parent account. Several per account, one per provider.

    The subject is the provider's stable identifier: Telegram's numeric user id (never the username), a verified
    e-mail address, or a verified phone. Lookups use a keyed hash; the value itself is encrypted because it is needed
    to deliver codes and security notices.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="auth_identities")
    provider = models.CharField(max_length=16, choices=AuthProvider.choices)
    subject_hash = models.CharField(max_length=64)
    subject_encrypted = models.TextField()
    verified_at = models.DateTimeField()
    last_used_at = models.DateTimeField(null=True, blank=True)

    pii_fields: ClassVar[frozenset[str]] = frozenset({"subject_encrypted"})

    class Meta:
        db_table = "auth_identity"
        constraints = [
            models.UniqueConstraint(fields=["provider", "subject_hash"], name="auth_identity_subject_unique"),
            models.UniqueConstraint(fields=["user", "provider"], name="auth_identity_one_per_provider"),
        ]


class AuthChallenge(PublicIdModel):
    """A short-lived, single-use login or link attempt, bound to the browser session that started it."""

    class Kind(models.TextChoices):
        TELEGRAM = "TELEGRAM"
        EMAIL = "EMAIL"

    class Purpose(models.TextChoices):
        LOGIN = "LOGIN"  # sign in or sign up
        LINK = "LINK"  # add this method to the signed-in parent account

    class Status(models.TextChoices):
        PENDING = "PENDING"  # created; Telegram: link not opened yet / e-mail: code sent
        CLAIMED = "CLAIMED"  # Telegram: bot opened by one Telegram user, waiting for confirmation or code
        APPROVED = "APPROVED"  # Telegram: user pressed "confirm"; browser may now exchange it
        CANCELLED = "CANCELLED"
        CONSUMED = "CONSUMED"
        EXPIRED = "EXPIRED"

    kind = models.CharField(max_length=16, choices=Kind.choices)
    purpose = models.CharField(max_length=8, choices=Purpose.choices, default=Purpose.LOGIN)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    token_hash = models.CharField(max_length=64, null=True, blank=True, unique=True)  # noqa: DJ001 Telegram deep-link nonce
    binding_hash = models.CharField(max_length=64)  # keyed hash of a secret kept in the initiating browser session
    subject_hash = models.CharField(max_length=64, blank=True, db_index=True)
    subject_encrypted = models.TextField(blank=True)
    code_hash = models.CharField(max_length=64, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    code_sent_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    initiated_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    locale = models.CharField(max_length=5, default="uz")
    device_label = models.CharField(max_length=100, blank=True)

    pii_fields: ClassVar[frozenset[str]] = frozenset({"subject_encrypted"})

    class Meta:
        db_table = "auth_challenge"
        indexes = [models.Index(fields=["kind", "subject_hash", "created_at"])]


def pii_fields_of(model: Any) -> frozenset[str]:
    return frozenset(getattr(model, "pii_fields", frozenset()))
