import uuid

from django.db import models

from core.querysets import TenantQuerySet

# Assessment task:
# Design the country/tenant, user assignment, country configuration, and
# operational record models. Add constraints and indexes where appropriate.


class UUIDTimeStampedModel(models.Model):
    """Abstract base model providing UUID primary keys and timestamp fields."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class CountryScopedModel(UUIDTimeStampedModel):
    """Abstract base model for records that belong to one country tenant."""

    country = models.ForeignKey(
        "tenancy.Country",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_records",
    )
    objects = TenantQuerySet.as_manager()

    class Meta:
        abstract = True
