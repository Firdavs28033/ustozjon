from django.urls import path

from . import passwordless_views as pv
from . import views as v

urlpatterns = [
    path("auth/csrf/", v.CsrfView.as_view(), name="auth-csrf"),
    path("auth/otp/request/", v.OtpRequestView.as_view(), name="auth-otp-request"),
    path("auth/parent/register/", v.ParentRegisterView.as_view(), name="auth-parent-register"),
    path("auth/login/", v.LoginView.as_view(), name="auth-login"),
    path("auth/logout/", v.LogoutView.as_view(), name="auth-logout"),
    path("auth/student/login/", v.StudentLoginView.as_view(), name="auth-student-login"),
    path("auth/student/handoff/", v.StudentHandoffLoginView.as_view(), name="auth-student-handoff"),
    path("me/", v.MeView.as_view(), name="me"),
    path("me/sessions/", v.SessionListView.as_view(), name="me-sessions"),
    path("me/sessions/<uuid:session_id>/", v.SessionDetailView.as_view(), name="me-session-detail"),
    path("staff/mfa/totp/setup/", v.TotpSetupView.as_view(), name="staff-totp-setup"),
    path("staff/mfa/totp/verify/", v.TotpVerifyView.as_view(), name="staff-totp-verify"),
    path("studio/whoami/", v.StudioWhoAmIView.as_view(), name="studio-whoami"),
    path("parent/consent-documents/", v.ConsentDocumentListView.as_view(), name="parent-consent-documents"),
    path("parent/consents/", v.ConsentListView.as_view(), name="parent-consents"),
    path(
        "parent/consents/<uuid:consent_id>/withdraw/", v.ConsentWithdrawView.as_view(), name="parent-consent-withdraw"
    ),
    path("parent/children/", v.ChildListView.as_view(), name="parent-children"),
    path("parent/children/<uuid:child_id>/", v.ChildDetailView.as_view(), name="parent-child-detail"),
    path("parent/children/<uuid:child_id>/handoff/", v.ChildHandoffView.as_view(), name="parent-child-handoff"),
    path(
        "parent/children/<uuid:child_id>/guardian-invites/",
        v.GuardianInviteCreateView.as_view(),
        name="parent-guardian-invite",
    ),
    path("parent/children/<uuid:child_id>/guardians/", v.GuardianListView.as_view(), name="parent-guardians"),
    path(
        "parent/children/<uuid:child_id>/guardians/<uuid:link_id>/",
        v.GuardianDetailView.as_view(),
        name="parent-guardian-detail",
    ),
    path(
        "parent/children/<uuid:child_id>/guardians/<uuid:link_id>/approve/",
        v.GuardianApproveView.as_view(),
        name="parent-guardian-approve",
    ),
    path("parent/guardian-invites/accept/", v.GuardianInviteAcceptView.as_view(), name="parent-guardian-invite-accept"),
    path("parent/data-requests/", v.DataRequestListView.as_view(), name="parent-data-requests"),
    path(
        "parent/data-requests/<uuid:request_id>/download/",
        v.DataRequestDownloadView.as_view(),
        name="parent-data-request-download",
    ),
    path(
        "parent/data-requests/<uuid:request_id>/cancel/",
        v.DataRequestCancelView.as_view(),
        name="parent-data-request-cancel",
    ),
    path("studio/staff-invites/", v.StaffInviteListView.as_view(), name="studio-staff-invites"),
    path(
        "studio/staff-invites/<uuid:invite_id>/revoke/",
        v.StaffInviteRevokeView.as_view(),
        name="studio-staff-invite-revoke",
    ),
    path("auth/methods/", pv.AuthMethodsView.as_view(), name="auth-methods"),
    path("auth/telegram/start/", pv.TelegramStartView.as_view(), name="auth-telegram-start"),
    path("auth/telegram/webhook/", pv.TelegramWebhookView.as_view(), name="auth-telegram-webhook"),
    path("auth/email/start/", pv.EmailStartView.as_view(), name="auth-email-start"),
    path("auth/challenges/<uuid:challenge_id>/", pv.ChallengeStatusView.as_view(), name="auth-challenge-status"),
    path(
        "auth/challenges/<uuid:challenge_id>/complete/",
        pv.ChallengeCompleteView.as_view(),
        name="auth-challenge-complete",
    ),
    path("auth/challenges/<uuid:challenge_id>/cancel/", pv.ChallengeCancelView.as_view(), name="auth-challenge-cancel"),
    path(
        "auth/parent/register/passwordless/",
        pv.PasswordlessRegisterView.as_view(),
        name="auth-parent-register-passwordless",
    ),
    path("me/login-methods/", pv.LoginMethodListView.as_view(), name="me-login-methods"),
    path("me/login-methods/<uuid:method_id>/", pv.LoginMethodDetailView.as_view(), name="me-login-method-detail"),
    path("auth/staff/accept-invite/", v.StaffAcceptInviteView.as_view(), name="auth-staff-accept-invite"),
]
