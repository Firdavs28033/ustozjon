import json
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand

from ustozjon.geo.models import Region

DATA = Path(__file__).resolve().parents[2] / "data" / "regions.json"


class Command(BaseCommand):
    help = "Load or update the list of regions from geo/data/regions.json (idempotent)."

    def handle(self, *args: Any, **options: Any) -> None:
        data = json.loads(DATA.read_text(encoding="utf-8"))
        for row in data["regions"]:
            Region.objects.update_or_create(
                code=row["code"], defaults={k: row[k] for k in ("name_uz", "name_ru", "sort")}
            )
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(data['regions'])} regions"))
