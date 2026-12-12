import getpass
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from ustozjon.identity import services
from ustozjon.identity.models import RoleCode


class Command(BaseCommand):
    help = "Create a staff account. The password is read interactively (or from --password-stdin)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--email", required=True)
        parser.add_argument(
            "--role", required=True, choices=sorted(r.value for r in RoleCode if r not in ("PARENT", "STUDENT"))
        )
        parser.add_argument("--password-stdin", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        password = input() if options["password_stdin"] else getpass.getpass("Password: ")
        if len(password) < 12:
            raise CommandError("Staff passwords must be at least 12 characters")
        user = services.create_staff_user(email=options["email"], password=password, role=options["role"])
        self.stdout.write(self.style.SUCCESS(f"Created staff user {user.public_id}; set up TOTP at first login"))
