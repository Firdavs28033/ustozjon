"""Bot texts (uz/ru via gettext). Neutral, security-focused; no advertising or urgency."""

from django.utils import translation
from django.utils.translation import gettext as _


def bot_locale(language_code: str | None) -> str:
    return "ru" if (language_code or "").lower().startswith("ru") else "uz"


def t(key: str, locale: str, **params: str) -> str:
    with translation.override(locale):
        texts = {
            "welcome": _(
                "This is the Ustozjon sign-in bot. Open it from the Ustozjon website with the "
                "“Sign in with Telegram” button."
            ),
            "link_invalid": _("This sign-in link is invalid or has expired. Start again on the Ustozjon website."),
            "confirm": _(
                "Sign in to Ustozjon?\n\nRequested from: %(device)s\nTime: %(time)s UTC\n\n"
                "If you did not just try to sign in on the Ustozjon website, press “Cancel”. "
                "Never confirm a request someone else asked you to confirm."
            ),
            "confirm_link": _(
                "Add this Telegram account as a sign-in method for your Ustozjon account?\n\n"
                "Requested from: %(device)s\nTime: %(time)s UTC"
            ),
            "btn_yes": _("Yes, sign in"),
            "btn_code": _("Sign in with a code"),
            "btn_cancel": _("Cancel"),
            "approved": _("Confirmed. Return to the browser where you started."),
            "cancelled": _("Cancelled. Nobody was signed in."),
            "code": _("Your Ustozjon sign-in code: %(code)s\nIt is valid for 5 minutes. Never share it with anyone."),
            "code_wait": _("A code was sent a moment ago. Please wait a minute before asking again."),
            "expired": _("This request is no longer valid."),
            "notice_login": _(
                "New sign-in to your Ustozjon account (%(method)s) from %(device)s. "
                "If this was not you, sign out all sessions in the parent cabinet."
            ),
            "notice_method_added": _(
                "A sign-in method (%(method)s) was added to your Ustozjon account. "
                "If this was not you, contact support."
            ),
            "notice_method_removed": _(
                "A sign-in method (%(method)s) was removed from your Ustozjon account. "
                "If this was not you, contact support."
            ),
        }
        text = texts[key]
        return text % params if params else text
