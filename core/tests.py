import os
from pathlib import Path
from io import StringIO
from unittest.mock import patch

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command, CommandError
from django.urls import reverse

from accounts.models import User
from operations.models import BeneficiaryRecord
from tenancy.models import Country
from ve_platform.settings import _database_settings


def test_health_endpoint_returns_ok(client):
    response = client.get(reverse("health"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_sqlite_remains_the_default_database():
    with patch.dict(os.environ, {}, clear=True):
        database = _database_settings()

    assert database["ENGINE"] == "django.db.backends.sqlite3"
    expected_path = Path(__file__).resolve().parent.parent / "db.sqlite3"
    assert database["NAME"] == expected_path


def test_sqlite_database_path_can_be_overridden():
    with patch.dict(os.environ, {"SQLITE_NAME": "test-data.sqlite3"}, clear=True):
        database = _database_settings()

    expected_path = Path(__file__).resolve().parent.parent / "test-data.sqlite3"
    assert database["NAME"] == expected_path


def test_postgresql_settings_use_environment_values():
    environment = {
        "DB_ENGINE": "postgresql",
        "DB_NAME": "lep_platform",
        "DB_USER": "lep_user",
        "DB_PASSWORD": "test-password",
        "DB_HOST": "db.example.test",
        "DB_PORT": "5433",
    }
    with patch.dict(os.environ, environment, clear=True):
        database = _database_settings()

    assert database == {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "lep_platform",
        "USER": "lep_user",
        "PASSWORD": "test-password",
        "HOST": "db.example.test",
        "PORT": "5433",
    }


def test_postgres_engine_alias_selects_postgresql_backend():
    with patch.dict(
        os.environ,
        {"DB_ENGINE": "postgres", "DB_NAME": "lep_platform"},
        clear=True,
    ):
        database = _database_settings()

    assert database["ENGINE"] == "django.db.backends.postgresql"


def test_postgresql_requires_database_name():
    with patch.dict(os.environ, {"DB_ENGINE": "postgresql"}, clear=True):
        with pytest.raises(ImproperlyConfigured, match="DB_NAME must be set"):
            _database_settings()


def test_unknown_database_engine_is_rejected():
    with patch.dict(os.environ, {"DB_ENGINE": "mysql"}, clear=True):
        with pytest.raises(ImproperlyConfigured, match="Unsupported DB_ENGINE"):
            _database_settings()


@pytest.mark.django_db
def test_deployment_bootstrap_creates_admin_and_only_seeds_empty_database():
    environment = {
        "DJANGO_SUPERUSER_USERNAME": "global-admin",
        "DJANGO_SUPERUSER_EMAIL": "admin@example.test",
        "DJANGO_SUPERUSER_PASSWORD": "safe-test-password-872!",
    }
    with patch.dict(os.environ, environment, clear=True):
        call_command("bootstrap_deployment", stdout=StringIO())

    admin = User.objects.get(username="global-admin")
    assert admin.is_superuser
    assert admin.is_staff
    assert admin.role == User.Role.LEP_ADMIN
    assert admin.check_password(environment["DJANGO_SUPERUSER_PASSWORD"])
    assert Country.objects.count() == 3

    admin.set_password("rotated-test-password-872!")
    admin.save(update_fields=["password"])
    record = BeneficiaryRecord.objects.get(reference="WES-DEMO-001")
    record.beneficiary_name = "Preserved production record"
    record.save(update_fields=["beneficiary_name"])

    with patch.dict(os.environ, {}, clear=True):
        call_command("bootstrap_deployment", stdout=StringIO())

    admin.refresh_from_db()
    record.refresh_from_db()
    assert admin.check_password("rotated-test-password-872!")
    assert record.beneficiary_name == "Preserved production record"
    assert Country.objects.count() == 3


@pytest.mark.django_db
def test_deployment_bootstrap_requires_credentials_before_seeding():
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(CommandError, match="DJANGO_SUPERUSER_USERNAME"):
            call_command("bootstrap_deployment", stdout=StringIO())

    assert not User.objects.filter(is_superuser=True).exists()
    assert Country.objects.count() == 0
