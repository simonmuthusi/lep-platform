# Changelog

Notable changes to this project are recorded here. Entries are grouped by
release; unreleased changes appear first.

## [Unreleased]

### Added

- Interactive `manage.py createuser` prompts for profile details, role, and
  active country assignments when applicable.
- `manage.py createsuperuser` prompts for first and last name; superusers are
  assigned the `LEP_ADMIN` role.
- Country dashboard record pagination, with 10 records per page.
- README links to the API, architecture, and technical decision documents.

### Changed

- Development uses Django's built-in static-files storage; production continues
  to use WhiteNoise's compressed manifest storage.
