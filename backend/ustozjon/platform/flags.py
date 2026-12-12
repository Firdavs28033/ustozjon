"""Catalogue of known feature flags with their initial (default) state. Values live in the database."""

KNOWN_FLAGS: list[tuple[str, bool, str]] = [
    ("parent_registration", True, "Parent sign-up with phone OTP"),
    ("student_login", True, "Child login with username and PIN"),
    ("studio", True, "Ustozjon Studio API (staff, MFA required)"),
    ("guardian_invites", False, "Invite a second guardian (Phase 1 stretch)"),
    ("data_requests", False, "Parent data export/delete requests (later phase)"),
    ("live_classes", False, "Live classes: disabled until approved"),
    ("video_lessons", False, "Recorded video lessons: later phase"),
    ("ai_tutor", False, "AI Ustozjon: disabled until budget is approved (OD-06)"),
]
