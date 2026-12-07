# LEP Multi-Country Platform - Starter Project

This is a small Django + Bootstrap starter application for the Full-Stack Engineer assessment.

The UI is intentionally minimal. **Visual design is not a major assessment criterion.** Spend your time on architecture, multi-tenancy, database design, API design, security, tests, Git workflow, and technical documentation.

Note: have a look at the bottom section on what can be done different 

## 1. Requirements

- Python 3.10+
- pip
- SQLite is configured for local development. You may change to PostgreSQL and document the setup.

## 2. Run locally

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
# Optional demo countries and records (needed for country-role accounts):
python manage.py seed_data
# Optional: add one login-capable account for each role:
python manage.py seed_users
# Create another role-based user interactively:
python manage.py createuser
python manage.py runserver
```

`createsuperuser` prompts for username, email, first name, last name, and
password; superusers always receive the `LEP_ADMIN` role. `createuser` prompts
for profile details, a role, and (for country roles) one or more active country
codes, then validates the password.

`seed_users` requires the demo Westeros and Essos countries from `seed_data`.
It creates one user per role, prompting for a separate password for each new
account. Existing seeded accounts and passwords are preserved on reruns. This
command is separate from deployment bootstrap and is not run automatically.

Open http://127.0.0.1:8000/

The application includes an authenticated login page and role-aware central
and country dashboards. Sign in with the superuser or a demo account.

## User guide

### Prepare demo accounts

To try the application with each role, create the demo countries and then the
login-capable users:

```bash
python manage.py migrate
python manage.py seed_data
python manage.py seed_users
```

`seed_users` prompts for a separate password for each new account. It does not
set default passwords, and the passwords are not stored in the repository.
Existing seeded accounts and passwords are preserved on reruns.

| Username | Role | Country assignment |
| --- | --- | --- |
| `demo-lep-admin` | LEP Administrator | All active countries |
| `demo-country-admin` | Country Administrator | Westeros |
| `demo-country-officer` | Country Officer | Essos |

Open [the sign-in page](http://127.0.0.1:8000/accounts/login/) and use the
username and password entered during `seed_users`.

### Sign-in and role dashboards

The LEP Administrator lands on the central dashboard and can view country
dashboards. Country Administrators and Country Officers are directed to an
active assigned country and see country-scoped operational data.

**Sign-in page**

![VE Operations sign-in page](docs/screenshots/login.png)

**LEP Administrator**

![Central dashboard for the LEP Administrator](docs/screenshots/lep-administrator.png)

**Country Administrator**

![Westeros dashboard for the Country Administrator](docs/screenshots/country-administrator.png)

**Country Officer**

![Essos dashboard for the Country Officer](docs/screenshots/country-officer.png)

See the [full user guide](docs/USER_GUIDE.md) for role-specific details.

## Testing

Install the development dependencies and run the Django test suite with pytest.
Coverage is reported automatically and the test run fails if application coverage
falls below 70%:

```bash
pip install -r requirements.txt
python -m pytest
```

The tests use pytest-style functions, so run them with pytest. Django's
`python manage.py test` runner does not discover these function-based tests;
it discovers Django `TestCase`/`unittest.TestCase` classes instead.

## Linting

Pylint is configured with the Django plugin and an 88-character line limit.
Run it from the project root to lint the Django apps and project modules:

```bash
python -m pylint accounts api core dashboard operations tenancy ve_platform manage.py
```

Install the requirements first if Pylint is not available in the active
environment.

## Docker

The Compose stack builds the app, starts PostgreSQL, waits for its health check,
runs migrations, then starts the web service. Set `DJANGO_SECRET_KEY` and
`DB_PASSWORD` in the ignored local `.env` file (see `.env.example`):

```bash
docker compose up --build
```

Open http://localhost:8000/. Stop the services with `docker compose down`; the
PostgreSQL volume is kept.

To build and run the app container without Compose:

```bash
docker build -t lep-platform .
docker run --rm -p 8000:8000 \
  -e DJANGO_SECRET_KEY="replace-with-a-secret" \
  -e DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1" \
  lep-platform
