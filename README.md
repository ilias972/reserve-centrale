# Réserve centrale

[![CI](https://github.com/ilias972/reserve-centrale/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ilias972/reserve-centrale/actions/workflows/ci.yml)

**Internal supply requests and stock control for organisations. Staff ask, the stockroom delivers, every movement is recorded.**

Réserve centrale is an open-source, self-hosted application for teams that share a stockroom and still track it in a spreadsheet or on paper slips. Each department sees only the items it may request, up to a set limit. Quantities are reserved as soon as a request is sent, then handed out in full or in part. Managers follow stock, supplier orders and history in one place.

The interface is available in English, French and Arabic, with a right-to-left layout for Arabic. The current version, [v0.4.1](https://github.com/ilias972/reserve-centrale/releases/tag/v0.4.1), is an experimental release.

![Animated walkthrough: a requester sends a request, the stockroom hands out part of it, the movement appears in the history, and the dashboard switches from English to French and Arabic.](docs/screenshots/demo.gif)

## Try it

### In your browser

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/ilias972/reserve-centrale?quickstart=1)

GitHub runs the demo on a machine reserved for you, so there is nothing to install. A code editor opens in your browser and the demo starts in its terminal, at the bottom. You need a GitHub account; the demo uses its [free monthly allowance](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces).

### On your computer

You need Git and [Docker](https://docs.docker.com/get-started/get-docker/).

```sh
git clone https://github.com/ilias972/reserve-centrale.git
cd reserve-centrale
docker compose up
```

### Follow one request

The first start takes a few minutes. When the terminal shows `Demo ready`, open the address on that line and sign in with one of the accounts listed below it. Passwords are random and change at every start.

Then follow a request from start to finish, signing out between accounts:

1. As `demo_requester_a`, choose **Make a request**, add a few units and send it. The quantity is reserved at once.
2. As `demo_preparer`, open **Requests** and take responsibility for it. Lower the quantity, choose **The remainder will be delivered later** and confirm. The rest stays reserved.
3. As `demo_manager`, open **Movements** to see what left the stockroom, then **Dashboard**.
4. Switch to French or Arabic with the language selector. To get the demo data in that language too, set the `DEMO_LANGUAGE` environment variable to `fr` or `ar` before starting.

The data is fictitious and kept in memory: it is gone when the demo stops. To stop it, press Ctrl+C on your computer, or [delete the codespace](https://github.com/codespaces). If port 8000 is already in use on your computer, set the `DEMO_PORT` environment variable to another port.

This demo runs a development server for you alone. Do not expose it to a network, and keep the port of a codespace private.

## Install it on your server

For real use, `deploy/` contains a separate Docker installation: a ready-made image, HTTPS, data that stays, a restricted database account, backup and restore. You need a Linux server with Docker, on a 64-bit x86 or ARM processor. Follow [Install it on your own server](docs/SELF_HOSTING.md).

## Screenshots

### Dashboard — English

![English dashboard showing two items to order, one item out of stock, purchase recommendations and one expected supplier order.](docs/screenshots/dashboard-en.png)

### Inventory — English

![English stock page showing search, filters, and the on-hand, reserved and available quantities of illustrated fictional items.](docs/screenshots/inventory-en.png)

### Internal requests — French

![French request list with three fictional requests: partially delivered, new and delivered.](docs/screenshots/requests-fr.png)

### Make a request — Arabic, right to left

![Arabic request page rendered right to left, with illustrated fictional items and an empty selection.](docs/screenshots/arabic-rtl.png)

All screenshots were captured from the application using its optional fictitious demo data. They contain no organisation data.

## Key features

- Inventory tracking and stock movement history.
- Reservations and available-stock calculations.
- Internal supply requests, preparation and full or partial distribution.
- Supplier orders entered by a manager and receipt tracking.
- User roles, department access and quantity limits.
- Audit history, operational dashboards, statistics and XLSX exports.
- English, French and Modern Standard Arabic interface, including RTL layout.

## How it works

1. A manager configures items, departments and access limits.
2. A requester submits an internal request.
3. The application reserves available quantities as part of the request transaction.
4. An operator prepares the request and records the quantities distributed.
5. Stock balances and the related history reflect the confirmed operation.

This is an overview of the common path; the application also supports partial issues, corrections, receipts and exception handling. A distribution to a department is not a measurement of what that department consumed.

## Is it right for you?

Réserve centrale fits teams whose staff ask for everyday supplies and whose stockroom hands them out: a school, an association, an office, a workshop. Another open-source tool may suit you better:

- [InvenTree](https://inventree.org) for parts, bills of materials and production.
- [Snipe-IT](https://snipeitapp.com) for equipment and licences assigned to people. It also handles requests for consumables.
- [Grocy](https://grocy.info) for a household.

## Development setup

To work on the code without Docker, you need **Python 3.13**, **PostgreSQL**, **GNU gettext** and separate PostgreSQL owner, runtime and test roles. Follow the verified steps in [Local installation](docs/INSTALLATION.md), then optionally create fictitious data with [Fictitious demo](docs/DEMO.md).

The demo generator prints random passwords once for its fictional accounts. There are no shared or preconfigured demo passwords.

## Supported languages

- English (default for a new installation)
- Français
- العربية — Modern Standard Arabic with right-to-left layout

Users can choose their interface language. Names entered by an organisation, such as item and supplier names, remain as stored. See the [translation workflow](docs/TRANSLATIONS.md).

## Tests and quality checks

Tests require a local PostgreSQL instance and a dedicated test role that can create temporary `test_stock_app_*` databases. They never use the demo or a production database. See [Local installation](docs/INSTALLATION.md) for the role setup.

```sh
DATABASE_NAME=postgres TEST_DATABASE_NAME=test_stock_app_local \
  .venv/bin/python manage.py test tests --settings=config.settings.test --noinput --verbosity=2
make quality
```

Tests keep email local and simulate push delivery; external email and Web Push transports are disabled.

## Architecture

Réserve centrale is a server-rendered Django monolith backed by PostgreSQL. JavaScript enhances selected forms and navigation. PostgreSQL transactions protect stock-changing workflows; the database remains the source of truth. See [Architecture](docs/ARCHITECTURE.md) for the module boundaries and invariants.

## Contributing

Bug reports, documentation improvements, focused fixes and translation contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request. Please use only fictitious data in reports and screenshots.

## Limitations

- One organisation per installation; this is not a multi-tenant SaaS.
- The application has not been validated for every organisation or regulated workflow and does not claim medical-regulatory certification.
- Whoever runs a real installation remains responsible for the server's security, monitoring, updates and copies of the backups.
- Email and Web Push transports are disabled by default. Physical iPhone Web Push delivery has not been generally validated.
- Human review of the Arabic terminology is recommended.
- No production availability or support guarantee is provided.

See [Limitations](docs/LIMITATIONS.md) before evaluating the software for operational use.

## About this project

Réserve centrale is made by one person, Ilias El Baghdadi, with the help of AI. The code is public, and every change must pass the automated tests before it reaches the main branch. If something looks wrong, please [open an issue](https://github.com/ilias972/reserve-centrale/issues/new/choose).

## License, third-party notices and security

The project code identified in [`LICENSE`](LICENSE) is offered under the MIT License. Third-party components retain their own licences and required notices; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). The project licence does not replace third-party terms.

For sensitive vulnerability reports, use the repository's [private vulnerability reporting](https://github.com/ilias972/reserve-centrale/security/advisories/new). See [`SECURITY.md`](SECURITY.md).
