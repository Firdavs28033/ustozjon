from django.db.models import QuerySet

from .models import District, Region


def regions() -> QuerySet[Region]:
    return Region.objects.all()


def districts_of(region_code: str) -> QuerySet[District]:
    return District.objects.filter(region__code=region_code)


def district_by_code(code: str) -> District | None:
    return District.objects.filter(code=code).first()
