# MicroCommerce

MicroCommerce is a local-first multi-vendor e-commerce marketplace monorepo. It contains fifteen FastAPI-oriented backend services, an API gateway, a customer React app, an administrator/seller React app, shared contracts, local scripts and tests for the main customer checkout journey.

The first version is intentionally local and does not include Docker, Kubernetes, cloud infrastructure or CI/CD. Service boundaries, ports, environment variables and event contracts are structured so those additions can be introduced later without changing the application shape.

## Repository Structure

```text
docs/
frontend/
  customer-app/
  admin-seller-app/
gateway/
services/
shared/
  contracts/
  python/
scripts/
tests/
```

## Architecture Overview

- REST APIs are exposed by each service and by the gateway.
- Responses use `{ success, data, meta, correlation_id }` for success and `{ success, error, correlation_id }` for errors.
- JWT-style bearer tokens carry user ID and role claims.
- Business events use a shared envelope and are captured through an idempotent event bus abstraction.
- Checkout uses reserve, pay, confirm/release and notify steps with compensating actions instead of a distributed transaction.
- Local persistence is in-memory for immediate startup; `.env.example` files document PostgreSQL, Redis and RabbitMQ settings for service adapters.

## Port Allocation

| Component | Port |
| --- | --- |
| Gateway | 8000 |
| Auth Service | 8001 |
| User Service | 8002 |
| Product Service | 8003 |
| Category Service | 8004 |
| Inventory Service | 8005 |
| Search Service | 8006 |
| Cart Service | 8007 |
| Order Service | 8008 |
| Payment Service | 8009 |
| Shipping Service | 8010 |
| Review Service | 8011 |
| Recommendation Service | 8012 |
| Notification Service | 8013 |
| Seller Service | 8014 |
| Analytics Service | 8015 |
| Customer Frontend | 3000 |
| Admin/Seller Frontend | 3001 |

## Local Credentials

Seed data creates:

- Administrator: `admin@example.test` / `admin123`
- Customers: `alex@example.test`, `blair@example.test`, `casey@example.test` / `customer123`
- Sellers: `seller1@example.test`, `seller2@example.test`, `seller3@example.test` / `seller123`

## Run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements/backend.txt
scripts/start_all.sh
```

Start only the gateway:

```bash
PYTHONPATH=shared/python uvicorn gateway.app.main:app --reload --port 8000
```

Seed data preview:

```bash
PYTHONPATH=shared/python python scripts/seed_data.py
```

Run tests:

```bash
PYTHONPATH=shared/python python -m unittest discover tests
```

## Implementation Phases

| Phase | Status | Scope |
| --- | --- | --- |
| 1 | Complete | Architecture, repository structure, shared conventions and local documentation. |
| 2 | Complete | Auth, user, seller and category behavior. |
| 3 | Complete | Product, inventory and search behavior. |
| 4 | Complete | Cart, order and payment behavior. |
| 5 | Complete | Shipping, notification and review behavior. |
| 6 | Complete | Recommendation and analytics behavior. |
| 7 | Complete | Gateway and frontend applications. |
| 8 | Complete | Seed data, integration tests, end-to-end tests and final docs. |

See `docs/architecture.md`, `docs/api-flows.md`, `docs/database-design.md`, `docs/event-catalogue.md` and `docs/local-development.md` for details.
