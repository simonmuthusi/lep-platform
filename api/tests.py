import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import CountryMembership, User
from operations.models import AuditLog, BeneficiaryRecord
from tenancy.models import Country


pytestmark = pytest.mark.django_db


@pytest.fixture
def country_api_context():
    westeros, _ = Country.objects.get_or_create(
        code="westeros",
        defaults={"name": "Westeros"},
    )
    essos, _ = Country.objects.get_or_create(
        code="essos",
        defaults={"name": "Essos"},
    )
    officer = User.objects.create_user(
        username="country-officer",
        password="safe-test-password-872!",
        role=User.Role.COUNTRY_OFFICER,
    )
    CountryMembership.objects.create(user=officer, country=westeros)
    client = APIClient()
    client.force_authenticate(officer)
    return client, westeros, essos


def test_api_root_lists_all_versioned_endpoint_routes(country_api_context):
    client, _, _ = country_api_context
    response = client.get(reverse("api-root"))

    assert response.status_code == 200
    assert set(response.data) == {
        "token (POST)",
        "users (GET, POST)",
        "countries (GET)",
        "country detail (GET)",
        "country dashboard (GET)",
        "programs (GET)",
        "central dashboard (GET)",
        "records (GET, POST)",
        "record detail (GET, PATCH)",
        "record transition (POST)",
    }


def test_country_list_only_returns_assigned_countries(country_api_context):
    client, _, _ = country_api_context
    response = client.get(reverse("api-countries"))

    assert response.status_code == 200
    assert [country["code"] for country in response.data["results"]] == ["westeros"]


def test_record_creation_creates_audit_log(country_api_context):
    client, _, _ = country_api_context
    response = client.post(
        reverse("record-list"),
        {
            "country": "westeros",
            "reference": "W-001",
            "beneficiary_name": "Test beneficiary",
            "district": "North",
            "custom_data": {"source": "intake"},
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["status"] == BeneficiaryRecord.Status.DRAFT
    assert AuditLog.objects.filter(action=AuditLog.Action.CREATED).count() == 1


@pytest.fixture
def country_admin_context():
    country = Country.objects.create(code="westeros-admin", name="Westeros Admin")
    admin = User.objects.create_user(
        username="country-admin",
        password="safe-test-password-872!",
        role=User.Role.COUNTRY_ADMIN,
    )
    CountryMembership.objects.create(user=admin, country=country)
    client = APIClient()
    client.force_authenticate(admin)
    return client, country


def test_country_admin_can_create_an_officer_in_assigned_country(country_admin_context):
    client, country = country_admin_context
    response = client.post(
        reverse("api-users"),
        {
            "username": "new-officer",
            "password": "Another-safe-password-489!",
            "role": User.Role.COUNTRY_OFFICER,
            "country_codes": [country.code],
        },
        format="json",
    )

    assert response.status_code == 201
    created_user = User.objects.get(username="new-officer")
    assert created_user.role == User.Role.COUNTRY_OFFICER
    assert CountryMembership.objects.filter(
        user=created_user,
        country=country,
        is_active=True,
    ).exists()


def test_country_admin_cannot_grant_lep_admin_role(country_admin_context):
    client, _ = country_admin_context
    response = client.post(
        reverse("api-users"),
        {
            "username": "forbidden-global-admin",
            "password": "Another-safe-password-489!",
            "role": User.Role.LEP_ADMIN,
        },
        format="json",
    )

    assert response.status_code == 403
    assert not User.objects.filter(username="forbidden-global-admin").exists()
