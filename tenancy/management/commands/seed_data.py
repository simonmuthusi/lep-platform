from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from operations.models import AuditLog, BeneficiaryRecord
from tenancy.models import Country, CountryConfiguration, Program


# Allowed status changes for seeded beneficiary records. Each status maps to
# its valid next states; an empty list marks a terminal state.
WORKFLOW_TRANSITIONS = {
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

COUNTRY_DATA = (
    {
        "name": "Westeros",
        "code": "westeros",
        "beneficiary_count": 120,
        "settings": {"required_custom_fields": ["household_size", "assistance_type"]},
        "program": {
            "name": "Household Assistance",
            "code": "household-assistance",
            "description": "Sample household assistance program.",
        },
        "records": (
            {
                "reference": "WES-DEMO-001",
                "beneficiary_name": "Sample Westeros Household 001",
                "district": "North District",
                "status": BeneficiaryRecord.Status.PENDING,
                "custom_data": {"household_size": 4, "assistance_type": "food"},
            },
            {
                "reference": "WES-DEMO-002",
                "beneficiary_name": "Sample Westeros Household 002",
                "district": "River District",
                "status": BeneficiaryRecord.Status.IN_REVIEW,
                "custom_data": {"household_size": 2, "assistance_type": "cash"},
            },
        ),
    },
    {
        "name": "Essos",
        "code": "essos",
        "beneficiary_count": 85,
        "settings": {"required_custom_fields": ["displacement_status", "livelihood"]},
        "program": {
            "name": "Livelihood Support",
            "code": "livelihood-support",
            "description": "Sample livelihoods and resilience program.",
        },
        "records": (
            {
                "reference": "ESS-DEMO-001",
                "beneficiary_name": "Sample Essos Household 001",
                "district": "Harbor District",
                "status": BeneficiaryRecord.Status.APPROVED,
                "custom_data": {
                    "displacement_status": "host_community",
                    "livelihood": "trading",
                },
            },
            {
                "reference": "ESS-DEMO-002",
                "beneficiary_name": "Sample Essos Household 002",
                "district": "Market District",
                "status": BeneficiaryRecord.Status.DRAFT,
                "custom_data": {
                    "displacement_status": "displaced",
                    "livelihood": "farming",
                },
            },
        ),
    },
    {
        "name": "Ulthos",
        "code": "ulthos",
        "beneficiary_count": 95,
        "settings": {
            "required_custom_fields": [
                "island_community",
                "accessibility_needs",
            ]
        },
        "program": {
            "name": "Community Resilience",
            "code": "community-resilience",
            "description": "Sample community resilience program.",
        },
        "records": (
            {
                "reference": "ULT-DEMO-001",
                "beneficiary_name": "Sample Ulthos Household 001",
                "district": "Coastal District",
                "status": BeneficiaryRecord.Status.REJECTED,
                "custom_data": {
                    "island_community": True,
                    "accessibility_needs": "none",
                },
            },
            {
                "reference": "ULT-DEMO-002",
                "beneficiary_name": "Sample Ulthos Household 002",
                "district": "Highland District",
                "status": BeneficiaryRecord.Status.CLOSED,
                "custom_data": {
                    "island_community": False,
                    "accessibility_needs": "mobility_support",
                },
            },
        ),
    },
)


class Command(BaseCommand):
    help = "Seed the database with fictional LEP demo countries and operational data."

    @transaction.atomic
    def handle(self, *args, **options):
        created_records = 0

        for country_data in COUNTRY_DATA:
            country, _ = Country.objects.update_or_create(
                code=country_data["code"],
                defaults={
                    "name": country_data["name"],
                    "is_active": True,
                },
            )
            CountryConfiguration.objects.update_or_create(
                country=country,
                defaults={
                    "workflow_schema": {"transitions": WORKFLOW_TRANSITIONS},
                    "settings": country_data["settings"],
                },
            )
            program, _ = Program.objects.update_or_create(
                country=country,
                code=country_data["program"]["code"],
                defaults={
                    "name": country_data["program"]["name"],
                    "description": country_data["program"]["description"],
                    "is_active": True,
                },
            )

            sample_records = country_data["records"]
            for number in range(1, country_data["beneficiary_count"] + 1):
                sample = sample_records[(number - 1) % len(sample_records)]
                record_data = sample
                if number > len(sample_records):
                    reference_prefix = sample["reference"].rsplit("-", 1)[0]
                    record_data = {
                        **sample,
                        "reference": f"{reference_prefix}-{number:03d}",
                        "beneficiary_name": (
                            f"Sample {country_data['name']} Household {number:03d}"
                        ),
                    }
                record, created = BeneficiaryRecord.objects.update_or_create(
                    country=country,
                    reference=record_data["reference"],
                    defaults={
                        "beneficiary_name": record_data["beneficiary_name"],
                        "district": record_data["district"],
                        "program": program,
                        "status": record_data["status"],
                        "custom_data": record_data["custom_data"],
                        "registered_at": timezone.localdate(),
                        "created_by": None,
                    },
                )
                if created:
                    AuditLog.objects.create(
                        country=country,
                        record=record,
                        action=AuditLog.Action.CREATED,
                        changes={
                            "seeded": True,
                            "status": record.status,
                        },
                    )
                    created_records += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded 3 countries, their configurations and programs, "
                f"and {created_records} new sample records."
            )
        )
