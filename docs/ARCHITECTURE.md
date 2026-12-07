# Architecture

This document describes the application's runtime boundaries, customer-facing
workflows, and the delivery pipeline. The diagrams reflect the current Django
implementation and the GitHub Actions workflow.

## Application architecture

<!-- mermaid-checked: no \xqxn, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->

```mermaid
flowchart TD
    subgraph aClient["Client Layer"]
        aBrowser["Browser"]
        aApiClient["API Client"]
    end
    subgraph aApplication["Application Layer"]
        aDjango["Django 5.2"]
        aUi["Templates and Dashboard"]
        aRest["Django REST Framework"]
        aDomain["Accounts, Tenancy, Operations"]
        aShared["Core Permissions and Tenant Querysets"]
        aStatic["WhiteNoise Static Files"]
    end
    subgraph aData["Data Layer"]
        aPostgres[("PostgreSQL Production")]
        aSqlite[("SQLite Local Development")]
    end

    aBrowser -->|"HTML requests"| aDjango
    aDjango -->|"routes pages"| aUi
    aApiClient -->|"REST requests"| aRest
    aRest -->|"delegates"| aDomain
    aUi -->|"uses"| aDomain
    aShared -.->|"scopes access"| aRest
    aShared -.->|"scopes access"| aUi
    aDomain -->|"production data"| aPostgres
    aDomain -.->|"local data"| aSqlite
    aDjango -->|"serves production assets"| aStatic
    aStatic -->|"static files"| aBrowser
```

### Technology stack summary

| Layer              | Technology              | Version          | Purpose                                             |
| ------------------ | ----------------------- | ---------------- | --------------------------------------------------- |
| Runtime            | Python                  | 3.10-3.13 in CI  | Django application runtime                          |
| Web application    | Django                  | 5.2              | Authentication, server-rendered pages, admin        |
| API                | Django REST Framework   | 3.x              | Token/session-authenticated REST endpoints          |
| API schema         | drf-spectacular         | 0.28+            | OpenAPI schema and Swagger UI                       |
| Persistence        | PostgreSQL              | 17 in Compose    | Persistent production-style relational data         |
| Local persistence  | SQLite                  | Django default   | Lightweight local development and tests             |
| Production serving | Gunicorn and WhiteNoise | 23.x and 6.9+    | WSGI serving and static asset delivery              |
| CI/CD              | GitHub Actions          | Workflow-defined | Quality checks, container publishing, Vercel deploy |

### Data storage and external services

The application uses PostgreSQL for persistent deployments and defaults to
SQLite for local development. Country configuration and beneficiary custom
fields use JSON fields; PostgreSQL stores these as JSONB. The runtime has no
external business API or message broker integration. GitHub Actions publishes
container images to GHCR and deploys the Django source to Vercel; production
Vercel settings connect to an external PostgreSQL service.

### Key architectural decisions

- Django apps separate accounts, country tenancy, operations, dashboards, and
  shared authorization/queryset behavior.
- Country-scoped querysets and explicit role/membership checks enforce tenant
  access; LEP administrators can view cross-country summaries.
- Record creation, updates, state transitions, and their audit entries use
  database transactions in the operations service layer.

## Component relationships

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->

```mermaid
flowchart LR
    subgraph cPresentation["Presentation"]
        cDashboard["Dashboard Views"]
        cApi["Versioned API Views"]
        cAdmin["Django Admin"]
    end
    subgraph cBusiness["Business Logic"]
        cAccounts["Account Services"]
        cOperations["Operations Services"]
        cTenancy["Tenancy Views and Models"]
    end
    subgraph cData["Data Access"]
        cTenantQuery["Tenant Querysets"]
        cModels["Django Models"]
        cDatabase[("PostgreSQL or SQLite")]
    end
    subgraph cCrosscutting["Cross-Cutting"]
        cPermissions["Role and Country Permissions"]
        cAuth["Django and API Authentication"]
    end

    cDashboard -->|"aggregates and lists"| cOperations
    cDashboard -->|"reads country data"| cTenancy
    cApi -->|"manages users"| cAccounts
    cApi -->|"reads country data"| cTenancy
    cApi -->|"manages records"| cOperations
    cAccounts -->|"persists users and memberships"| cModels
    cOperations -->|"persists records and audit logs"| cModels
    cTenancy -->|"persists countries and programs"| cModels
    cTenantQuery -->|"filters by membership"| cModels
    cModels -->|"ORM queries"| cDatabase
    cPermissions -.->|"authorizes"| cDashboard
    cPermissions -.->|"authorizes"| cApi
    cAuth -.->|"protects"| cDashboard
    cAuth -.->|"protects"| cApi
    cAdmin -->|"manages records"| cModels
```