```

The image uses Gunicorn, runs as a non-root user, and serves collected static
files through WhiteNoise. The default SQLite database is temporary inside the
container; configure PostgreSQL and run migrations as a separate deployment
step for persistent production data. Provide secrets and database settings at
runtime rather than baking them into the image.

## CI/CD and GitHub Container Registry

The GitHub Actions workflow at `.github/workflows/ci-cd.yml` runs Django checks,
verifies there are no uncommitted model migrations, executes pytest with the
existing 70% coverage threshold, lints with Pylint, and audits dependencies
with `pip-audit`. Tests run against Python 3.10 through 3.13. It also builds the
Docker image for pull requests without publishing it.

Pushes to `main` and version tags beginning with `v` publish the image to
GitHub Container Registry (GHCR) after the quality checks pass. The workflow
uses the repository's `GITHUB_TOKEN`; ensure Actions are allowed to write
packages in the repository's Actions settings. Images receive branch or
version tags, a commit-SHA tag, and `latest` for the default branch. For example:

```bash
docker pull ghcr.io/OWNER/REPOSITORY:latest
```

To enable SonarQube analysis, set the repository variable `SONAR_PROJECT_KEY`
and the Actions secret `SONAR_TOKEN`. Set `SONAR_HOST_URL` as a repository
variable when using a self-hosted SonarQube server. For SonarCloud, also set
the repository variable `SONAR_ORGANIZATION` to your SonarCloud organization
key. The quality gate is awaited when the scan runs; the scan is explicitly
skipped until its project key and token are configured.

## Vercel production deployment

The same workflow deploys the Django source to Vercel after CI and the container
build pass on pushes to `main`. Vercel runs Django with its Python serverless
runtime and serves collected static files through its CDN; it does not run the
GHCR Docker image. The GHCR image remains available separately as requested.

Add these GitHub Actions repository secrets:

- `VERCEL_TOKEN`
- `VERCEL_ORG_ID`
- `VERCEL_PROJECT_ID`

The organization and project IDs are in the `.vercel/project.json` file after
linking the repository to the Vercel project. Keep `.vercel/` out of source
control. To avoid duplicate production deployments, disable Vercel's automatic
production deployment for Git pushes if using this workflow.

Configure these production environment variables in the Vercel project:

```dotenv
DJANGO_SECRET_KEY=<strong unique secret>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=<your-production-hostname>
DB_ENGINE=postgresql
DB_NAME=<database-name>
DB_USER=<database-user>
DB_PASSWORD=<database-password>
DB_HOST=<database-host>
DB_PORT=5432
```

Use an external PostgreSQL service: Vercel's function filesystem and the
application's default SQLite database are not persistent. The workflow applies
database migrations from the GitHub runner before building and deploying, so
the production database must be reachable from GitHub Actions. Keep migrations
backward-compatible with the currently deployed application.

After a successful deployment, the workflow runs
`python manage.py bootstrap_deployment` with the Vercel production environment.
Set `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, and
`DJANGO_SUPERUSER_PASSWORD` in Vercel's production environment; mark the
password as sensitive. The command creates the initial LEP administrator only
when no superuser exists and seeds the fictional demo data only when the
database has no countries. Later deployments leave the existing administrator
and country data unchanged.

## PostgreSQL

SQLite remains the default for local development. To use PostgreSQL, install the
requirements and add the connection variables to a `.env` file in the project
root or in `ve_platform/.env`:

```dotenv
DB_ENGINE=postgresql
DB_NAME=lep_platform
DB_USER=lep_user
DB_PASSWORD=change-me
DB_HOST=localhost
DB_PORT=5432
```

Then run the usual Django commands:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

`DB_NAME` is required when PostgreSQL is selected. `DB_USER` and `DB_PASSWORD`
default to empty values, and `DB_HOST` and `DB_PORT` default to `localhost` and
`5432`. Settings load `ve_platform/.env` first and the project-root `.env` as a
fallback; variables already set in the process environment take precedence.
`.env` files are ignored by Git, so do not commit secrets. Set
`DB_ENGINE=sqlite` (or leave it unset) to use the default SQLite database.

## 3. What is already provided

- Django project and app structure.
- Basic Bootstrap layout and navigation.
- Django authentication login/logout.
- Placeholder dashboard with illustrative country cards.
- A basic health-check page.
- A small starter test.
- SQLite configuration for quick local setup.

## 4. What you are expected to design and implement

The following are intentionally **not implemented**:

