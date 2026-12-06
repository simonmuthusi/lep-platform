import pytest
from django.urls import reverse

from accounts.models import CountryMembership, User
from operations.models import BeneficiaryRecord
from tenancy.models import Country


pytestmark = pytest.mark.django_db


@pytest.fixture
def westeros():
    country, _ = Country.objects.get_or_create(
        code="westeros",
        defaults={"name": "Westeros"},
    )
    return country


@pytest.fixture
def officer(westeros):
    user = User.objects.create_user(
        username="dashboard-officer",
        password="safe-test-password-872!",
        role=User.Role.COUNTRY_OFFICER,
    )
    CountryMembership.objects.create(user=user, country=westeros)
    return user


def test_country_user_lands_on_assigned_country_dashboard(client, officer):
    client.force_login(officer)

    response = client.get(reverse("dashboard"))

    assert response.status_code == 302
    assert response.url == reverse("country-dashboard", args=("westeros",))


def test_country_dashboard_renders_persisted_records(client, officer, westeros):
    BeneficiaryRecord.objects.create(
        country=westeros,
        reference="W-UI-001",
        beneficiary_name="Dashboard record",
    )
    client.force_login(officer)

    response = client.get(
        reverse("country-dashboard", args=("westeros",))
    )

    assert response.status_code == 200
    content = response.content.decode()
    assert "Dashboard record" in content
    assert "W-UI-001" in content
