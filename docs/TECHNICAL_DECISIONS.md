# Technical decisions

This document records current technology choices and any trade offs or operational considerations made. In production setup, some decisions could be different based on business goals and organisational structures

## Application architecture

- **1. Django monolith with app boundaries:** Instead of deploying microservices for different applications, responsibilities are separated into `accounts`, `tenancy`, `operations`, `dashboard`, `api`, and `core` apps. This keeps local development and deployment straighforward and allows simplified data access across business operations. The trade off is that components are not independently deployable or scalable as separate services.
- **2. Runtime and framework:** The project targets Python 3.10+ and constrains
  Django to LTS versions `>=5.2,<5.3`. Django supplies the ORM, authentication, session, admin, migrations, templates, WSGI, and ASGI entry points for faster development. The choice of framework is by the client.
- **3. UI and Frontend:**. No separate frontend runtime or service framework is introduced.The tradeoff is that UI is tightly coupled with backend on deployments. 

## Persistence and data model
- **1. Relational database:** PostgreSQL is supported through Django's database backend. Optionally SQLite is also supported for local developments. 
- **2. Shared-schema country tenancy:** Countries share one relational schema. Country-owned programs, records, and audit entries carry explicit country foreign keys; users are assigned through separate country memberships. Querysets and permissions scope access to active memberships, while LEP administrators can operate across active countries. This supports cross-country reporting without duplicating schemas, but makes consistently applying tenant filters and write checks essential. Trade off is on using separate databases for each of the countries allowing isolated access and idependent scalability on the domains. 
- **3. Custom user and role model:** `accounts.User` extends Django's
  `AbstractUser` to implement extra role based permissions (`LEP_ADMIN`, `COUNTRY_ADMIN`, or `COUNTRY_OFFICER`). This allows simplified permission controls.
- **4. Auditability and workflow integrity:** Record creation, updates, and status transitions use business services that write audit events. Workflow transitions validate the configured state graph and update the record and  audit log within a transaction. This keeps those changes consistent; it does not replace a broader operational audit-retention or monitoring policy.

## API, authentication, and authorization

- **1. REST API:** RESTful APIs are chosen due to simplicity and flexibility. Impmentation is done with Django REST framework. APIs are versioned as best practice. 
- **2. Authentication:** Session based authentication is preferred for browser use. Token based authentication is preferred for API access and integration. OAuth, JWT, SSO, and identity federation are not implemented.
- **3. Authorization and tenant isolation:** Authentication is required. Endpoint permissions and tenant-filtered querysets enforce ole- and country-level access.
- **4. API schema and interactive documentation:** drf-spectacular
  (`>=0.28,<1`) generates an OpenAPI schema at `/api/schema/`; Swagger UI is
  available at `/api/docs/`, and DRF's browsable API is available under
  `/api/v1/`. The schema is generated from the API implementation, reducing
  divergence between endpoint behavior and API reference documentation.
- **5. Pagination, errors, and throttling:** Collection responses use
  page-number pagination with default of 50 and max of 200. DRF throttles are configured for 30 anonymous and 120 authenticated requests per minute. These defaults provide predictable response sizes and basic abuse control; no external shared cache is configured, so throttle coordination across multiple application instances must be addressed before horizontal scaling. These configurations can be changed in settings.

## Web interface

- **1. Django templates and Bootstrap:** The application uses server-rendered Django templates with Bootstrap 5.3.3 loaded from a CDN and a small local stylesheet. No single page application architecture is implemented at the moment.

## Configuration and security posture

- **1. Environment-based configuration:** Leveraging .env file ensured that deployment environment variables can be tracked and mantained seprately as a best practice and without tracking on version control systems like Github
- **2. Development defaults are not production settings:** While debug is preferred for development, production deployments must explicitly set a secret key, disable debug mode, configure allowed hosts, and review HTTPS, cookie, CSRF, database, and static-file settings. Production security is intentionally not fully configured here.
- **3. No identity or operations platform selected:** There is no configured identity federation, external cache, monitoring/telemetry platform, or deployment architecture. These remain deployment decisions rather than implemented project components.

## Source control and branching

- **1. Main-based, short-lived branches:** The contributing workflow starts focused
  work from the current `main` branch and submits it through a pull request. Pull requests trigger CI; the release process expects changes to be merged  to `main` before a version is tagged. 
- **2. Different triggers for deployment and releases:** Pushes to `main` run the
  production Vercel deployment. Annotated `vMAJOR.MINOR.PATCH` tags publish a
  versioned GHCR image and commit-SHA tag, but do not deploy to Vercel. This
  separates continuous deployment from container release tagging.
- **3. Policy boundary:** The repository documents focused branches and pull
  requests deliberately do not define a required branch naming convention, merge
  strategy, or GitHub branch-protection rules. Required status checks and review policies should be configured in repository settings if enforcement
  is needed.

## Development and testing tools

- **1. Dependency management:** Dependencies are declared in `requirements.txt`
  and installed with `pip`; Please see the [README.md](./README.md) file on installation
- **2. Automated tests:** Tests use pytest due to it's simplicity and wide industry usage. A minimum of 70% test coverage is required. In production environment, consider having higher or 100% coverage especially on key modules. 
- **3. Demo data:** Users can be seeded using the command ```bash ./manage.py seed_users ``` while country data can be seeded using the command ```bash ./manage.py seed_data ``` 
- **4. Pylint linting:** Pylint (`>=3.3,<5`) and `pylint-django` (`>=2.6,<3`) are
  development dependencies. `pyproject.toml` enables the Django plugin,
  selects `ve_platform.settings`, ignores migrations, and sets an 88-character
  line limit with selected style and complexity messages disabled. Run
  the following from the repository root:

## Containerization and delivery

- **1. Docker image:** Leveraging docker enabled having standardised environments for development & production, high portability, resource efficiency and process isolation allowing rapid deployments and mantainability of the application. 
- **2. Gunicorn and static files:** The runtime uses Gunicorn (`>=23,<24`) as the
  WSGI server for `ve_platform.wsgi:application`, binding to port 8000 with
  two workers and writing access/error logs to standard output. WhiteNoise
  serves collected static assets in production using compressed manifest
  storage. This avoids a separate static-file server for the application,
  while worker count and resource limits may need tuning for a real deployment.
- **3. Docker Compose:** `compose.yaml` allows local development and network setups. Note that compose is a convenient local integration stack, not a production orchestrator.
- **4. GitHub Actions CI/CD:** `.github/workflows/ci-cd.yml` runs Django checks,
  verifies migrations are committed, and runs pytest on Python 3.10-3.13.
  Pylint, `pip-audit`, and optional SonarQube analysis run on Python 3.13.
  After quality succeeds, a Docker image is built without publishing on pull
  requests and other workflow triggers. Pushes to `main` and version tags
  beginning with `v` publish to GHCR using `GITHUB_TOKEN`, with reference,
  commit-SHA, and default-branch `latest` tags plus SBOM and provenance
  attestations. This keeps pull-request validation distinct from publication.
- **5. SonarQube:** The workflow runs SonarQube analysis for code smells
- **6. Vercel deployment:** A push to `main` deploys the Django source to Vercel
  after quality checks and the container-build job pass. Vercel allows frictionless application hosting and scaling on battle tested environment allowing developers to focus more on delivering value. 
