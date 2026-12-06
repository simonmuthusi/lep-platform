import os
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse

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
