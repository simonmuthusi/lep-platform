from io import StringIO

import pytest
from django.core.management import call_command
from django.db.models import Count

from operations.models import AuditLog, BeneficiaryRecord
from tenancy.models import Country, CountryConfiguration, Program


@pytest.mark.django_db
def test_seed_data_is_idempotent_and_creates_country_scoped_demo_data():
    call_command("seed_data", stdout=StringIO())
    call_command("seed_data", stdout=StringIO())

    assert Country.objects.count() == 3
    assert CountryConfiguration.objects.count() == 3
    assert Program.objects.count() == 3
    assert BeneficiaryRecord.objects.count() == 300
    assert AuditLog.objects.filter(action=AuditLog.Action.CREATED).count() == 300
    assert {
        row["country__code"]: row["total"]
        for row in BeneficiaryRecord.objects.values("country__code").annotate(
            total=Count("id")
        )
    } == {
        "essos": 85,
        "ulthos": 95,
        "westeros": 120,
    }

    essos = Country.objects.get(code="essos")
    assert essos.configuration.settings["required_custom_fields"] == [
        "displacement_status",
        "livelihood",
    ]
    record = BeneficiaryRecord.objects.get(reference="ESS-DEMO-001")
    assert record.country == essos
    assert record.custom_data["displacement_status"] == "host_community"
