from pathlib import Path
import os

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / "ve_platform" / ".env")
load_dotenv(BASE_DIR / ".env")


def _database_settings():
    """Build Django database settings from environment variables."""

    # Default to SQLite for local development when DB_ENGINE is not provided.
    engine = os.environ.get("DB_ENGINE", "sqlite").lower()

    if engine == "sqlite":
        sqlite_name = os.environ.get("SQLITE_NAME")
        # Store the development database in the project root.
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": (
                BASE_DIR / sqlite_name
                if sqlite_name
                else BASE_DIR / "db.sqlite3"
            ),
        }

    if engine in {"postgresql", "postgres"}:
        # PostgreSQL requires a database name but allows the remaining
        # connection values to fall back to Django or environment defaults.
        name = os.environ.get("DB_NAME")
        if not name:
            raise ImproperlyConfigured(
                "DB_NAME must be set when DB_ENGINE is 'postgresql'."
            )
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": name,
            "USER": os.environ.get("DB_USER", ""),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }

    # Fail early instead of silently using an unsupported database backend.
    raise ImproperlyConfigured(
        f"Unsupported DB_ENGINE '{engine}'; use 'sqlite' or 'postgresql'."
    )


SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "development-only-key-change-before-deployment",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() == "true"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost,0.0.0.0"
    ).split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "rest_framework",
    "rest_framework.authtoken",
    "drf_spectacular",
    # Custom apps
    "core",
    "accounts",
    "tenancy",
    "operations",
    "dashboard",
    "api",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if not DEBUG:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "ve_platform.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "ve_platform.wsgi.application"
ASGI_APPLICATION = "ve_platform.asgi.application"

# Configure the active database connection and Django's custom user model.
DATABASES = {"default": _database_settings()}
AUTH_USER_MODEL = "accounts.User"

REST_FRAMEWORK = {
    # Support API token authentication and browser session authentication.
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Require authentication unless a view explicitly allows another policy.
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    # Apply custom pagination and a consistent page size to list responses.
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardResultsPagination",
    "PAGE_SIZE": 50,

    # Limit API request rates for anonymous and authenticated users.
    "DEFAULT_THROTTLE_CLASSES": [
        "core.throttling.ApiAnonRateThrottle",
        "core.throttling.ApiUserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/minute",
        "user": "120/minute",
    },
    # Convert API exceptions to the application's standardized response format.
    "EXCEPTION_HANDLER": "core.exceptions.standardized_exception_handler",
    # Generate the OpenAPI schema through drf-spectacular.
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# Configuration for the generated OpenAPI schema.
SPECTACULAR_SETTINGS = {
    "TITLE": "LEP Multi-Country Platform API",
    "DESCRIPTION": "Country-aware operations and dashboard API.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        )
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Kigali"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

# Production security settings are intentionally not fully configured.
# Document and implement appropriate settings for your deployment proposal.
