from typing import Any

from django.http import Http404
from django.utils.decorators import method_decorator
from django.utils.translation import get_language
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from ustozjon.core import services as core_services
from ustozjon.core.errors import ProblemError
from ustozjon.core.permissions import AllowAnonymousEndpoint
from ustozjon.core.services import run_idempotent
from ustozjon.identity import crypto, invitations, privacy, selectors, services
from ustozjon.identity.models import ParentProfile
from ustozjon.identity.permissions import HasPermissionCode, IsParent, IsStaff, IsStaffWithMfa
from ustozjon.platform.services import require_flag

from . import serializers as s

# ---------------------------------------------------------------- throttles (SECURITY T2, OD-17: no 3rd-party CAPTCHA)


class IpThrottle(SimpleRateThrottle):
    """Per-IP limit applied to every caller.

    DRF's AnonRateThrottle silently skips authenticated requests, which left signed-in endpoints (guardian
    invites, TOTP verification) unthrottled (security review F-01).
    """

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class UserThrottle(SimpleRateThrottle):
    """Per-account limit for authenticated actions with external side effects (SMS, exports)."""

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        if not request.user or not request.user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class AuthIpThrottle(IpThrottle):
    scope = "auth_ip"


class OtpRequestIpThrottle(IpThrottle):
    scope = "otp_request_ip"


class OtpVerifyThrottle(IpThrottle):
    scope = "otp_verify"


class StudentLoginIpThrottle(IpThrottle):
    scope = "student_login_ip"


class GuardianInviteUserThrottle(UserThrottle):
    """Each invitation sends an SMS: cap per parent to prevent SMS pumping."""

    scope = "guardian_invite_user"


class DataRequestUserThrottle(UserThrottle):
    """Caps new export/deletion requests; listing is not limited."""

    scope = "data_request_user"

    def allow_request(self, request: Request, view: Any) -> bool:
        return request.method != "POST" or super().allow_request(request, view)


class OtpRequestPhoneThrottle(SimpleRateThrottle):
    """Limits SMS pumping per phone number regardless of IP."""

    scope = "otp_request_phone"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        phone = request.data.get("phone") if isinstance(request.data, dict) else None
        if not phone:
            return None
        return self.cache_format % {"scope": self.scope, "ident": crypto.keyed_hash(str(phone), "throttle")}


def _parent(request: Request) -> ParentProfile:
    return request.user.parent_profile  # type: ignore[union-attr]


OK = inline_serializer("Ok", {"ok": serializers.BooleanField()})


# ---------------------------------------------------------------- auth


class CsrfView(APIView):
    permission_classes = [AllowAnonymousEndpoint]

    @extend_schema(responses=OK)
    @method_decorator(ensure_csrf_cookie)
    def get(self, request: Request) -> Response:
        return Response({"ok": True})


class OtpRequestView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [OtpRequestIpThrottle, OtpRequestPhoneThrottle]

    @extend_schema(request=s.OtpRequestSerializer, responses={202: OK})
    @require_flag("parent_registration")
    @require_flag("auth_sms")
    def post(self, request: Request) -> Response:
        ser = s.OtpRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.request_otp(ser.validated_data["phone"], ser.validated_data["purpose"], (get_language() or "uz")[:2])
        return Response({"ok": True}, status=status.HTTP_202_ACCEPTED)


