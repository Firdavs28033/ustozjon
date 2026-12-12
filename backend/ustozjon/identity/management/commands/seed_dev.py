"""Development seed: draft consent documents, regions and flags. Synthetic data only; refused in production."""

from typing import Any

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ustozjon.identity.models import ConsentDocument

DRAFT_CONSENTS: list[dict[str, Any]] = [
    {
        "code": "child_data_processing",
        "required_for_child_profile": True,
        "uz": (
            "Bola ma’lumotlarini qayta ishlashga rozilik (QORALAMA)",
            "QORALAMA — yuridik matn emas. Haqiqiy matn huquqshunos ko‘rib chiqqanidan keyin qo‘shiladi.",
        ),
        "ru": (
            "Согласие на обработку данных ребёнка (ЧЕРНОВИК)",
            "ЧЕРНОВИК — не юридический текст. Настоящий текст будет добавлен после проверки юристом.",
        ),
    },
    {
        "code": "terms_of_service",
        "required_for_child_profile": True,
        "uz": ("Foydalanish shartlari (QORALAMA)", "QORALAMA — yuridik matn emas."),
        "ru": ("Условия использования (ЧЕРНОВИК)", "ЧЕРНОВИК — не юридический текст."),
    },
]


class Command(BaseCommand):
    help = "Seed development data (draft consent documents, regions, flags). Refused in production."

    def handle(self, *args: Any, **options: Any) -> None:
        if settings.ENVIRONMENT == "production":
            raise CommandError("seed_dev is not allowed in production")
        for doc in DRAFT_CONSENTS:
            for locale in ("uz", "ru"):
                title: str = doc[locale][0]
                body: str = doc[locale][1]
                ConsentDocument.objects.get_or_create(
                    code=doc["code"],
                    version=1,
                    locale=locale,
                    defaults={
                        "title": title,
                        "body_md": body,
                        "is_legal_draft": True,
                        "required_for_child_profile": doc["required_for_child_profile"],
                        "effective_at": timezone.now(),
                    },
                )
        call_command("load_regions")
        call_command("load_districts")
        call_command("ensure_flags")
        self.stdout.write(self.style.SUCCESS("Development seed complete (draft consent texts are NOT legal texts)"))
