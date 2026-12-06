import os
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase
from django.urls import reverse

from ve_platform.settings import _database_settings


class HealthEndpointTests(TestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class DatabaseSettingsTests(TestCase):
    def test_sqlite_remains_the_default_database(self):
        with patch.dict(os.environ, {}, clear=True):
            database = _database_settings()

        self.assertEqual(database["ENGINE"], "django.db.backends.sqlite3")
        self.assertEqual(
            database["NAME"],
            Path(__file__).resolve().parent.parent / "db.sqlite3",
        )

    def test_postgresql_settings_use_environment_values(self):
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

        self.assertEqual(
            database,
            {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "lep_platform",
                "USER": "lep_user",
                "PASSWORD": "test-password",
                "HOST": "db.example.test",
                "PORT": "5433",
            },
        )

    def test_postgresql_requires_database_name(self):
        with patch.dict(os.environ, {"DB_ENGINE": "postgresql"}, clear=True):
            with self.assertRaisesMessage(ImproperlyConfigured, "DB_NAME must be set"):
                _database_settings()

    def test_unknown_database_engine_is_rejected(self):
        with patch.dict(os.environ, {"DB_ENGINE": "mysql"}, clear=True):
            with self.assertRaisesMessage(ImproperlyConfigured, "Unsupported DB_ENGINE"):
                _database_settings()
