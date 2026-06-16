# Event Catalogue

All events use this envelope:

```json
{
  "event_id": "UUID",
  "event_type": "order.created",
  "event_version": "1.0",
  "source": "order-service",
  "correlation_id": "UUID",
  "occurred_at": "UTC ISO timestamp",
  "data": {}
}
```

| Event | Producer | Consumers | Notes |
| --- | --- | --- | --- |
| user.registered | auth-service | analytics-service, notification-service | Registration metric and welcome notification. |
| user.logged_in | auth-service | analytics-service | Login metric. |
| seller.registered | seller-service | analytics-service | Pending seller onboarding. |
| seller.approved | seller-service | notification-service, analytics-service | Seller may list products. |
| product.created | product-service | search-service, recommendation-service, analytics-service | Search index update. |
| product.updated | product-service | search-service, recommendation-service | Search index refresh. |
| inventory.updated | inventory-service | search-service, analytics-service | Stock availability update. |
| inventory.low_stock | inventory-service | notification-service, analytics-service | Seller/admin stock alert. |
| cart.item_added | cart-service | analytics-service, recommendation-service | Cart signal. |
| order.created | order-service | analytics-service, notification-service | Checkout started. |
| order.cancelled | order-service | inventory-service, notification-service, analytics-service | Compensating release path. |
| payment.succeeded | payment-service | order-service, inventory-service, shipping-service, notification-service, analytics-service | Checkout success path. |
| payment.failed | payment-service | order-service, inventory-service, notification-service, analytics-service | Checkout failure path. |
| payment.refunded | payment-service | order-service, analytics-service | Refund tracking. |
| shipment.created | shipping-service | notification-service, analytics-service | Tracking created. |
| shipment.dispatched | shipping-service | notification-service, analytics-service | Shipment has left warehouse. |
| shipment.delivered | shipping-service | order-service, notification-service, analytics-service | Order delivered. |
| review.created | review-service | product-service, analytics-service | Rating update. |
| product.viewed | product-service | recommendation-service, analytics-service | Personalization signal. |
| search.performed | search-service | analytics-service | Search metric. |

Consumers are designed around retries, dead-letter capture, idempotent event IDs and malformed-message isolation.
