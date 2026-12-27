# Changelog

## Unreleased

### Changed

- The demo ends its start messages with its address and its accounts, and the passwords are shorter.

## v0.4.1 — 2026-12-27 (experimental)

First version with the ready-made image. Excel exports and the last messages now follow the chosen language.

### Fixed

- The ready-made image announced with v0.4.0 was not published: the last step of its publication failed. The installation of v0.4.0 builds the application on the server instead.
- Excel exports ignored the chosen language: titles, column names and statuses stayed in French, and other labels in English. They now follow the language of the person who exports.
- The last texts that stayed in French in the English and Arabic interfaces.
- The history of an item shows its status in the language of the reader.
- An installation starts without two harmless errors in its logs.

### Changed

- The management commands print their messages in English.

### Upgrading from v0.4.0

- There is no database migration. Follow [Update](docs/SELF_HOSTING.md#update).

The [limitations](docs/LIMITATIONS.md) still apply.

## v0.4.0 — 2026-12-27 (experimental)

Install the application without building it.

### Added

- Ready-made Docker image for x86 and ARM servers, `ghcr.io/ilias972/reserve-centrale`. GitHub builds it from the code of each release, tries an installation with it, then publishes it. It is rebuilt every month with the security fixes of its base image.
- A CI check that installs the application on ARM, as well as on x86.

### Changed

- The installation in `deploy/` downloads this image instead of building it on the server. Building it there is still possible: see [Use your own build](docs/SELF_HOSTING.md#use-your-own-build).

### Upgrading from v0.3.0

- There is no database migration. Follow [Update](docs/SELF_HOSTING.md#update), then delete the old image with `docker image rm reserve-centrale`.

About ten rarer messages still appear in French. The [limitations](docs/LIMITATIONS.md) still apply.

## v0.3.0 — 2026-12-27 (experimental)

Install the application for real, on your own server.

### Added

- Self-hosted installation in `deploy/`: Docker Compose with automatic HTTPS, data that stays, and a restricted database account for the website. See [Install it on your own server](docs/SELF_HOSTING.md).
- `backup.sh` and `restore.sh` for that installation. A restore checks the backup first and keeps the previous database.
- Demo in the browser: a button in the README opens it in GitHub Codespaces.
- `TIME_ZONE` setting. Dates, reports and exports were always in Paris time; that remains the default.
- A CI check that installs the application with the official images, backs it up and restores it.

### Changed

- `bootstrap_admin` accepts `--confirm`, prints its messages in English, and `--replace` takes the username of the old manager account instead of its identifier.

### Upgrading from v0.2.0

- There is one database migration and one new dependency, Gunicorn.

About ten rarer messages still appear in French. The [limitations](docs/LIMITATIONS.md) still apply.

## v0.2.0 — 2026-12-26 (experimental)

Try the application on your own computer with one command.

### Added

- Docker demo: `docker compose up` starts the application with an in-memory PostgreSQL database and four demo accounts.
- Larger fictitious data set: eight illustrated items, a partly received supplier order and three requests at different stages.
- Demo data in English, French or Arabic, with `DEMO_LANGUAGE` for Docker and `--language` for `seed_demo`. English is the default.
- Animated walkthrough and new screenshots in the README.
- Quality checks, the full test suite and a start of the Docker demo on every pull request, and templates for issues and pull requests.

### Fixed

- Texts that stayed in French in the English and Arabic interfaces.
- An early click on "Cancel my request" that could be lost.
- Small layout problems on phones, on the sign-in page, search forms and wide tables.

### Upgrading from v0.1.0

- There is no database migration and no dependency change.
- A backup made with `local_recovery` can only be restored by the version that created it. Make a new backup after upgrading, and keep the v0.1.0 code as long as you may need an older one.
- A demo database created with v0.1.0 is now reported as partial. Nothing is deleted; create a new demo database.

About ten rarer messages still appear in French. The [limitations](docs/LIMITATIONS.md) of v0.1.0 still apply.

## v0.1.0 — 2026-11-14 (experimental)

First public experimental release.

### Available

- Item catalogue, stock balances, reservations and movement history.
- Internal requests, preparation, partial distributions and traceable corrections.
- Manually recorded supplier orders, partial receipts and exception follow-up.
- User roles, department access, dashboards, reporting and XLSX exports.
- English, French and Modern Standard Arabic interface with RTL layout.
- Local fictitious demo-data generator, consistency checks, and backup and restore tools.

This release is not a production-readiness or regulatory-compliance claim. See [Limitations](docs/LIMITATIONS.md).