class ParentRegisterView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [OtpVerifyThrottle]

    @extend_schema(request=s.ParentRegisterSerializer, responses={201: s.MeSerializer})
    @require_flag("parent_registration")
    @require_flag("auth_sms")
    def post(self, request: Request) -> Response:
        ser = s.ParentRegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        user = services.register_parent(
            request,
            phone=d["phone"],
            otp_code=d["otp_code"],
            password=d["password"],
            full_name=d["full_name"],
            locale=d["preferred_locale"],
            email=d.get("email"),
        )
        return Response(s.MeSerializer(user, context={"request": request}).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [AuthIpThrottle]

    @extend_schema(request=s.LoginSerializer, responses=s.MeSerializer)
    def post(self, request: Request) -> Response:
        ser = s.LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = services.login_with_password(
            request, identifier=ser.validated_data["identifier"], password=ser.validated_data["password"]
        )
        return Response(s.MeSerializer(user, context={"request": request}).data)


class StudentLoginView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [StudentLoginIpThrottle]

    @extend_schema(request=s.StudentLoginSerializer, responses=s.MeSerializer)
    @require_flag("student_login")
    def post(self, request: Request) -> Response:
        ser = s.StudentLoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = services.login_student(request, username=ser.validated_data["username"], pin=ser.validated_data["pin"])
        return Response(s.MeSerializer(user, context={"request": request}).data)


class StudentHandoffLoginView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [StudentLoginIpThrottle]

    @extend_schema(request=s.HandoffLoginSerializer, responses=s.MeSerializer)
    @require_flag("student_login")
    def post(self, request: Request) -> Response:
        ser = s.HandoffLoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        if request.user.is_authenticated:
            services.logout(request)
        user = services.login_with_handoff(request, token=ser.validated_data["token"])
        return Response(s.MeSerializer(user, context={"request": request}).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses=OK)
    def post(self, request: Request) -> Response:
        services.logout(request)
        return Response({"ok": True})


# ---------------------------------------------------------------- me


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=s.MeSerializer)
    def get(self, request: Request) -> Response:
        return Response(s.MeSerializer(request.user, context={"request": request}).data)

    @extend_schema(request=s.MeSerializer, responses=s.MeSerializer)
    def patch(self, request: Request) -> Response:
        ser = s.MeSerializer(request.user, data=request.data, partial=True, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class SessionListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=s.SessionSerializer(many=True))
    def get(self, request: Request) -> Response:
        qs = selectors.active_sessions_of(request.user)  # type: ignore[arg-type]
        return Response({"results": s.SessionSerializer(qs[:100], many=True, context={"request": request}).data})


class SessionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={204: None})
    def delete(self, request: Request, session_id: str) -> Response:
        session = selectors.active_sessions_of(request.user).filter(public_id=session_id).first()  # type: ignore[arg-type]
        if session is None:
            raise Http404
        services.revoke_session(request.user, session)  # type: ignore[arg-type]
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- staff MFA and Studio


class TotpSetupView(APIView):
    permission_classes = [IsStaff]

    @extend_schema(
        request=None, responses=inline_serializer("TotpSetup", {"provisioning_uri": serializers.CharField()})
    )
    def post(self, request: Request) -> Response:
        uri = services.begin_totp_setup(request.user)  # type: ignore[arg-type]
        return Response({"provisioning_uri": uri})


class TotpVerifyView(APIView):
    permission_classes = [IsStaff]
    throttle_classes = [AuthIpThrottle]

    @extend_schema(request=s.TotpVerifySerializer, responses=s.MeSerializer)
    def post(self, request: Request) -> Response:
        ser = s.TotpVerifySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.verify_totp(request, request.user, ser.validated_data["code"])  # type: ignore[arg-type]
        return Response(s.MeSerializer(request.user, context={"request": request}).data)


class StudioWhoAmIView(APIView):
    """Minimal Studio endpoint proving the MFA gate (AC1-3). Content APIs arrive in Phase 2."""

    permission_classes = [IsStaffWithMfa]

    @extend_schema(responses=s.MeSerializer)
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        return Response(s.MeSerializer(request.user, context={"request": request}).data)


# ---------------------------------------------------------------- parent: consent and children


class ConsentDocumentListView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses=s.ConsentDocumentSerializer(many=True))
    def get(self, request: Request) -> Response:
        docs = services.current_consent_documents((get_language() or "uz")[:2])
        return Response({"results": s.ConsentDocumentSerializer(docs, many=True).data})


class ConsentListView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses=s.ConsentRecordSerializer(many=True))
    def get(self, request: Request) -> Response:
        qs = selectors.consents_of(_parent(request))[:100]
        return Response({"results": s.ConsentRecordSerializer(qs, many=True).data})

    @extend_schema(request=s.ConsentGrantSerializer, responses={201: s.ConsentRecordSerializer})
    def post(self, request: Request) -> Response:
        ser = s.ConsentGrantSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        record = services.grant_consent(request, _parent(request), ser.validated_data["document"])
        return Response(s.ConsentRecordSerializer(record).data, status=status.HTTP_201_CREATED)


class ConsentWithdrawView(APIView):
    permission_classes = [IsParent]

    @extend_schema(request=None, responses=s.ConsentRecordSerializer)
    def post(self, request: Request, consent_id: str) -> Response:
        record = selectors.consents_of(_parent(request)).filter(public_id=consent_id).first()
        if record is None:
            raise Http404
        services.withdraw_consent(request, record)
        return Response(s.ConsentRecordSerializer(record).data)


