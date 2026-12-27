# Architecture

## Application shape

Réserve centrale is a server-rendered Django monolith backed by PostgreSQL. JavaScript enhances selected forms, status updates, and navigation; business operations remain validated and committed by the server.

The interface uses Django’s native translation catalogs. English (`en`) is the default, French (`fr`) remains available, and Arabic (`ar`) uses right-to-left document direction and logical CSS properties. The selected language is stored in a same-site language cookie. Stored organisation data, such as item and supplier names, is not translated.

## Modules

- `accounts`: user profiles, sessions, and access checks.
- `catalog`: items, categories, departments, suppliers, photos, and department access rules.
- `inventory`: counts, append-only ledger, and stock balances.
- `requests`: internal requests, reservations, preparation, issues, and corrections.
- `purchasing`: recommendations, recorded purchases, and order remainders.
- `receiving`: arrivals, accepted receipts, isolation, and supplier exceptions.
- `cases`: reports and review cases.
- `core` and `audit`: operation intents, idempotency, versions, policies, auditing, and operations tools.
- `notifications`: in-app inbox, transactional outbox, and transport adapters.
- `reporting`: indicators, histories, and XLSX exports.

## Transactional guarantees

- `0 ≤ R ≤ P` and `D = P − R` for reserved, physical, and available stock.
- Request quantities remain separated into issued, cancelled, and open quantities.
- Supplier-order quantities remain separated into regularly received, cancelled, and expected quantities.
- Confirmed facts and audit events are preserved; corrections link to their originating facts.
- Idempotency, locking, permissions, and transactions remain in the server-side workflow.
- Reading a notification does not resolve its linked case.

## Self-hosted installation

`deploy/` runs one instance on one server. PostgreSQL has no network access and is reached through a Unix socket. The website and the background task use a restricted database role that cannot change the structure or delete history; only the `prepare` and `tools` services use the owner role. Caddy is the only service open to the network. It provides HTTPS and passes each visitor's address to the sign-in limits.

`.github/workflows/image.yml` builds the image of each release for x86 and ARM, installs the application with it, then publishes it. It repeats this every month to include the security fixes of the base image.

## Fictitious data

`seed_demo` is an optional development command. It checks the target database name, local owner role, debug mode, explicit confirmation, and disabled external transports. It refuses non-empty databases and uses the existing business services to create traceable demo operations.

## Instance boundary

Each instance serves one organisation. Cross-organisation tenant isolation is not implemented or validated.
