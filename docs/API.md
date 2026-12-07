# LEP Multi-Country Platform API

## Live API tools

- [Download the OpenAPI YAML schema](/api/schema/?format=yaml) or on ```bash [Application URL]/api/schema?format=yaml/ ```
- [View the API documentation](/api/docs/) or on ```bash [Application URL]/api/docs/ ```
- [Explore the interactive Django REST framework API](/api/v1/) or on ```bash [Application URL]/api/v1/ ```

The links above are relative to the deployed application host. For local development, use `http://127.0.0.1:8000` as the host.

## Overview
1. Version API is hosted at `/api/v1/` with exception for authentication toek and endpoints requiring aunthticated user. 
2. Token authentication is supported for API clients; session authentication is available when using the browsable API in a browser.
3. The API root (`GET /api/v1/`) lists the endpoint URLs. Collection endpoints return paginated results with a default page size of 50. Use `page` to select another page and `page_size` to request a different size (maximum 200).
4. Security note: credentials used in the documentation are illustrative only

## Authentication

Exchange a username and password for a token:

```http
POST /api/v1/auth/token/
Content-Type: application/json
```

```json
{
  "username": "api-user",
  "password": "replace-with-your-password"
}
```

Successful response (`200 OK`):

```json
{
  "token": "0123456789abcdef0123456789abcdef01234567"
}
```

Send the returned token on subsequent requests:

```http
Authorization: Token 0123456789abcdef0123456789abcdef01234567
```

For example:

```bash
curl -H "Authorization: Token $TOKEN" \
  "$API_HOST/api/v1/countries/"
```

The token endpoint does not require an existing token. 


## Endpoints
Country lists, programs, dashboards, and records are scoped to the caller's active country memberships unless the caller is an LEP administrator.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/` | List versioned API endpoint links |
| POST | `/api/v1/auth/token/` | Exchange username/password for an API token |
| GET, POST | `/api/v1/users/` | List users in scope; create a managed user |
| GET | `/api/v1/countries/` | List visible active countries |
| GET | `/api/v1/countries/{code}/` | Read a visible country and its configuration |
| GET | `/api/v1/countries/{code}/dashboard/` | Read one country's record statistics |
| GET | `/api/v1/dashboard/` | Read cross-country statistics (LEP administrators only) |
| GET | `/api/v1/programs/` | List visible active programs |
| GET, POST | `/api/v1/records/` | List or create beneficiary records |
| GET, PATCH | `/api/v1/records/{uuid}/` | Read or partially update a visible record |
| POST | `/api/v1/records/{uuid}/transition/` | Apply an allowed workflow status transition |

`{code}` is the country slug (for example, `westeros`); `{uuid}` is a record UUID. The API root provides concrete URLs and route templates.

### List and filter records

`GET /api/v1/records/` accepts these optional query parameters:

| Parameter | Meaning |
|---|---|
| `country` | Filter by country code |
| `status` | Filter by record status |
| `program` | Filter by program ID |
| `page` | Page number |
| `page_size` | Results per page, up to 200 |

Example:

```http
GET /api/v1/records/?country=westeros&status=PENDING&page=1&page_size=25
Authorization: Token <token>
```

