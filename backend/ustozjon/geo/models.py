from django.db import models

from ustozjon.core.models import TimeStampedModel


class Region(TimeStampedModel):
    code = models.CharField(max_length=16, unique=True)
    name_uz = models.CharField(max_length=100)
    name_ru = models.CharField(max_length=100)
    sort = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "region"
        ordering = ["sort", "code"]

    def __str__(self) -> str:
        return self.code


class District(TimeStampedModel):
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="districts")
    code = models.CharField(max_length=16, unique=True)
    name_uz = models.CharField(max_length=100)
    name_ru = models.CharField(max_length=100)
    sort = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "district"
        ordering = ["sort", "code"]

    def __str__(self) -> str:
        return self.code
