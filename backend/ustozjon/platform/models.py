from django.contrib.postgres.fields import ArrayField
from django.core.validators import MaxValueValidator, RegexValidator
from django.db import models

from ustozjon.core.models import TimeStampedModel

flag_key_validator = RegexValidator(r"^[a-z][a-z0-9_]{1,63}$")


class FeatureFlag(TimeStampedModel):
    """Server-authoritative feature flag (TECHNICAL_SPEC §4.4). Disabled endpoints answer 404."""

    key = models.CharField(max_length=64, unique=True, validators=[flag_key_validator])
    enabled = models.BooleanField(default=False)
    rollout_percent = models.PositiveSmallIntegerField(default=100, validators=[MaxValueValidator(100)])
    roles = ArrayField(models.CharField(max_length=32), default=list, blank=True)
    allow_user_ids = ArrayField(models.BigIntegerField(), default=list, blank=True)
    deny_user_ids = ArrayField(models.BigIntegerField(), default=list, blank=True)
    description = models.CharField(max_length=300, blank=True)
    owner = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "feature_flag"
        constraints = [
            models.CheckConstraint(condition=models.Q(rollout_percent__lte=100), name="flag_rollout_lte_100"),
        ]

    def __str__(self) -> str:
        return self.key


class AppSetting(TimeStampedModel):
    key = models.CharField(max_length=64, unique=True, validators=[flag_key_validator])
    value_json = models.JSONField(default=dict)
    schema_json = models.JSONField(default=dict, blank=True)
    updated_by_id = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "app_setting"
