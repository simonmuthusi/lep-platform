# Technical decisions

This document records the implementation's current technology choices, the
reasoning behind them, and the trade-offs or operational considerations that
follow. It describes the repository as it exists; it does not imply that
production infrastructure has been selected or configured.

## Application architecture

- **Django monolith with app boundaries:** The server-rendered site, business
  logic, and REST API run in one Django project. Responsibilities are separated
  into `accounts`, `tenancy`, `operations`, `dashboard`, `api`, and `core`
  apps. This keeps local development and deployment straightforward and allows
  Django transactions and ORM relationships to span the business operations.
  The trade-off is that the components are not independently deployable or
  scalable as separate services.
- **Runtime and framework:** The project targets Python 3.10+ and constrains
  Django to `>=5.2,<5.3`. Django supplies the ORM, authentication, sessions,
  admin, migrations, templates, WSGI, and ASGI entry points. No separate
  frontend runtime or service framework is introduced.

## Persistence and data model

- **Relational database:** SQLite is the default for local development.
  PostgreSQL is supported through Django's database backend and
  `psycopg[binary]`; `DB_ENGINE` selects the backend and the connection is
  configured through environment variables. SQLite lowers setup friction;
  PostgreSQL is available as an option for deployments needing a production
  relational database. A
  production database has not been selected by this repository.
- **Shared-schema country tenancy:** Countries share one relational schema.
  Country-owned programs, records, and audit entries carry explicit country
  foreign keys; users are assigned through separate country memberships.
  Querysets and permissions scope access to active memberships, while LEP
  administrators can operate across active countries. This supports
  cross-country reporting without duplicating schemas, but makes consistently
  applying tenant filters and write checks essential.
- **Custom user and role model:** `accounts.User` extends Django's
  `AbstractUser`, and `AUTH_USER_MODEL` points to it. A single role
  (`LEP_ADMIN`, `COUNTRY_ADMIN`, or `COUNTRY_OFFICER`) is kept separate from
  country memberships. This retains Django's built-in password and account
  behavior while allowing one user to work in multiple countries. The current
  model does not provide configurable per-action roles or a general-purpose
  policy engine.
- **Identifiers and timestamps:** Shared UUID/timestamp model mixins give
  country and country-scoped operational entities UUID primary keys and
  `created_at`/`updated_at` fields. The Django user retains its conventional
  integer primary key. UUIDs reduce reliance on sequential identifiers in
  public resource URLs, at the cost of less compact identifiers and indexes.
- **Flexible country data:** Django `JSONField` is used for country settings,
  workflow configuration, and record-specific `custom_data`; stable,
  frequently queried relationships and attributes remain relational columns.
  PostgreSQL stores JSON fields as JSONB, while SQLite supports local
  development. This allows country-specific fields without a schema migration
  for every variation, but validation and consistency of the flexible data
  remain application responsibilities.
- **Auditability and workflow integrity:** Record creation, updates, and
  status transitions use business services that write audit events. Workflow
  transitions validate the configured state graph and update the record and
  audit log within a transaction. This keeps those changes consistent; it does
  not replace a broader operational audit-retention or monitoring policy.

## API, authentication, and authorization

- **REST API:** Django REST framework is constrained to `>=3.15,<4`. Endpoints
  are grouped under `/api/v1/`, use JSON, and use DRF serializers for input
  validation and response representation. This provides a consistent API
  surface alongside the Django application without introducing a second
  backend. The API is versioned by URL prefix.
- **Authentication:** DRF token authentication is used for API clients, and
  session authentication is enabled for browser use. Django's username and
  password authentication and configured password validators are retained.
  This supports both command-line/API clients and the browsable interface
  without a separate identity service. OAuth, JWT, SSO, and identity
  federation are not implemented.
- **Authorization and tenant isolation:** Authentication is required by
  default. Endpoint permissions and tenant-filtered querysets enforce
  role- and country-level access. Out-of-scope record details are returned as
  not found to avoid disclosing whether a record exists. Read visibility and
  write permissions are checked separately; new endpoints must use the same
  scoping and write-check conventions.
- **API schema and interactive documentation:** drf-spectacular
  (`>=0.28,<1`) generates an OpenAPI schema at `/api/schema/`; Swagger UI is
  available at `/api/docs/`, and DRF's browsable API is available under
  `/api/v1/`. The schema is generated from the API implementation, reducing
  divergence between endpoint behavior and API reference documentation.
- **Pagination, errors, and throttling:** Collection responses use
  page-number pagination, defaulting to 50 entries and allowing a maximum of
  200. A custom exception handler wraps API errors consistently. DRF throttles
  are configured for 30 anonymous and 120 authenticated requests per minute.
  These defaults provide predictable response sizes and basic abuse control;
  no external shared cache is configured, so throttle coordination across
  multiple application instances must be addressed before horizontal scaling.

## Web interface

- **Django templates and Bootstrap:** The application uses server-rendered
  Django templates with Bootstrap 5.3.3 loaded from a CDN and a small local
  stylesheet. This keeps the UI implementation lightweight and avoids a
  separate frontend build pipeline. The CDN introduces an external runtime
  dependency; a deployment with stricter availability or supply-chain
  requirements could serve pinned assets locally.
- **Django admin:** Django's built-in admin is included for operational
  management. It complements, rather than replaces, the role-checked
  application API and user-facing pages.

## Configuration and security posture

- **Environment-based configuration:** `python-dotenv` loads `.env` files from
  the project and `ve_platform` directories, while process environment
  variables can supply deployment settings. Database selection and connection
  values, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` are
  configurable without changing source. `.env` files and the local SQLite
  database are excluded by `.gitignore`.
- **Development defaults are not production settings:** The code defaults
  `DEBUG` to true and has a development-only secret-key fallback. Production
  deployments must explicitly set a secret key, disable debug mode, configure
  allowed hosts, and review HTTPS, cookie, CSRF, database, and static-file
  settings. Production security is intentionally not fully configured here.
- **No identity or operations platform selected:** There is no configured
  identity federation, external cache, monitoring/telemetry platform, or
  deployment architecture. These remain deployment decisions rather than
  implemented project components.

## Development and testing tools

- **Dependency management:** Dependencies are declared in `requirements.txt`
  and installed with `pip`; the README recommends a Python virtual
  environment. No `pyproject.toml`, `setup.cfg`, or separate JavaScript package
  manifest is present.
- **Automated tests:** Tests use pytest (`>=8.3,<9`),
  pytest-django (`>=4.11,<5`), and pytest-cov (`>=6,<7`). `pytest.ini`
  configures Django settings, test file discovery, database reuse, strict
  markers, and coverage reporting. `.coveragerc` sets a 70% minimum for
  application code and excludes migrations and test modules from the measured
  source. Django's `manage.py` remains available for framework management
  commands; the README notes that the function-style tests should be run with
  pytest.
- **Demo data:** The `seed_data` Django management command creates fictional
  countries, configurations, programs, and beneficiary records for local
  exploration. It is not a production data migration or a source of real
  operational data.
- **Build and delivery tooling:** No Docker configuration, CI workflow,
  deployment manifest, or configured linter/formatter is present. Build,
  release, and deployment automation therefore remain outside the current
  implementation.