class ChildListView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses=s.ChildSerializer(many=True))
    def get(self, request: Request) -> Response:
        qs = selectors.children_of(_parent(request))[:100]
        return Response({"results": s.ChildSerializer(qs, many=True).data})

    @extend_schema(request=s.ChildCreateSerializer, responses={201: s.ChildSerializer})
    def post(self, request: Request) -> Response:
        ser = s.ChildCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        profile = services.create_child(request, _parent(request), services.ChildInput(**ser.validated_data))
        return Response(s.ChildSerializer(profile).data, status=status.HTTP_201_CREATED)


class ChildDetailView(APIView):
    """Object policy: the child must be actively linked to the requesting parent (queryset scoping)."""

    permission_classes = [IsParent]

    def _child(self, request: Request, child_id: str) -> Any:
        child = selectors.child_of(_parent(request), child_id)
        if child is None:
            raise Http404  # 404, not 403: do not reveal that another family's child exists
        return child

    @extend_schema(responses=s.ChildSerializer)
    def get(self, request: Request, child_id: str) -> Response:
        return Response(s.ChildSerializer(self._child(request, child_id)).data)

    @extend_schema(request=s.ChildUpdateSerializer, responses=s.ChildSerializer)
    def patch(self, request: Request, child_id: str) -> Response:
        child = self._child(request, child_id)
        ser = s.ChildUpdateSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        services.update_child(request, _parent(request), child, ser.validated_data)
        child.refresh_from_db()
        return Response(s.ChildSerializer(child).data)


class ChildHandoffView(APIView):
    permission_classes = [IsParent]

    @extend_schema(request=None, responses={201: inline_serializer("Handoff", {"token": serializers.CharField()})})
    @require_flag("student_login")
    def post(self, request: Request, child_id: str) -> Response:
        child = selectors.child_of(_parent(request), child_id)
        if child is None:
            raise Http404
        return Response({"token": services.create_handoff(_parent(request), child)}, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------- guardian invitations (FR-005)


class GuardianInviteCreateView(APIView):
    permission_classes = [IsParent]
    throttle_classes = [AuthIpThrottle, GuardianInviteUserThrottle]

    @extend_schema(request=s.GuardianInviteCreateSerializer, responses={201: OK})
    @require_flag("guardian_invites")
    def post(self, request: Request, child_id: str) -> Response:
        child = selectors.child_of(_parent(request), child_id)
        if child is None:
            raise Http404
        ser = s.GuardianInviteCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invitations.create_guardian_invite(
            request,
            _parent(request),
            child,
            email=ser.validated_data.get("email"),
            phone=ser.validated_data.get("phone"),
        )
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


class GuardianListView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses=s.GuardianLinkSerializer(many=True))
    def get(self, request: Request, child_id: str) -> Response:
        child = selectors.child_of(_parent(request), child_id)
        if child is None:
            raise Http404
        return Response({"results": s.GuardianLinkSerializer(selectors.guardian_links_of(child), many=True).data})


class GuardianApproveView(APIView):
    permission_classes = [IsParent]

    @extend_schema(request=None, responses=s.GuardianLinkSerializer)
    @require_flag("guardian_invites")
    def post(self, request: Request, child_id: str, link_id: str) -> Response:
        child = selectors.child_of(_parent(request), child_id)
        if child is None:
            raise Http404
        link = invitations.approve_guardian_link(request, _parent(request), child, link_id)
        return Response(s.GuardianLinkSerializer(link).data)


