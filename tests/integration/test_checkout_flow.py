from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared" / "python"))

from microcommerce.domain import MarketplaceDomain, MarketplaceError


class CheckoutFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.domain = MarketplaceDomain()
        self.admin = self.domain.register_user("admin@test.local", "admin123", "Admin", "administrator")
        self.customer = self.domain.register_user("customer@test.local", "customer123", "Customer", "customer")
        self.seller_user = self.domain.register_user("seller@test.local", "seller123", "Seller", "seller")
        self.seller = self.domain.approve_seller(self.admin.id, self.domain.register_seller(self.seller_user.id, "Seller Store").id)
        self.category = self.domain.create_category(self.admin.id, "Electronics")
        self.product = self.domain.create_product(
            self.seller_user.id,
            self.seller.id,
            self.category.id,
            "Wireless Keyboard",
            "Compact keyboard",
            "49.99",
            "KEY-001",
            "Acme",
            ["https://placehold.co/600x400?text=Keyboard"],
            {"layout": "US"},
        )
        self.domain.set_inventory(self.seller_user.id, self.product.id, 5)

    def test_successful_checkout_reduces_inventory_and_creates_downstream_records(self) -> None:
        self.domain.add_cart_item(self.customer.id, self.product.id, 2)

        result = self.domain.checkout(self.customer.id, "test_success", "payment-key-1")

        self.assertEqual(result["order"]["status"], "paid")
        self.assertEqual(result["payment"]["status"], "succeeded")
        self.assertIsNotNone(result["shipment"])
        self.assertEqual(self.domain.inventory[self.product.id].available, 3)
        self.assertEqual(self.domain.inventory[self.product.id].reserved, 0)
        self.assertEqual(self.domain.get_cart(self.customer.id).items, [])
        self.assertGreaterEqual(len(self.domain.notifications[self.customer.id]), 1)
        self.assertEqual(self.domain.analytics_summary()["completed_orders"], 1)

    def test_insufficient_inventory_is_rejected_before_checkout(self) -> None:
        with self.assertRaisesRegex(MarketplaceError, "Not enough inventory"):
            self.domain.add_cart_item(self.customer.id, self.product.id, 99)

    def test_failed_payment_releases_inventory_and_cancels_order(self) -> None:
        self.domain.add_cart_item(self.customer.id, self.product.id, 1)

        result = self.domain.checkout(self.customer.id, "test_failed", "payment-key-2")

        self.assertEqual(result["order"]["status"], "cancelled")
        self.assertEqual(result["payment"]["status"], "failed")
        self.assertEqual(self.domain.inventory[self.product.id].available, 5)
        self.assertEqual(self.domain.inventory[self.product.id].reserved, 0)

    def test_duplicate_payment_request_returns_existing_payment(self) -> None:
        order = self.domain.create_order_from_cart(self.customer.id)
        payment1 = self.domain.process_payment(order.id, "test_success", "same-key")
        payment2 = self.domain.process_payment(order.id, "test_failed", "same-key")

        self.assertEqual(payment1.id, payment2.id)
        self.assertEqual(payment2.status, "succeeded")

    def test_unauthorised_product_update_is_rejected(self) -> None:
        other_seller = self.domain.register_user("seller2@test.local", "seller123", "Other Seller", "seller")

        with self.assertRaisesRegex(MarketplaceError, "User cannot manage"):
            self.domain.update_product(other_seller.id, self.product.id, name="Hacked")

    def test_customer_cannot_review_unpurchased_product(self) -> None:
        with self.assertRaisesRegex(MarketplaceError, "purchased products"):
            self.domain.create_review(self.customer.id, self.product.id, 4, "Looks good")

    def test_invalid_refresh_token_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.domain.refresh("not.a.valid.token")

    def test_cannot_cancel_delivered_order(self) -> None:
        self.domain.add_cart_item(self.customer.id, self.product.id, 1)
        result = self.domain.checkout(self.customer.id, "test_success", "payment-key-3")
        shipment_id = result["shipment"]["id"]
        self.domain.update_shipment_status(shipment_id, "delivered")

        with self.assertRaisesRegex(MarketplaceError, "cannot be cancelled"):
            self.domain.cancel_order(self.customer.id, result["order"]["id"])


if __name__ == "__main__":
    unittest.main()