### Component inventory

| Component                 | Layer          | Type                       | Responsibility                                                           |
| ------------------------- | -------------- | -------------------------- | ------------------------------------------------------------------------ |
| Dashboard views           | Presentation   | Django views               | Render central and country dashboards                                    |
| Versioned API views       | Presentation   | DRF views/viewsets         | Expose account, country, dashboard, and record endpoints                 |
| Django admin              | Presentation   | Admin site                 | Administrative access to registered application models                   |
| Account services          | Business logic | Service functions          | Create users and country memberships atomically                          |
| Operations services       | Business logic | Service functions          | Register, update, transition, and aggregate records                      |
| Tenancy                   | Business logic | Models and API views       | Manage countries, programs, and country configuration                    |
| Tenant querysets          | Data access    | Queryset helpers           | Restrict country-scoped records to user memberships                      |
| Django models             | Data access    | ORM models                 | Persist users, memberships, countries, programs, records, and audit logs |
| Core permissions and auth | Cross-cutting  | Permissions and middleware | Authenticate requests and enforce role/country access                    |

## Customer workflows

### Sign-in and dashboard access

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->

```mermaid
flowchart TD
    wUser["LEP Admin or Country User"] -->|"opens platform"| wLogin["Sign In"]
    wLogin -->|"credentials"| wAuth["Authenticated"]
    wAuth -->|"no"| wLogin
    wAuth -->|"yes"| wRole["LEP Administrator"]
    wRole -->|"yes"| wCentral["Central Dashboard"]
    wRole -->|"no"| wMembership["Active Country Membership"]
    wMembership -->|"no"| wDenied["Access Denied"]
    wMembership -->|"yes"| wCountry["Assigned Country Dashboard"]
    wCentral -->|"review country totals"| wRead["View Operational Data"]
    wCountry -->|"review scoped records"| wRead
    wRead -->|"request a change"| wWrite["Country Write Permission"]
    wWrite -->|"no"| wWriteDenied["Write Not Allowed"]
    wWrite -->|"yes"| wAction["Create or Update Record"]
```

LEP administrators land on the central dashboard. Country administrators and
officers are directed to an active assigned country, and data access remains
country-scoped. Write actions additionally require country-level write
permission.

### Beneficiary registration and review

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->

```mermaid
flowchart TD
    rUser["Authorized Country User"] -->|"submits record"| rCreate["Create Draft Record"]
    rCreate -->|"transaction"| rAudit["Write Creation Audit Entry"]
    rAudit -->|"record is saved as"| rDraft["Draft"]
    rDraft -->|"submit"| rConfig["Allowed by Country Workflow"]
    rPending["Pending"] -->|"review or reject"| rConfig
    rReview["In Review"] -->|"approve or reject"| rConfig
    rApproved["Approved"] -->|"close"| rConfig
    rRejected["Rejected"] -->|"close"| rConfig
    rConfig -->|"valid target"| rNext["Next Status"]
    rNext -->|"submit"| rPending
    rNext -->|"review"| rReview
    rNext -->|"approve"| rApproved
    rNext -->|"reject"| rRejected
    rNext -->|"close"| rClosed["Closed"]
    rConfig -->|"invalid"| rError["Return Validation Error"]
```

The default state transitions are shown above; a country's workflow
configuration can define the allowed transitions. Each status transition is
validated and recorded with an audit entry in the same transaction. The
diagram summarizes the business lifecycle; an invalid transition is rejected
without changing the record.

