from typing import Any

from django.contrib.auth.backends import BaseBackend

from .models import User


class UstozjonBackend(BaseBackend):
    """Session user loading only. Credential checks live in identity.services (phone/e-mail/PIN flows)."""

    def authenticate(self, request: Any, **credentials: Any) -> None:
        return None

    def get_user(self, user_id: int) -> User | None:
        return User.objects.filter(pk=user_id, is_active=True).first()
