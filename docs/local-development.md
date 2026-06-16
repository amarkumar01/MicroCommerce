# Local Development

## Prerequisites

- Python 3.12
- Node.js 20 or newer and npm
- PostgreSQL 16 for persistent adapters
- Redis 7 for carts and rate-limit state
- RabbitMQ 3.13 for asynchronous event delivery

The default app runs with in-memory state so the gateway and services can be explored before PostgreSQL, Redis and RabbitMQ adapters are added.

## Install

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements/backend.txt
```

Frontend dependencies:

```bash
cd frontend/customer-app && npm install
cd ../admin-seller-app && npm install
```

## Start Backends

```bash
scripts/start_all.sh
```

Start only the gateway:

```bash
PYTHONPATH=shared/python uvicorn gateway.app.main:app --reload --port 8000
```

## Start Frontends

```bash
cd frontend/customer-app && npm run dev -- --port 3000
cd frontend/admin-seller-app && npm run dev -- --port 3001
```

## PostgreSQL Setup

```sql
CREATE USER microcommerce WITH PASSWORD 'microcommerce';
CREATE DATABASE auth_service OWNER microcommerce;
CREATE DATABASE user_service OWNER microcommerce;
CREATE DATABASE product_service OWNER microcommerce;
CREATE DATABASE category_service OWNER microcommerce;
CREATE DATABASE inventory_service OWNER microcommerce;
CREATE DATABASE search_service OWNER microcommerce;
CREATE DATABASE cart_service OWNER microcommerce;
CREATE DATABASE order_service OWNER microcommerce;
CREATE DATABASE payment_service OWNER microcommerce;
CREATE DATABASE shipping_service OWNER microcommerce;
CREATE DATABASE review_service OWNER microcommerce;
CREATE DATABASE recommendation_service OWNER microcommerce;
CREATE DATABASE notification_service OWNER microcommerce;
CREATE DATABASE seller_service OWNER microcommerce;
CREATE DATABASE analytics_service OWNER microcommerce;
```

## Ports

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

## Test

```bash
python -m pytest
```

Without pytest installed, the integration tests also run with:

```bash
PYTHONPATH=shared/python python -m unittest discover tests
```
