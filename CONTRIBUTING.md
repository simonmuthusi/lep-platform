# Contributing

## Development setup

Use Python 3.10–3.13, which are the versions exercised by CI. From the
repository root:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py migrate
```

SQLite is the default local database. See the PostgreSQL and deployment
sections in [README.md](README.md) when working with those environments. Keep
credentials and local configuration in ignored `.env` files; never commit
secrets.

## Change workflow

1. Create a focused branch from the current `main`.
2. Keep changes consistent with the existing Django app boundaries and
   country-scoped authorization patterns.
3. Add or update tests for behavior changes. Create and review migrations when
   model fields or relationships change.
4. Update the relevant documentation, including the
   [API reference](docs/API.md) when API behavior changes.
5. Open a pull request with a concise summary, the verification performed, and
   any migration or deployment considerations.

## Run quality checks

Run these checks from the repository root before opening a pull request:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest
python -m pylint accounts api core dashboard operations tenancy ve_platform manage.py
```

Pytest enforces the repository's 70% coverage threshold. CI also runs the
checks across Python 3.10–3.13, audits dependencies, and builds the container.
When changing dependencies, run `pip-audit` as well:

```bash
python -m pip install pip-audit
python -m pip_audit -r requirements.txt
```