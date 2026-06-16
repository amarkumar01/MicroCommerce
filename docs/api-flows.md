# API Flows

## Checkout

1. Customer adds a product to the cart through `POST /api/v1/cart/items`.
2. Customer starts checkout through `POST /api/v1/orders`.
3. Cart state is validated and converted into price-snapshotted order items.
4. Inventory is reserved for each item.
5. Payment is processed with an idempotency key.
6. On success, reservation is confirmed, the order becomes `paid`, a shipment is created, the cart is cleared and notifications/analytics are recorded.
7. On failure, reservation is released, the order is cancelled and the customer receives a failure notification.

The workflow uses compensating actions instead of a distributed transaction.

## Main Customer Journey

1. Register customer: `POST /api/v1/auth/register`.
2. Register seller and approve seller: `POST /api/v1/sellers`, `POST /api/v1/sellers/{seller_id}/approve`.
3. Create category and product: `POST /api/v1/categories`, `POST /api/v1/products`.
4. Add inventory: `PUT /api/v1/inventory/{product_id}`.
5. Search product: `GET /api/v1/search/products?q=...`.
6. Add product to cart: `POST /api/v1/cart/items`.
7. Checkout: `POST /api/v1/orders`.
8. Submit review: `POST /api/v1/reviews`.
9. Inspect analytics: `GET /api/v1/analytics/summary`.