- Country / tenant data model and tenant isolation.
- User-to-country assignments and role/permission model.
- Operational records and country-specific configurations.
- VE central dashboard data aggregation.
- REST API endpoints and API documentation.
- API authentication strategy beyond the starter's browser login.
- Rate limiting, throttling, abuse prevention, and security hardening.
- Production deployment architecture.

You may restructure or replace parts of the starter if you can explain why. Do not treat the existing project structure as a required architecture.

## 5. Business context

Let's End Poverty (LEP) operates in Westeros, Essos, and Ulthos. The platform should support country-level operations while allowing a central LEP team to view consolidated information.

For the assessment, use these illustrative figures only:

| Country  | Illustrative beneficiary count |
| -------- | -----------------------------: |
| Westeros |                            120 |
| Essos    |                             85 |
| Ulthos   |                             95 |

These figures are placeholders for the UI, not persisted business data. Your implementation should decide how operational data is represented and retrieved.

Suggested initial operational record fields (you may justify changes):

- Beneficiary name or reference
- Country
- District
- Program
- Status
- Registration date

Suggested user roles to consider:

- LEP Administrator: authorized to view information across all countries.
- Country Administrator: manages users and records for an assigned country.
- Country Officer: accesses permitted records for their assigned country.

You may propose a different role model if you document the reasoning.

## 6. API expectations

Implement and document APIs that provide at least the following capabilities. You may adjust URL patterns and response formats, but explain your choices.

| Capability                | Expected behaviour                                                   |
| ------------------------- | -------------------------------------------------------------------- |
| List countries            | Return only countries the authenticated user is allowed to see.      |
| Country details           | Return details for a country, subject to authorization.              |
| Central dashboard         | Return consolidated operational statistics for authorized LEP users. |
| Country dashboard         | Return statistics for one country, subject to authorization.         |
| List operational records  | Support appropriate filtering and pagination.                        |
| Create operational record | Validate input and enforce country-level permissions.                |

At least two endpoints must be functional. A stronger submission will implement the core capabilities above and include at least 30% cooverage tests.

## 7. Documentation

- **README (this file):** project overview, setup, usage, testing, and deployment instructions.
- [Changelog](CHANGELOG.md): notable changes and updates by release.
- [Contributing](CONTRIBUTING.md): development setup, contribution workflow, and quality checks.
- [Release process](RELEASE.md): version tagging, container publishing, and production deployment.
- [License](LICENSE): terms and conditions for using and distributing the project.
- [API reference](docs/API.md): API endpoints, authentication, permissions, and request/response behavior.
- [Architecture](docs/ARCHITECTURE.md): application components, tenancy, customer workflows, and CI/CD architecture.
- [Technical decisions](docs/TECHNICAL_DECISIONS.md): technology choices, rationale, and operational trade-offs.
- [User guide](docs/USER_GUIDE.md): demo account setup and role-specific dashboard screenshots.
- Deployment and CI/CD instructions are covered in the
  [Docker](#docker), [CI/CD and GitHub Container Registry](#cicd-and-github-container-registry),
  and [Vercel production deployment](#vercel-production-deployment) sections above.

## 8. Git expectations

Clone the starter app and work using your personal git repo. Commit changes incrementally using clear messages that describe the change. Do not squash your work into one final commit.

Note: Your commit history is part of the assessment. It should reflect your actual development process.

## 9. Scope and time

- Complete the assessment within 2 days of receiving it.
- The application is not expected to be production-ready.
- The Bootstrap UI is provided as a convenience. **UI polish and visual design carry little weight in the evaluation.**
- Prioritize a sound, secure, maintainable implementation and explain anything you could not complete.

## 10. Submission

Please submit your assessment by sharing a link to your personal Git repository. The repository must be set to public to allow our team to access and review your code and commit history.

Once completed, send the repository link to the email that will be communicated to you, within the two-day assessment period.

Please ensure that your repository contains all required source code, documentation, and the complete Git commit history.

Thank you for your time and interest. We wish you all the best with the assessment.git sta

## 11. Tooling used for development 
1. Github copilot as AI agent 
2. VS Code for python development 
3. Docker - postgresql database and serving local development 


## 11. What could be done different 
1. UI improvements 
2. Frontend as Single Page Application with faster interactions, improvement on UX and idependent deployability & scaling 
3. Full DevSecOps and CI/CD process implementation. Current implementation is basic 
4. Based on actual business requirements, some apps could be collapsed for simplicity
5. Release strategy implementation 

