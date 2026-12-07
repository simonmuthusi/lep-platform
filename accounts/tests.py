from io import StringIO
from unittest.mock import patch

import pytest
from django.core.management import call_command

from accounts.models import CountryMembership, User
from tenancy.models import Country


@pytest.mark.django_db
def test_superuser_is_created_as_lep_admin():
    user = User.objects.create_superuser(
        username="global-admin",
        email="admin@example.test",
        password="safe-test-password-872!",
        role=User.Role.COUNTRY_OFFICER,
    )

    assert user.role == User.Role.LEP_ADMIN
    assert user.is_staff
    assert user.is_superuser


@pytest.mark.django_db
def test_createuser_prompts_for_role_and_country_memberships():
    country = Country.objects.create(name="Kenya", code="kenya")
    prompts = [
        "country-officer",
        "officer@example.test",
        "Amina",
        "Otieno",
        "3",
        "kenya",
    ]
    with (
        patch("builtins.input", side_effect=prompts),
        patch(
            "accounts.management.passwords.getpass",
            side_effect=["safe-test-password-872!", "safe-test-password-872!"],
        ),
    ):
        call_command("createuser", stdout=StringIO())

    user = User.objects.get(username="country-officer")
    assert user.email == "officer@example.test"
    assert user.first_name == "Amina"
    assert user.last_name == "Otieno"
    assert user.role == User.Role.COUNTRY_OFFICER
    assert not user.is_superuser
    assert CountryMembership.objects.filter(user=user, country=country).exists()


@pytest.mark.django_db
def test_createuser_lep_admin_does_not_require_country_memberships():
    prompts = ["lep-admin", "admin@example.test", "Sam", "Admin", "1"]
    with (
        patch("builtins.input", side_effect=prompts),
        patch(
            "accounts.management.passwords.getpass",
            side_effect=["safe-test-password-872!", "safe-test-password-872!"],
        ),
    ):
        call_command("createuser", stdout=StringIO())

    user = User.objects.get(username="lep-admin")
    assert user.role == User.Role.LEP_ADMIN
    assert not user.is_superuser
    assert not user.country_memberships.exists()


def test_createsuperuser_requires_profile_information():
    assert User.REQUIRED_FIELDS == ["email", "first_name", "last_name"]


@pytest.mark.django_db
def test_seed_users_creates_each_role_and_is_idempotent():
    westeros = Country.objects.create(name="Westeros", code="westeros")
    essos = Country.objects.create(name="Essos", code="essos")
    passwords = [
        "safe-password-one-872!",
        "safe-password-two-872!",
        "safe-password-three-872!",
    ]
    password_entries = [
        password
        for value in passwords
        for password in (value, value)
    ]
    with patch(
        "accounts.management.passwords.getpass",
        side_effect=password_entries,
    ):
        call_command("seed_users", stdout=StringIO())
        call_command("seed_users", stdout=StringIO())

    lep_admin = User.objects.get(username="demo-lep-admin")
    country_admin = User.objects.get(username="demo-country-admin")
    country_officer = User.objects.get(username="demo-country-officer")

    assert lep_admin.role == User.Role.LEP_ADMIN
    assert country_admin.role == User.Role.COUNTRY_ADMIN
    assert country_officer.role == User.Role.COUNTRY_OFFICER
    assert not any(
        user.is_superuser
        for user in (lep_admin, country_admin, country_officer)
    )
    assert not lep_admin.country_memberships.exists()
    assert country_admin.country_memberships.filter(
        country=westeros,
        is_active=True,
    ).exists()
    assert country_officer.country_memberships.filter(
        country=essos,
        is_active=True,
    ).exists()
    assert lep_admin.check_password(passwords[0])
    assert country_admin.check_password(passwords[1])
    assert country_officer.check_password(passwords[2])
