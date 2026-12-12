"""Passwordless parent authentication API (ADR-0012). Feature flags are enforced here (backend is authoritative)."""

import logging
import secrets
from typing import Any

from django.conf import settings
from django.http import Http404
from django.utils.translation import get_language
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from ustozjon.core.errors import ProblemError
from ustozjon.core.permissions import AllowAnonymousEndpoint
from ustozjon.identity import crypto, passwordless
from ustozjon.identity.models import AuthChallenge
from ustozjon.identity.permissions import IsParent
from ustozjon.identity.telegram import bot
from ustozjon.platform.services import is_enabled

from .serializers import MeSerializer
from .views import IpThrottle

logger = logging.getLogger(__name__)


class AuthStartIpThrottle(IpThrottle):
    scope = "auth_start_ip"


class AuthVerifyIpThrottle(IpThrottle):
    scope = "auth_verify_ip"


class EmailSubjectThrottle(SimpleRateThrottle):
    """Per-address limit on e-mail codes, keyed by a hash so the address never reaches the cache."""

    scope = "auth_email_subject"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        email = request.data.get("email") if isinstance(request.data, dict) else None
        if not email:
            return None
        return self.cache_format % {
            "scope": self.scope,
            "ident": crypto.keyed_hash(str(email).strip().lower(), "throttle"),
        }


class TelegramWebhookThrottle(IpThrottle):
    scope = "telegram_webhook"


def _locale() -> str:
    return (get_language() or "uz")[:2]


def _require(*flags: str) -> None:
    if not any(is_enabled(flag) for flag in flags):
        raise Http404


class StartSerializer(serializers.Serializer):  # type: ignore[type-arg]
    purpose = serializers.ChoiceField(choices=AuthChallenge.Purpose.choices, default=AuthChallenge.Purpose.LOGIN)


class EmailStartSerializer(StartSerializer):
    email = serializers.EmailField(max_length=254)


class CompleteSerializer(serializers.Serializer):  # type: ignore[type-arg]
    code = serializers.RegexField(r"^\d{6}$", required=False)


class PasswordlessRegisterSerializer(serializers.Serializer):  # type: ignore[type-arg]
    full_name = serializers.CharField(min_length=2, max_length=150)
    preferred_locale = serializers.ChoiceField(choices=["uz", "ru"], default="uz")


CHALLENGE = inline_serializer(
    "AuthChallengeStarted",
    {
        "challenge_id": serializers.UUIDField(),
        "expires_at": serializers.DateTimeField(),
        "deep_link": serializers.URLField(required=False),
    },
)


class AuthMethodsView(APIView):
    """Which sign-in methods are enabled (display only; every endpoint enforces its own flag)."""

    permission_classes = [AllowAnonymousEndpoint]

    @extend_schema(
        responses=inline_serializer("AuthMethods", {"methods": serializers.ListField(child=serializers.CharField())})
    )
    def get(self, request: Request) -> Response:
        flags = ["auth_telegram", "auth_telegram_otp", "auth_email_otp", "auth_sms", "auth_google"]
        return Response({"methods": [f.removeprefix("auth_") for f in flags if is_enabled(f)]})


class TelegramStartView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [AuthStartIpThrottle]

    @extend_schema(request=StartSerializer, responses={201: CHALLENGE})
    def post(self, request: Request) -> Response:
        _require("auth_telegram", "auth_telegram_otp")
        ser = StartSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        challenge, link = passwordless.start_telegram(request, purpose=ser.validated_data["purpose"], locale=_locale())
        return Response(
            {"challenge_id": challenge.public_id, "expires_at": challenge.expires_at, "deep_link": link},
            status=status.HTTP_201_CREATED,
        )


class EmailStartView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [AuthStartIpThrottle, EmailSubjectThrottle]

    @extend_schema(request=EmailStartSerializer, responses={201: CHALLENGE})
    def post(self, request: Request) -> Response:
        _require("auth_email_otp")
        ser = EmailStartSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        challenge = passwordless.start_email(
            request, email=ser.validated_data["email"], purpose=ser.validated_data["purpose"], locale=_locale()
        )
        return Response(
            {"challenge_id": challenge.public_id, "expires_at": challenge.expires_at}, status=status.HTTP_201_CREATED
        )


class ChallengeStatusView(APIView):
    permission_classes = [AllowAnonymousEndpoint]

    @extend_schema(responses=inline_serializer("AuthChallengeStatus", {"status": serializers.CharField()}))
    def get(self, request: Request, challenge_id: str) -> Response:
        return Response({"status": passwordless.challenge_status(request, challenge_id)})


class ChallengeCompleteView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [AuthVerifyIpThrottle]

    @extend_schema(
        request=CompleteSerializer, responses=inline_serializer("AuthResult", {"result": serializers.CharField()})
    )
    def post(self, request: Request, challenge_id: str) -> Response:
        ser = CompleteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        code = ser.validated_data.get("code")
        challenge = AuthChallenge.objects.filter(public_id=challenge_id).only("kind").first()
        if challenge is not None:
            if challenge.kind == AuthChallenge.Kind.EMAIL:
                _require("auth_email_otp")
            else:
                _require("auth_telegram_otp" if code else "auth_telegram")
        result = passwordless.complete(request, challenge_id, code)
        body: dict[str, Any] = dict(result)
        if result["result"] == "signed_in":
            body["me"] = MeSerializer(request.user, context={"request": request}).data
        return Response(body)


class ChallengeCancelView(APIView):
    permission_classes = [AllowAnonymousEndpoint]

    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request, challenge_id: str) -> Response:
        passwordless.cancel_from_browser(request, challenge_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordlessRegisterView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [AuthVerifyIpThrottle]

    @extend_schema(request=PasswordlessRegisterSerializer, responses={201: MeSerializer})
    def post(self, request: Request) -> Response:
        _require("parent_registration")
        ser = PasswordlessRegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = passwordless.register_passwordless(
            request, full_name=ser.validated_data["full_name"], locale=ser.validated_data["preferred_locale"]
        )
        return Response(MeSerializer(user, context={"request": request}).data, status=status.HTTP_201_CREATED)


class LoginMethodListView(APIView):
    permission_classes = [IsParent]

    @extend_schema(
        responses=inline_serializer("LoginMethods", {"results": serializers.ListField(child=serializers.DictField())})
    )
    def get(self, request: Request) -> Response:
        return Response({"results": passwordless.login_methods(request.user)})  # type: ignore[arg-type]


class LoginMethodDetailView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses={204: None})
    def delete(self, request: Request, method_id: str) -> Response:
        passwordless.remove_method(request, method_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TelegramWebhookView(APIView):
    """Telegram calls this with the secret header set via setWebhook. Disabled (404) unless a secret is configured."""

    permission_classes = [AllowAnonymousEndpoint]
    authentication_classes: list[Any] = []
    throttle_classes = [TelegramWebhookThrottle]

    @extend_schema(exclude=True)
    def post(self, request: Request) -> Response:
        expected = settings.TELEGRAM_WEBHOOK_SECRET
        received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not expected:
            raise Http404
        if not secrets.compare_digest(received.encode(), expected.encode()):
            raise ProblemError("permission_denied", status_code=403)
        if isinstance(request.data, dict):
            bot.handle_update(request.data)
        return Response({"ok": True})
