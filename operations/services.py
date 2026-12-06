"""Business services for beneficiary record operations and dashboards."""

from django.db import transaction
from django.db.models import Count
from rest_framework.exceptions import ValidationError

from operations.models import AuditLog, BeneficiaryRecord
from tenancy.models import Country, CountryConfiguration


# Default workflow used when a country has no custom transition configuration.
DEFAULT_TRANSITIONS = {
    BeneficiaryRecord.Status.DRAFT: [BeneficiaryRecord.Status.PENDING],
    BeneficiaryRecord.Status.PENDING: [
        BeneficiaryRecord.Status.IN_REVIEW,
        BeneficiaryRecord.Status.REJECTED,
    ],
    BeneficiaryRecord.Status.IN_REVIEW: [
        BeneficiaryRecord.Status.APPROVED,
        BeneficiaryRecord.Status.REJECTED,
    ],
    BeneficiaryRecord.Status.APPROVED: [BeneficiaryRecord.Status.CLOSED],
    BeneficiaryRecord.Status.REJECTED: [BeneficiaryRecord.Status.CLOSED],
    BeneficiaryRecord.Status.CLOSED: [],
}


@transaction.atomic
def register_record(*, actor, **fields):
    """Create a beneficiary record and record its creation in the audit log."""
    record = BeneficiaryRecord.objects.create(created_by=actor, **fields)
    AuditLog.objects.create(
        country=record.country,
        record=record,
        actor=actor,
        action=AuditLog.Action.CREATED,
        changes={"status": record.status},
    )
    return record


@transaction.atomic
def update_record(*, record, actor, fields):
    """Update selected record fields and log only the values that changed."""
    old_values = {
        field: getattr(record, field)
        for field in fields
    }
    for field, value in fields.items():
        setattr(record, field, value)
    record.save(update_fields=tuple(fields) + ("updated_at",))

    changes = {
        field: {
            "from": str(old_values[field]),
            "to": str(getattr(record, field)),
        }
        for field in fields
        if old_values[field] != getattr(record, field)
    }
    if changes:
        AuditLog.objects.create(
            country=record.country,
            record=record,
            actor=actor,
            action=AuditLog.Action.UPDATED,
            changes=changes,
        )
    return record


def _workflow_transitions(country):
    """Return a country's configured workflow transitions or the defaults."""
    try:
        schema = country.configuration.workflow_schema
    except CountryConfiguration.DoesNotExist:
        return DEFAULT_TRANSITIONS

    if not schema:
        return DEFAULT_TRANSITIONS
    if not isinstance(schema, dict):
        raise ValidationError(
            {"workflow_schema": "Configured workflow schema must be an object."}
        )

    transitions = schema.get("transitions")
    if not isinstance(transitions, dict):
        raise ValidationError(
            {"workflow_schema": "Configured transitions must be an object."}
        )
    return transitions


@transaction.atomic
def transition_record(*, record, actor, target_status):
    """Atomically validate and apply a status transition for a record."""
    locked_record = BeneficiaryRecord.objects.select_for_update().get(pk=record.pk)
    transitions = _workflow_transitions(locked_record.country)
    allowed = transitions.get(locked_record.status, [])
    if not isinstance(allowed, list):
        raise ValidationError(
            {"workflow_schema": "Each transition list must be an array."}
        )
    if target_status not in allowed:
        raise ValidationError(
            {
                "status": (
                    f"Cannot transition from {locked_record.status} "
                    f"to {target_status}."
                )
            }
        )

    previous_status = locked_record.status
    locked_record.status = target_status
    locked_record.save(update_fields=("status", "updated_at"))
    AuditLog.objects.create(
        country=locked_record.country,
        record=locked_record,
        actor=actor,
        action=AuditLog.Action.STATUS_CHANGED,
        changes={"from": previous_status, "to": target_status},
    )
    return locked_record


def country_dashboard_data(country):
    """Build summary dashboard data for a specific country."""
    records = BeneficiaryRecord.objects.filter(country=country)
    statuses = dict(
        records.values("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )
    return {
        "country": {"code": country.code, "name": country.name},
        "total_records": records.count(),
        "by_status": statuses,
    }


def central_dashboard_data():
    """Build summary dashboard data across all active countries."""
    records = BeneficiaryRecord.objects.filter(country__is_active=True)
    count_by_country = {
        row["country__code"]: row["total_records"]
        for row in (
            records.values("country__code")
            .annotate(total_records=Count("id"))
            .values("country__code", "total_records")
        )
    }
    statuses = dict(
        records.values("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )
    return {
        "total_records": records.count(),
        "by_status": statuses,
        "countries": [
            {
                "code": country.code,
                "name": country.name,
                "total_records": count_by_country.get(country.code, 0),
            }
            for country in Country.objects.filter(is_active=True).order_by("name")
        ],
    }
