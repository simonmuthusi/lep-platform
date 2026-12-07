# Architecture Diagram

This companion presents the application's technology boundaries and the
relationships between its main Django components.

## Application Architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart TD
    subgraph fClient["Client Layer"]
        fBrowser["Browser"]
        fApiClient["API Client"]
    end
    subgraph fApplication["Application Layer"]
        fDjango["Django 5.2"]
        fUi["Templates and Dashboard"]
        fRest["Django REST Framework"]
        fDomain["Accounts, Tenancy, Operations"]
        fShared["Core Permissions and Tenant Querysets"]
        fStatic["WhiteNoise Static Files"]
    end
    subgraph fData["Data Layer"]
        fPostgres[("PostgreSQL Production")]
        fSqlite[("SQLite Local Development")]
    end

    fBrowser -->|"HTML requests"| fDjango
    fDjango -->|"routes pages"| fUi
    fApiClient -->|"REST requests"| fRest
    fRest -->|"delegates"| fDomain
    fUi -->|"uses"| fDomain
    fShared -.->|"scopes access"| fRest
    fShared -.->|"scopes access"| fUi
    fDomain -->|"production data"| fPostgres
    fDomain -.->|"local data"| fSqlite
    fDjango -->|"serves production assets"| fStatic
    fStatic -->|"static files"| fBrowser
```

### Technology Stack Summary

| Layer | Technology | Version | Purpose |
| --- | --- | --- | --- |
| Runtime | Python | 3.10-3.13 in CI | Django application runtime |
| Web application | Django | 5.2 | Authentication, server-rendered pages, admin |
| API | Django REST Framework | 3.x | Token/session-authenticated REST endpoints |
| API schema | drf-spectacular | 0.28+ | OpenAPI schema and Swagger UI |
| Persistence | PostgreSQL | 17 in Compose | Persistent production-style relational data |
| Local persistence | SQLite | Django default | Lightweight local development and tests |
| Production serving | Gunicorn and WhiteNoise | 23.x and 6.9+ | WSGI serving and static asset delivery |
| CI/CD | GitHub Actions | Workflow-defined | Quality checks, container publishing, Vercel deploy |

### Data Storage & External Services

The application uses PostgreSQL for persistent deployments and defaults to
SQLite for local development. Country configuration and beneficiary custom
fields use JSON fields; PostgreSQL stores these as JSONB. The runtime has no
external business API or message broker integration. GitHub Actions publishes
container images to GHCR and deploys the Django source to Vercel; production
Vercel settings connect to an external PostgreSQL service.

### Key Architectural Decisions

- Django apps separate accounts, country tenancy, operations, dashboards, and
  shared authorization/queryset behavior.
- Country-scoped querysets and explicit role/membership checks enforce tenant
  access; LEP administrators can view cross-country summaries.
- Record creation, updates, state transitions, and their audit entries use
  database transactions in the operations service layer.

## Component Relationships

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart LR
    subgraph fPresentation["Presentation"]
        fDashboard["Dashboard Views"]
        fApi["Versioned API Views"]
        fAdmin["Django Admin"]
    end
    subgraph fBusiness["Business Logic"]
        fAccounts["Account Services"]
        fOperations["Operations Services"]
        fTenancy["Tenancy Views and Models"]
    end
    subgraph fDataLayer["Data Access"]
        fTenantQuery["Tenant Querysets"]
        fModels["Django Models"]
        fDatabase[("PostgreSQL or SQLite")]
    end
    subgraph fCrosscutting["Cross-Cutting"]
        fPermissions["Role and Country Permissions"]
        fAuth["Django and API Authentication"]
    end

    fDashboard -->|"aggregates and lists"| fOperations
    fDashboard -->|"reads country data"| fTenancy
    fApi -->|"manages users"| fAccounts
    fApi -->|"reads country data"| fTenancy
    fApi -->|"manages records"| fOperations
    fAccounts -->|"persists users and memberships"| fModels
    fOperations -->|"persists records and audit logs"| fModels
    fTenancy -->|"persists countries and programs"| fModels
    fTenantQuery -->|"filters by membership"| fModels
    fModels -->|"ORM queries"| fDatabase
    fPermissions -.->|"authorizes"| fDashboard
    fPermissions -.->|"authorizes"| fApi
    fAuth -.->|"protects"| fDashboard
    fAuth -.->|"protects"| fApi
    fAdmin -->|"manages records"| fModels
```

### Component Inventory

| Component | Layer | Type | Responsibility |
| --- | --- | --- | --- |
| Dashboard views | Presentation | Django views | Render central and country dashboards |
| Versioned API views | Presentation | DRF views/viewsets | Expose account, country, dashboard, and record endpoints |
| Django admin | Presentation | Admin site | Administrative access to registered application models |
| Account services | Business logic | Service functions | Create users and country memberships atomically |
| Operations services | Business logic | Service functions | Register, update, transition, and aggregate records |
| Tenancy | Business logic | Models and API views | Manage countries, programs, and country configuration |
| Tenant querysets | Data access | Queryset helpers | Restrict country-scoped records to user memberships |
| Django models | Data access | ORM models | Persist users, memberships, countries, programs, records, and audit logs |
| Core permissions and auth | Cross-cutting | Permissions and middleware | Authenticate requests and enforce role/country access |
