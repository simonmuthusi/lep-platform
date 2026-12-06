"""Configure the Django accounts application."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Set default model settings and the application package name."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
