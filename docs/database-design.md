# Database Design

The current local implementation uses an in-memory repository for first-run simplicity. The service boundaries map directly to independent PostgreSQL databases or schemas.

## Persistence Boundaries

- Auth stores credentials and refresh-token state.
- User stores profiles, addresses and preferences.
- Seller stores store metadata, verification status and performance data.
- Category stores hierarchical category records.
- Product stores catalogue records, images, attributes and seller ownership.
- Inventory stores inventory levels and transaction history.
- Cart stores durable cart metadata, while Redis is intended for active cart item state and expiration.
- Order stores orders, order items, price snapshots and order status history.
- Payment stores simulated payment records and idempotency keys.
- Shipping stores shipments and tracking history.
- Review stores reviews, moderation state and aggregate rating inputs.
- Recommendation stores user/product signals and rule output.
- Notification stores in-app notifications and local mailbox records.
- Analytics stores append-only event facts and aggregate projections.

No foreign keys cross service-owned databases. References use UUIDs and are validated through REST or event projections.
