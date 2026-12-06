from datetime import date, timedelta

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


def test_country_dashboard_paginates_records(client, officer, westeros):
    for index in range(11):
        BeneficiaryRecord.objects.create(
            country=westeros,
            reference=f"W-PAGE-{index:03}",
            beneficiary_name=f"Dashboard record {index}",
            registered_at=date(2026, 1, 1) + timedelta(days=index),
        )
    client.force_login(officer)
    url = reverse("country-dashboard", args=("westeros",))

    first_page = client.get(url)
    second_page = client.get(url, {"page": 2})

    assert first_page.status_code == 200
    first_content = " ".join(first_page.content.decode().split())
    assert "Dashboard record 10" in first_content
    assert "Dashboard record 0" not in first_content
    assert "Showing 1–10 of 11 records" in first_content
    assert "?page=2" in first_content

    assert second_page.status_code == 200
    second_content = " ".join(second_page.content.decode().split())
    assert "Dashboard record 0" in second_content
    assert "Dashboard record 10" not in second_content
    assert "Showing 11–11 of 11 records" in second_content