Paginated response (`200 OK`):

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "41ac1a1e-4ac8-42bd-a79a-979d989d22ab",
      "country": "westeros",
      "reference": "WES-001",
      "beneficiary_name": "Example beneficiary",
      "district": "North District",
      "program": 1,
      "status": "PENDING",
      "custom_data": {
        "household_size": 4,
        "assistance_type": "food"
      },
      "registered_at": "2026-12-06",
      "created_by": "api-user",
      "created_at": "2026-12-06T10:30:00Z",
      "updated_at": "2026-12-06T10:30:00Z"
    }
  ]
}
```

### Create a record

`POST /api/v1/records/` requires write access to the selected country. `country`,
`reference`, and `beneficiary_name` are required. `district`, `program`,
`custom_data`, and `registered_at` are optional; `program` may be `null`.
`status` is assigned as `DRAFT` on creation and cannot be set directly.
References must be unique within a country, and a selected program must belong
to that country. `custom_data` must be a JSON object.

```http
POST /api/v1/records/
Authorization: Token <token>
Content-Type: application/json
```

```json
{
  "country": "westeros",
  "reference": "WES-001",
  "beneficiary_name": "Example beneficiary",
  "district": "North District",
  "program": 1,
  "custom_data": {
    "household_size": 4,
    "assistance_type": "food"
  },
  "registered_at": "2026-12-06"
}
```

Successful response (`201 Created`) returns the created record, including its
UUID, `DRAFT` status, creator, and timestamps:

```json
{
  "id": "41ac1a1e-4ac8-42bd-a79a-979d989d22ab",
  "country": "westeros",
  "reference": "WES-001",
  "beneficiary_name": "Example beneficiary",
  "district": "North District",
  "program": 1,
  "status": "DRAFT",
  "custom_data": {
    "household_size": 4,
    "assistance_type": "food"
  },
  "registered_at": "2026-12-06",
  "created_by": "api-user",
  "created_at": "2026-12-06T10:30:00Z",
  "updated_at": "2026-12-06T10:30:00Z"
}
```

### Transition a record

`POST /api/v1/records/{uuid}/transition/` accepts a target status in the request body. A country administrator, country officer, or LEP administrator with access to the country may request a transition. The application's
country-specific workflow configuration controls which transitions are valid; the default workflow is:

```text
DRAFT -> PENDING
PENDING -> IN_REVIEW or REJECTED
IN_REVIEW -> APPROVED or REJECTED
APPROVED -> CLOSED
REJECTED -> CLOSED
CLOSED -> (no transitions)
```

Example request and response:

```http
POST /api/v1/records/41ac1a1e-4ac8-42bd-a79a-979d989d22ab/transition/
Authorization: Token <token>
Content-Type: application/json
```

```json
{"status": "PENDING"}
```

On success (`200 OK`), the response is the updated record with `"status":
"PENDING"`.

## Authorization

Roles are `LEP_ADMIN`, `COUNTRY_ADMIN`, and `COUNTRY_OFFICER`.

| Operation | LEP administrator | Country administrator | Country officer |
|---|---|---|---|
| Read country data, programs, records, and country dashboards | All active countries | Assigned active countries | Assigned active countries |
| Read central dashboard | Yes | No | No |
| List users | All users | Users in assigned countries | No |
| Create users | Yes | Assigned countries only | No |
| Create or update records | All active countries | Assigned active countries | Create only |
| Transition record status | Accessible countries | Assigned active countries | Assigned active countries |

1. User creation must assign country users to at least one active country. 
2. Country administrators can assign users only to countries they manage and cannot create an LEP administrator. 
3. Only an LEP administrator can create another LEP administrator. 
4. Records outside a user's memberships are not disclosed; a request for such a record returns `404 Not Found`.

## Errors

API errors use an `error` envelope. For example, a permission failure may
return `403 Forbidden`:

```json
{
  "error": {
    "code": "permission_denied",
    "message": "You do not have write access to this country.",
    "details": {
      "detail": "You do not have write access to this country."
    }
  }
}
```

Validation errors return field-specific information in `error.details`, for
example:

```json
{
  "error": {
    "code": "invalid",
    "message": "Request could not be completed.",
    "details": {
      "reference": ["This reference already exists in the selected country."]
    }
  }
}
```

Common status codes
1. `400 Bad Request` for invalid input (including invalid credentials sent to the token endpoint)
2. `401 Unauthorized` for missing or invalid authentication on protected endpoints
3. `403 Forbidden` for an operation the authenticated user cannot perform 
4. `404 Not Found` for an unknown or out-of-scope resource.

## Rate limiting

The API applies shared default request throttles:

- Anonymous clients: 30 requests per minute.
- Authenticated users: 120 requests per minute.

When a client exceeds its applicable limit, the API responds with `429 Too Many Requests`. Reduce request frequency and retry after the throttle window. These are application defaults and may be adjusted in deployment configuration. To observe throttling in a test environment, make more than 120 authenticated requests within one minute; requests after the limit is reached receive `429`:

```bash
for n in $(seq 1 121); do
  curl -s -o /dev/null -w '%{http_code}\n' \
    -H "Authorization: Token $TOKEN" "$API_HOST/api/v1/countries/"
done
```
