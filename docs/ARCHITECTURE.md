# Architecture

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
