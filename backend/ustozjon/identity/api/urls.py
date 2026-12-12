from django.urls import path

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
]
