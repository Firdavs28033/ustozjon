"""Catalogue of known feature flags with their initial (default) state. Values live in the database."""

KNOWN_FLAGS: list[tuple[str, bool, str]] = [
    ("parent_registration", True, "Parent sign-up (any enabled method)"),
    ("auth_telegram", True, "Parent sign-in with Telegram one-click confirmation (ADR-0012)"),
    ("auth_telegram_otp", True, "Parent sign-in with a code sent by the Telegram bot (ADR-0012)"),
    ("auth_email_otp", True, "Parent sign-in with an e-mail one-time code (ADR-0012)"),
    ("auth_sms", False, "Parent sign-up with phone + SMS OTP: off until an SMS provider is approved"),
    ("auth_google", False, "Google sign-in: not implemented"),
    ("student_login", True, "Child login with username and PIN"),
    ("studio", True, "Ustozjon Studio API (staff, MFA required)"),
    ("guardian_invites", True, "Invite a second guardian (FR-005)"),
    ("data_requests", True, "Parent data export and deletion requests (FR-009)"),
    ("media_library", True, "Studio image uploads for lessons (F-17); rollback switch for Phase 2"),
    ("learning_content", True, "Students read published lessons (Phase 2 CMS)"),
    ("live_classes", False, "Live classes: disabled until approved"),
    ("video_lessons", False, "Recorded video lessons: later phase"),
    ("ai_tutor", False, "AI Ustozjon: disabled until budget is approved (OD-06)"),
]
