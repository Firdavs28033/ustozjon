from typing import Any

from django.core.management.base import BaseCommand

from ustozjon.platform.flags import KNOWN_FLAGS
from ustozjon.platform.services import ensure_flags


class Command(BaseCommand):
    help = "Create known feature flags with default values (does not override existing ones)."

    def handle(self, *args: Any, **options: Any) -> None:
        ensure_flags(KNOWN_FLAGS)
        self.stdout.write(self.style.SUCCESS(f"Ensured {len(KNOWN_FLAGS)} feature flags"))
