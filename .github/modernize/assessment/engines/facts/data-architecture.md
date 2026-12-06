# Data Architecture & Persistence Layer

The application persists its country, account, and operational data through the Django ORM in a relational database. It supports SQLite for local development and PostgreSQL as an alternative database backend.

## Database Configuration

| Service/Module | DB Type | Profile | Driver | Connection | Migration Tool |
|---|---|---|---|---|---|
| Django application | SQLite | Default/local | Django SQLite backend | Local `db.sqlite3` file by default; the file path can be overridden | Django migrations |
| Django application | PostgreSQL | Optional, selected by environment | Django PostgreSQL backend with psycopg 3 | Database name, user, password, host, and port come from environment configuration; no explicit connection pool is configured | Django migrations |

Schema history is maintained in app migration modules, including `accounts/migrations/`, `tenancy/migrations/`, and `operations/migrations/`. The `seed_data` management command creates fictional country, program, configuration, and record data; it is separate from schema migrations.

## Data Ownership per Service

| Service/Module | Tables/Entities Owned | ORM Framework | Caching | Notes |
|---|---|---|---|---|
| `accounts` | `User`, `CountryMembership` | Django ORM | No application cache configured | Owns account role and country membership data |
| `tenancy` | `Country`, `CountryConfiguration`, `Program` | Django ORM | No application cache configured | Owns country identity, configuration, and programs |
| `operations` | `BeneficiaryRecord`, `AuditLog` | Django ORM | No application cache configured | Owns operational records and their audit entries |
| `core` | No concrete data tables; shared model mixins and `TenantQuerySet` | Django ORM | No application cache configured | Provides UUID/timestamp and country-scoping behavior |
| `dashboard` | No owned tables | Django ORM | No application cache configured | Reads and aggregates country and operations data |
| `api` | No owned tables | Django REST framework and Django ORM | No application cache configured | Exposes the domain data owned by other apps |

## Entity Model

The primary entity definitions and constraints are:

| Entity | Important fields and constraints | Source |
|---|---|---|
| `User` | Integer primary key; Django `AbstractUser` account fields; unique username; role; many-to-many country relation through `CountryMembership` | `accounts/models.py` |
| `CountryMembership` | UUID primary key; user and country foreign keys; active flag; unique user-country pair; created and updated timestamps | `accounts/models.py` |
| `Country` | UUID primary key; unique code; name and active flag; created and updated timestamps | `tenancy/models.py` |
| `CountryConfiguration` | UUID primary key; one-to-one country relation; JSON workflow schema and settings; created and updated timestamps | `tenancy/models.py` |
| `Program` | UUID primary key; country foreign key; name, code, description, active flag; code unique within a country; created and updated timestamps | `tenancy/models.py` |
| `BeneficiaryRecord` | UUID primary key; country foreign key; optional program and creator foreign keys; reference unique within a country; beneficiary details, status, JSON custom data, registration date, and timestamps | `operations/models.py` |
| `AuditLog` | UUID primary key; country foreign key; optional record and actor foreign keys; action, JSON changes, and timestamps | `operations/models.py` |

The `UUIDTimeStampedModel` and `CountryScopedModel` abstract classes in `core/models.py` supply UUID identifiers and timestamps; country-scoped subclasses also receive a required country foreign key.

