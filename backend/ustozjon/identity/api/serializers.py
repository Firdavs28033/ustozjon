from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import get_language
from rest_framework import serializers

from ustozjon.geo import selectors as geo_selectors
from ustozjon.identity import services
from ustozjon.identity.invitations import STAFF_INVITABLE_ROLES
from ustozjon.identity.models import (
    ConsentDocument,
    ConsentRecord,
    DataRequest,
    ParentChildLink,
    StaffInvite,
    StudentProfile,
    User,
    UserKind,
    UserSession,
    phone_validator,
    username_validator,
)

LOCALES = ["uz", "ru"]
PIN_FIELD_KWARGS: dict[str, Any] = {"min_length": 6, "max_length": 6, "write_only": True}


def _validate_pin(value: str) -> str:
    if not value.isdigit() or len(set(value)) == 1 or value in "0123456789" or value in "9876543210":
        raise serializers.ValidationError("weak_pin", code="weak_pin")
    return value


class OtpRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    phone = serializers.CharField(validators=[phone_validator])
    purpose = serializers.ChoiceField(choices=["REGISTER"])


class ParentRegisterSerializer(serializers.Serializer):  # type: ignore[type-arg]
    phone = serializers.CharField(validators=[phone_validator])
    otp_code = serializers.RegexField(r"^\d{6}$", write_only=True)
    password = serializers.CharField(write_only=True, min_length=10, max_length=128)
    full_name = serializers.CharField(min_length=2, max_length=150)
    email = serializers.EmailField(required=False, allow_null=True)
    preferred_locale = serializers.ChoiceField(choices=LOCALES, default="uz")

    def validate_password(self, value: str) -> str:
        try:
            validate_password(value)
        except DjangoValidationError:
            raise serializers.ValidationError("weak_password", code="weak_password") from None
        return value


class LoginSerializer(serializers.Serializer):  # type: ignore[type-arg]
    identifier = serializers.CharField(max_length=254, help_text="Parent: phone in E.164 (+998…). Staff: e-mail.")
    password = serializers.CharField(write_only=True, max_length=128)


class StudentLoginSerializer(serializers.Serializer):  # type: ignore[type-arg]
    username = serializers.CharField(max_length=30)
    pin = serializers.CharField(**PIN_FIELD_KWARGS)


class HandoffLoginSerializer(serializers.Serializer):  # type: ignore[type-arg]
    token = serializers.CharField(max_length=100, write_only=True)


class TotpVerifySerializer(serializers.Serializer):  # type: ignore[type-arg]
    code = serializers.RegexField(r"^\d{6}$")


class MeSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)
    roles = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()
    mfa_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "kind", "preferred_locale", "roles", "display_name", "mfa_verified"]
        read_only_fields = ["id", "kind", "roles", "display_name", "mfa_verified"]

    def get_roles(self, obj: User) -> list[str]:
        return sorted(obj.role_codes())

    def get_display_name(self, obj: User) -> str | None:
        if obj.kind == UserKind.STUDENT and hasattr(obj, "student_profile"):
            return obj.student_profile.display_name
        if obj.kind == UserKind.PARENT and hasattr(obj, "parent_profile"):
            return obj.parent_profile.full_name
        return None

    def get_mfa_verified(self, obj: User) -> bool | None:
        if obj.kind != UserKind.STAFF:
            return None
        return services.session_has_mfa(self.context["request"])


class SessionSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)
    current = serializers.SerializerMethodField()

    class Meta:
        model = UserSession
        fields = ["id", "device_label", "created_at", "last_seen_at", "current"]

    def get_current(self, obj: UserSession) -> bool:
        from ustozjon.identity.crypto import keyed_hash

        key = self.context["request"].session.session_key or ""
        return obj.session_key_hash == keyed_hash(key, "session")


class ConsentDocumentSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    class Meta:
        model = ConsentDocument
        fields = [
            "code",
            "version",
            "locale",
            "title",
            "body_md",
            "is_legal_draft",
            "required_for_child_profile",
            "effective_at",
        ]


class ConsentGrantSerializer(serializers.Serializer):  # type: ignore[type-arg]
    code = serializers.CharField(max_length=50)
    version = serializers.IntegerField(min_value=1)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        locale = (get_language() or "uz")[:2]
        doc = ConsentDocument.objects.filter(code=attrs["code"], version=attrs["version"], locale=locale).first()
        current = {(d.code, d.version) for d in services.current_consent_documents(locale)}
        if doc is None or (doc.code, doc.version) not in current:
            raise serializers.ValidationError({"code": ["not_current"]}, code="not_current")
        attrs["document"] = doc
        return attrs


class ConsentRecordSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)
    code = serializers.CharField(source="document.code", read_only=True)
    version = serializers.IntegerField(source="document.version", read_only=True)

    class Meta:
        model = ConsentRecord
        fields = ["id", "code", "version", "granted_at", "withdrawn_at"]


class ChildSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="user.public_id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    district_code = serializers.CharField(source="district.code", read_only=True, allow_null=True)
    locked = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "username",
            "display_name",
            "display_name_status",
            "first_name",
            "birth_year",
            "grade",
            "district_code",
            "ranking_visibility",
            "locked",
        ]

    def get_locked(self, obj: StudentProfile) -> bool:
        from django.utils import timezone

        return bool(obj.user.locked_until and obj.user.locked_until > timezone.now())


class DisplayNameField(serializers.RegexField):
    """Pseudonym only: letters, digits, spaces, '_' and '-'. Moderated before it is shown publicly."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(r"^[\w\- ]{3,30}$", **kwargs)


class ChildCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    display_name = DisplayNameField()
    username = serializers.CharField(validators=[username_validator])
    pin = serializers.CharField(**PIN_FIELD_KWARGS)
    birth_year = serializers.IntegerField()
    grade = serializers.IntegerField(min_value=1, max_value=11)
    district_code = serializers.CharField(required=False, allow_null=True, max_length=16)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=50)
    preferred_locale = serializers.ChoiceField(choices=LOCALES, default="uz")

    def validate_pin(self, value: str) -> str:
        return _validate_pin(value)

    def validate_username(self, value: str) -> str:
        return value.lower()

    def validate_district_code(self, value: str | None) -> str | None:
        if value and geo_selectors.district_by_code(value) is None:
            raise serializers.ValidationError("unknown_district", code="unknown_district")
        return value

    def validate_birth_year(self, value: int) -> int:
        if not services.validate_birth_year(value):
            raise serializers.ValidationError("age_out_of_range", code="age_out_of_range")
        return value


class ChildUpdateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    display_name = DisplayNameField(required=False)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=50)
    grade = serializers.IntegerField(required=False, min_value=1, max_value=11)
    ranking_visibility = serializers.ChoiceField(choices=StudentProfile.RankingVisibility.choices, required=False)
    pin = serializers.CharField(required=False, **PIN_FIELD_KWARGS)

    def validate_pin(self, value: str) -> str:
        return _validate_pin(value)


class GuardianInviteCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    """Exactly one of `email` (default) or `phone` (only while the `auth_sms` flag is on)."""

    email = serializers.EmailField(required=False, max_length=254)
    phone = serializers.CharField(required=False, validators=[phone_validator])

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if bool(attrs.get("email")) == bool(attrs.get("phone")):
            raise serializers.ValidationError("exactly_one_recipient")
        return attrs


class TokenSerializer(serializers.Serializer):  # type: ignore[type-arg]
    token = serializers.CharField(max_length=100, write_only=True)


class GuardianLinkSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)
    guardian_name = serializers.CharField(source="parent.full_name", read_only=True)

    class Meta:
        model = ParentChildLink
        fields = ["id", "guardian_name", "is_primary", "status", "created_via", "created_at"]


class StaffInviteCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=sorted(r.value for r in STAFF_INVITABLE_ROLES))


class StaffInviteSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = StaffInvite
        fields = ["id", "email", "role", "status", "expires_at", "accepted_at", "created_at"]


class StaffAcceptSerializer(serializers.Serializer):  # type: ignore[type-arg]
    token = serializers.CharField(max_length=100, write_only=True)
    password = serializers.CharField(write_only=True, min_length=12, max_length=128)


class DataRequestCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    kind = serializers.ChoiceField(choices=DataRequest.Kind.choices)
    subject = serializers.ChoiceField(choices=DataRequest.Subject.choices)
    child_id = serializers.UUIDField(required=False, allow_null=True)
    # Re-authentication for sensitive actions (SECURITY T3): exports contain child data, deletion is irreversible.
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False, required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if (attrs["subject"] == DataRequest.Subject.CHILD) != bool(attrs.get("child_id")):
            raise serializers.ValidationError({"child_id": ["required_for_child_subject"]}, code="invalid")
        return attrs


class DataRequestSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(source="public_id", read_only=True)
    child_id = serializers.UUIDField(source="student.user.public_id", read_only=True, allow_null=True)

    class Meta:
        model = DataRequest
        fields = [
            "id",
            "kind",
            "subject",
            "child_id",
            "status",
            "scheduled_for",
            "completed_at",
            "expires_at",
            "created_at",
        ]
