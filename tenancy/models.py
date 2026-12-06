from django.db import models

from core.models import CountryScopedModel, UUIDTimeStampedModel
from core.querysets import TenantQuerySet


class Country(UUIDTimeStampedModel):
    """Represent a country supported by the platform."""

    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=32, unique=True)
    is_active = models.BooleanField(default=True)
    objects = TenantQuerySet.as_manager()

    class Meta:
        ordering = ("name",)
        indexes = [models.Index(fields=("is_active", "name"))]

    def __str__(self):
        return self.name


class CountryConfiguration(UUIDTimeStampedModel):
    """Store workflow and settings configuration for a country."""

    country = models.OneToOneField(
        Country,
        on_delete=models.CASCADE,
        related_name="configuration",
    )
    workflow_schema = models.JSONField(default=dict, blank=True)
    settings = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.country} configuration"


class Program(CountryScopedModel):
    """Represent a program offered within a country."""

    name = models.CharField(max_length=120)
    code = models.SlugField(max_length=48)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(
                fields=("country", "code"),
                name="unique_program_code_per_country",
            ),
        ]
        indexes = [
            models.Index(fields=("country", "is_active")),
        ]

    def __str__(self):
        return f"{self.name} ({self.country.code})"
