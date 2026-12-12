import json
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ustozjon.geo.models import District, Region

DATA = Path(__file__).resolve().parents[2] / "data" / "districts.json"


class Command(BaseCommand):
    help = "Load or update districts from geo/data/districts.json (idempotent; regions must be loaded first)."

    def handle(self, *args: Any, **options: Any) -> None:
        data = json.loads(DATA.read_text(encoding="utf-8"))
        regions = {r.code: r for r in Region.objects.all()}
        with transaction.atomic():
            for row in data["districts"]:
                region = regions.get(row["code"].split("-")[0])
                if region is None:
                    raise CommandError(f"Unknown region for district {row['code']}; run load_regions first")
                District.objects.update_or_create(
                    code=row["code"],
                    defaults={
                        "region": region,
                        "name_uz": row["name_uz"],
                        "name_ru": row["name_ru"],
                        "sort": row["sort"],
                    },
                )
        status = data.get("verification_status", "UNVERIFIED")
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(data['districts'])} districts (verification: {status})"))