<!-- mermaid-checked: every attribute is `<type> <name> [<key>] ["<description>"]` with at most one of PK/FK/UK, no \n in descriptions, no {} in descriptions, every relationship label is double-quoted -->
```mermaid
erDiagram
    User ||--o{ CountryMembership : "has membership"
    Country ||--o{ CountryMembership : "includes member"
    Country ||--o| CountryConfiguration : "has configuration"
    Country ||--o{ Program : "offers"
    Country ||--o{ BeneficiaryRecord : "owns"
    Program o|--o{ BeneficiaryRecord : "categorizes"
    User o|--o{ BeneficiaryRecord : "created by"
    Country ||--o{ AuditLog : "scopes"
    BeneficiaryRecord o|--o{ AuditLog : "has audit entries"
    User o|--o{ AuditLog : "performs"

    User {
        int id PK
        string username UK
        string email
        string first_name
        string last_name
        string password
        string role
        bool is_active
        bool is_staff
        bool is_superuser
    }
    CountryMembership {
        uuid id PK
        int user_id FK
        uuid country_id FK
        bool is_active
        datetime created_at
        datetime updated_at
    }
    Country {
        uuid id PK
        string name
        string code UK
        bool is_active
        datetime created_at
        datetime updated_at
    }
    CountryConfiguration {
        uuid id PK
        uuid country_id UK "also FK to Country"
        json workflow_schema
        json settings
        datetime created_at
        datetime updated_at
    }
    Program {
        uuid id PK
        uuid country_id FK
        string name
        string code
        string description
        bool is_active
        datetime created_at
        datetime updated_at
    }
    BeneficiaryRecord {
        uuid id PK
        uuid country_id FK
        uuid program_id FK
        int created_by_id FK
        string reference
        string beneficiary_name
        string district
        string status
        json custom_data
        date registered_at
        datetime created_at
        datetime updated_at
    }
    AuditLog {
        uuid id PK
        uuid country_id FK
        uuid record_id FK
        int actor_id FK
        string action
        json changes
        datetime created_at
        datetime updated_at
    }
```

In the diagram, `Program.code` is unique together with its country, and `BeneficiaryRecord.reference` is unique together with its country. Optional database relationships include a record's program and creator, and an audit entry's record and actor.

## Key Repository Methods

There are no explicit repository classes; application code uses Django model managers/querysets and service functions. The following are the principal custom data-access and aggregation operations:

| Service/Module | Repository/Query API | Notable Methods | Purpose |
|---|---|---|---|
| `core` | `TenantQuerySet` in `core/querysets.py` | `for_user(user, country_lookup="country")` | Filters a country or country-scoped queryset to active countries and memberships, or to all active countries for LEP administrators |
| `operations` | Service functions in `operations/services.py` | `country_dashboard_data(country)`, `central_dashboard_data()` | Aggregate persisted records by status and country for dashboard responses |
| `operations` | Service functions in `operations/services.py` | `register_record(...)`, `update_record(...)`, `transition_record(...)` | Persist record changes and related audit entries using Django ORM transactions where required |
| `accounts`, `tenancy`, `operations` | Django model managers and related querysets | Standard Django ORM filtering, related-object loading, and aggregation | CRUD and application-specific queries; no separate repository abstraction is implemented |

## Caching Strategy

No application-level cache provider, cache regions, TTL policy, or cache-aside/read-through pattern is configured. Django REST framework throttling uses Django's cache interface; because the project does not define a `CACHES` setting, Django's default local-memory cache is used. This is suitable for local development but does not coordinate throttle state between separate processes or hosts. A shared cache would be needed if distributed throttling is required in a multi-instance deployment.

## Data Ownership Boundaries

All domain entities reside in one relational database. Django apps provide code ownership boundaries, not independent databases or network services. `accounts` owns users and memberships, `tenancy` owns countries and programs, and `operations` owns beneficiary records and audit logs. The dashboard and API access these models through the same Django ORM; there is no cross-service HTTP data access, CQRS split, or separate read store. Dashboard totals are calculated from persisted operational records.

Country isolation is logical within the shared schema. Foreign keys identify each entity's country, and the common queryset and permission patterns restrict access based on active memberships. LEP administrators have broader access to active countries. Django transactions keep related record and audit writes consistent where the service layer uses atomic operations.

### Data Classification & Sensitivity

| Entity | Sensitive Fields | Classification | Controls in Place |
|---|---|---|---|
| `User` | `username`, `email`, `first_name`, `last_name` | PII | Authentication and role/country authorization are implemented. Django stores passwords using its password-hashing framework; no field-level masking or application-configured encryption at rest is present. |
| `BeneficiaryRecord` | `beneficiary_name`; `custom_data` may contain additional deployment-specific personal information | PII | Country-level access checks apply to records. No field-level masking or application-configured encryption at rest is present. |
| `CountryMembership` | Relationship between a user and country | PII-linked access data | Access is constrained through active memberships; no separate field-level masking or application-configured encryption at rest is present. |
| Other modeled entities | No additional PII, PHI, or PCI fields identified from the model definitions | None identified | No entity-specific data masking or application-configured encryption at rest is present. |

The model definitions do not identify health records or payment-card fields. Since `custom_data` is flexible JSON, deployments should define and enforce what sensitive data it may contain and configure database/storage protections appropriate to that classification.
