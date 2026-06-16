# Architecture

MicroCommerce is a local-first multi-vendor marketplace built as a monorepo with independently runnable FastAPI services, a gateway/BFF, two React frontends and shared contracts. The local implementation uses a process-local repository so the application can be started without Docker. The boundaries, environment keys, event names and endpoint shapes are aligned with a later PostgreSQL, Redis and RabbitMQ implementation.

## Services

| Service | Responsibility |
| --- | --- |
| auth-service | Registration, login, refresh tokens, logout and current identity. |
| user-service | Customer profiles, addresses, contact details, preferences and account disabling. |
| seller-service | Seller registration, store metadata, verification status and seller performance. |
| category-service | Hierarchical categories and active/inactive category management. |
| product-service | Product catalogue, seller ownership checks, price snapshots and product events. |
| inventory-service | Stock, reservations, confirmation, release and low-stock/out-of-stock signals. |
| search-service | Product search, filtering, sorting and search analytics. |
| cart-service | Active customer carts, cart items, cart validation and abandonment-ready state. |
| order-service | Order lifecycle, references, history and cancellation rules. |
| payment-service | Simulated payment outcomes, idempotency and refunds. |
| shipping-service | Shipments, tracking numbers, delivery estimates and status updates. |
| review-service | Purchased-product review validation, ratings and moderation status. |
| recommendation-service | Rule-based recommendations and cold-start fallback products. |
| notification-service | In-app notifications and local simulated email notification logs. |
| analytics-service | Event-derived business metrics, best sellers, best products and revenue. |
| gateway | Frontend entry point, token validation, correlation propagation and aggregation. |

## Communication Matrix

| From | To | Mode | Purpose |
| --- | --- | --- | --- |
| frontend apps | gateway | REST | Customer, seller and administrator workflows. |
| gateway | all services | REST | Request routing and aggregation. |
| auth-service | analytics-service | Event | Registration and login metrics. |
| seller-service | notification-service, analytics-service | Event | Seller registration and approval notifications. |
| product-service | search-service, recommendation-service, analytics-service | Event | Search index and recommendation refresh. |
| inventory-service | notification-service, analytics-service | Event | Low-stock and inventory status updates. |
| cart-service | analytics-service | Event | Cart additions and checkout intent. |
| order-service | inventory-service, payment-service, analytics-service | REST and Event | Checkout orchestration with compensating actions. |
| payment-service | order-service, inventory-service, notification-service, analytics-service | Event | Payment success, failure and refund handling. |
| shipping-service | notification-service, analytics-service | Event | Shipment lifecycle notifications. |
| review-service | product-service, analytics-service | Event | Rating recalculation and review metrics. |

## Database Ownership

| Service | Local database name | Primary entities |
| --- | --- | --- |
| auth-service | auth_service | Credentials, refresh tokens, auth events. |
| user-service | user_service | Profiles, addresses, preferences. |
| seller-service | seller_service | Sellers, stores, verification, performance. |
| category-service | category_service | Categories and hierarchy. |
| product-service | product_service | Products, images, attributes. |
| inventory-service | inventory_service | Inventory records and transactions. |
| search-service | search_service | Search index documents. |
| cart-service | cart_service | Cart metadata; Redis stores active cart state. |
| order-service | order_service | Orders, order items and status history. |
| payment-service | payment_service | Payment records and idempotency keys. |
| shipping-service | shipping_service | Shipments and tracking history. |
| review-service | review_service | Reviews, moderation state and rating snapshots. |
| recommendation-service | recommendation_service | User signals and recommendation state. |
| notification-service | notification_service | Notifications and local mailbox records. |
| analytics-service | analytics_service | Business event facts and aggregates. |

Services do not query another service database directly. Cross-service data moves through REST or events.

## Major Assumptions

- Local default persistence is in-memory to make first-run development fast; database URLs are provided for the production-ready adapter boundary.
- Payment and shipping are simulated and never store real card or carrier data.
- The gateway can run alone for local UI work; individual service ports are also available.
- Docker, Kubernetes, CI/CD and cloud infrastructure are deliberately out of scope for this stage.