## CI/CD pipeline architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->

```mermaid
flowchart TD
    pPullRequest["Pull Request"] -->|"starts"| pQuality["Quality Matrix: Python 3.10 to 3.13"]
    pMain["Push to Main"] -->|"starts"| pQuality
    pTag["Version Tag"] -->|"starts"| pQuality
    pManual["Manual Run"] -->|"starts"| pQuality
    pQuality -->|"Django checks, migration check, pytest"| pTests["Tests and Coverage"]
    pQuality -->|"Python 3.13 only"| pLintAudit["Pylint and pip-audit"]
    pQuality -.->|"optional configured scan"| pSonar["SonarQube Quality Gate"]
    pQuality -->|"pass"| pContainer["Build Container"]
    pQuality -->|"quality passes"| pPublish["Publish Image to GHCR"]
    pMain -->|"publish on main"| pPublish
    pTag -->|"publish on tag"| pPublish
    pContainer -->|"required job passes"| pDeploy["Deploy Django Source to Vercel"]
    pMain -->|"main push only"| pDeploy
    pDeploy -->|"pull production settings"| pMigrate["Run Database Migrations"]
    pMigrate -->|"success"| pBuild["Build Production Artifact"]
    pBuild -->|"deploy prebuilt artifact"| pVercel["Production on Vercel"]
    pVercel -->|"initialize empty database"| pBootstrap["Bootstrap Administrator and Demo Data"]
    pPublish -->|"image tags and provenance"| pRegistry["GitHub Container Registry"]
    pPullRequest -.->|"quality and build only"| pNoPublish["No Publish or Deploy"]
```

Pull requests run the quality matrix and a non-publishing container build.
Pushes to `main` and version tags publish images to GHCR after quality passes.
Only pushes to `main` run the Vercel production deployment; migrations run
before the production artifact is deployed, followed by idempotent deployment
bootstrap. SonarQube runs only when its project key and token are configured.

The workflow definition is [ci-cd.yml](../.github/workflows/ci-cd.yml). A
standalone two-layer architecture diagram is also available in the
[architecture diagram companion](../.github/modernize/assessment/engines/facts/architecture-diagram.md).

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->

```mermaid
erDiagram
  USER ||--o{ COUNTRY_MEMBERSHIP : assigned
  COUNTRY ||--o{ COUNTRY_MEMBERSHIP : includes
  COUNTRY ||--|| COUNTRY_CONFIGURATION : configures
  COUNTRY ||--o{ PROGRAM : offers
  COUNTRY ||--o{ BENEFICIARY_RECORD : owns
  PROGRAM ||--o{ BENEFICIARY_RECORD : categorizes
  USER ||--o{ BENEFICIARY_RECORD : creates
  BENEFICIARY_RECORD ||--o{ AUDIT_LOG : records
  USER ||--o{ AUDIT_LOG : performs
```

## Application boundaries

- `core` contains shared abstract UUID/timestamp and country-scoped model mixins,
  tenant queryset filtering, permissions, pagination, throttling, and API error
  formatting.
- `accounts` owns the custom Django user, role, country membership, and managed
  user service/API.
- `tenancy` owns the country tenant, its JSON configuration/workflow schema, and
  country-specific programs.
- `operations` owns country-scoped beneficiary records, workflow transitions,
  and audit history.
- `dashboard` renders the authenticated HQ overview and country drill-downs.
- `api` composes the versioned API; schema generation is provided by
  drf-spectacular.

## Tenant isolation and aggregation

Each program, beneficiary record, and audit log has a required country foreign
key. Querysets filter through active user-country memberships by default for
non-LEP users; APIs resolve country-scoped resources through those filtered
querysets. LEP administrators have global read access. Writes are checked
separately by role and membership.

HQ and country dashboards aggregate persisted records. Country configuration
stores workflow transitions and extensible settings as JSON. Beneficiary
`custom_data` uses Django `JSONField`, which maps to PostgreSQL `JSONB` and
remains usable with SQLite for local development.