class GuardianDetailView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses={204: None})
    def delete(self, request: Request, child_id: str, link_id: str) -> Response:
        child = selectors.child_of(_parent(request), child_id)
        if child is None:
            raise Http404
        invitations.revoke_guardian_link(request, _parent(request), child, link_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class GuardianInviteAcceptView(APIView):
    permission_classes = [IsParent]
    throttle_classes = [AuthIpThrottle]

    @extend_schema(request=s.TokenSerializer, responses=s.GuardianLinkSerializer)
    @require_flag("guardian_invites")
    def post(self, request: Request) -> Response:
        ser = s.TokenSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        link = invitations.accept_guardian_invite(request, _parent(request), ser.validated_data["token"])
        return Response(s.GuardianLinkSerializer(link).data)


# ---------------------------------------------------------------- staff invitations (F-06)


class StaffInviteListView(APIView):
    permission_classes = [IsStaffWithMfa, HasPermissionCode("identity.staff.manage")]

    @extend_schema(responses=s.StaffInviteSerializer(many=True))
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        return Response({"results": s.StaffInviteSerializer(selectors.staff_invites()[:100], many=True).data})

    @extend_schema(request=s.StaffInviteCreateSerializer, responses={201: s.StaffInviteSerializer})
    @require_flag("studio")
    def post(self, request: Request) -> Response:
        ser = s.StaffInviteCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invite = invitations.create_staff_invite(
            request,
            request.user,  # type: ignore[arg-type]
            ser.validated_data["email"],
            ser.validated_data["role"],
        )
        return Response(s.StaffInviteSerializer(invite).data, status=status.HTTP_201_CREATED)


class StaffInviteRevokeView(APIView):
    permission_classes = [IsStaffWithMfa, HasPermissionCode("identity.staff.manage")]

    @extend_schema(request=None, responses=s.StaffInviteSerializer)
    @require_flag("studio")
    def post(self, request: Request, invite_id: str) -> Response:
        invite = selectors.staff_invites().filter(public_id=invite_id).first()
        if invite is None:
            raise Http404
        invitations.revoke_staff_invite(request, request.user, invite)  # type: ignore[arg-type]
        return Response(s.StaffInviteSerializer(invite).data)


class StaffAcceptInviteView(APIView):
    permission_classes = [AllowAnonymousEndpoint]
    throttle_classes = [AuthIpThrottle]

    @extend_schema(request=s.StaffAcceptSerializer, responses={201: OK})
    def post(self, request: Request) -> Response:
        ser = s.StaffAcceptSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        invitations.accept_staff_invite(request, ser.validated_data["token"], ser.validated_data["password"])
        # No session is started: the new staff member signs in and sets up TOTP before using Studio.
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------- data export and deletion (FR-009, FR-222)


class DataRequestListView(APIView):
    permission_classes = [IsParent]
    throttle_classes = [DataRequestUserThrottle]

    @extend_schema(responses=s.DataRequestSerializer(many=True))
    @require_flag("data_requests")
    def get(self, request: Request) -> Response:
        qs = selectors.data_requests_of(_parent(request))[:50]
        return Response({"results": s.DataRequestSerializer(qs, many=True).data})

    @extend_schema(request=s.DataRequestCreateSerializer, responses={201: s.DataRequestSerializer})
    @require_flag("data_requests")
    def post(self, request: Request) -> Response:
        key = request.headers.get("Idempotency-Key", "")
        if not 8 <= len(key) <= 128:
            raise ProblemError("idempotency_key_required")
        ser = s.DataRequestCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = dict(ser.validated_data)
        # Re-authentication (F-02): the current password, or a sign-in within AUTH_RECENT_SECONDS for passwordless
        # accounts. The password never reaches the idempotency fingerprint or any stored record.
        password = d.pop("password", "")
        if password:
            if not request.user.check_password(password):
                raise ProblemError("reauth_failed", status_code=403)
        elif not services.has_recent_authentication(request):
            raise ProblemError("reauth_required", status_code=403)
        parent = _parent(request)
        child = None
        if d.get("child_id"):
            child = selectors.child_of(parent, str(d["child_id"]))
            if child is None:
                raise Http404

        def operation() -> tuple[int, Any]:
            if d["kind"] == "EXPORT":
                data_request = privacy.request_export(request, parent, child)
            else:
                data_request = privacy.request_deletion(request, parent, child)
            return status.HTTP_201_CREATED, s.DataRequestSerializer(data_request).data

        code, body = run_idempotent(
            key=key,
            actor_id=request.user.pk,  # type: ignore[arg-type]
            endpoint="parent.data_requests.create",
            request_data=d,
            operation=operation,
        )
        return Response(body, status=code)


class DataRequestDownloadView(APIView):
    permission_classes = [IsParent]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    @require_flag("data_requests")
    def get(self, request: Request, request_id: str) -> Response:
        data_request = (
            selectors.data_requests_of(_parent(request))
            .filter(public_id=request_id, kind="EXPORT", status="READY")
            .first()
        )
        if data_request is None:
            raise Http404
        payload = privacy.read_export(data_request)
        core_services.audit("identity.data_export.downloaded", actor=request.user, obj=data_request, request=request)
        response = Response(payload)
        response["Content-Disposition"] = f'attachment; filename="ustozjon-export-{data_request.public_id}.json"'
        return response


class DataRequestCancelView(APIView):
    permission_classes = [IsParent]

    @extend_schema(request=None, responses=s.DataRequestSerializer)
    @require_flag("data_requests")
    def post(self, request: Request, request_id: str) -> Response:
        data_request = selectors.data_requests_of(_parent(request)).filter(public_id=request_id).first()
        if data_request is None:
            raise Http404
        privacy.cancel_deletion(request, _parent(request), data_request)
        return Response(s.DataRequestSerializer(data_request).data)
