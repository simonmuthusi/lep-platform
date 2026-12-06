from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import CountryScopedModel


class BeneficiaryRecord(CountryScopedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING = "PENDING", "Pending"
        IN_REVIEW = "IN_REVIEW", "In review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CLOSED = "CLOSED", "Closed"

    reference = models.CharField(max_length=64)
    beneficiary_name = models.CharField(max_length=160)
    district = models.CharField(max_length=120, blank=True)
    program = models.ForeignKey(
        "tenancy.Program",
        on_delete=models.PROTECT,
        related_name="beneficiary_records",
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    custom_data = models.JSONField(default=dict, blank=True)
    registered_at = models.DateField(default=timezone.localdate, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="created_beneficiary_records",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("-registered_at", "-created_at")
        constraints = [
            models.UniqueConstraint(
                fields=("country", "reference"),
                name="unique_beneficiary_reference_per_country",
            ),
        ]
        indexes = [
            models.Index(fields=("country", "status")),
            models.Index(fields=("country", "registered_at")),
        ]

    def __str__(self):
        return f"{self.reference} - {self.beneficiary_name}"


class AuditLog(CountryScopedModel):
    class Action(models.TextChoices):
        CREATED = "CREATED", "Created"
        UPDATED = "UPDATED", "Updated"
        STATUS_CHANGED = "STATUS_CHANGED", "Status changed"

    record = models.ForeignKey(
        BeneficiaryRecord,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
        null=True,
        blank=True,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="operations_audit_logs",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=24, choices=Action.choices)
    changes = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("country", "created_at")),
            models.Index(fields=("record", "created_at")),
        ]

    def __str__(self):
        return f"{self.action} - {self.country.code}"
