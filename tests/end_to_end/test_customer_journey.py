from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared" / "python"))

from microcommerce.domain import MarketplaceDomain


class CustomerJourneyTests(unittest.TestCase):
    def test_main_customer_journey(self) -> None:
        domain = MarketplaceDomain()

        admin = domain.register_user("admin@journey.local", "admin123", "Admin", "administrator")
        customer = domain.register_user("customer@journey.local", "customer123", "Customer", "customer")
        seller_user = domain.register_user("seller@journey.local", "seller123", "Seller", "seller")
        seller = domain.register_seller(seller_user.id, "Journey Store")
        seller = domain.approve_seller(admin.id, seller.id)
        category = domain.create_category(admin.id, "Books")
        product = domain.create_product(
            seller_user.id,
            seller.id,
            category.id,
            "Architecture Handbook",
            "Practical marketplace architecture notes",
            "29.00",
            "BOOK-001",
            "MicroPress",
            ["https://placehold.co/600x400?text=Book"],
            {"format": "paperback"},
        )
        domain.set_inventory(seller_user.id, product.id, 7)

        search = domain.search_products("architecture")
        self.assertEqual(search["total"], 1)

        domain.add_cart_item(customer.id, product.id, 1)
        result = domain.checkout(customer.id, "test_success", "journey-payment")
        review = domain.create_review(customer.id, product.id, 5, "Useful and concise.")
        analytics = domain.analytics_summary()

        self.assertEqual(result["order"]["status"], "paid")
        self.assertEqual(domain.inventory[product.id].available, 6)
        self.assertEqual(result["shipment"]["status"], "dispatched")
        self.assertEqual(review.rating, 5)
        self.assertGreaterEqual(len(domain.notifications[customer.id]), 1)
        self.assertEqual(analytics["completed_orders"], 1)
        self.assertEqual(analytics["best_products"][product.id], 1)


if __name__ == "__main__":
    unittest.main()
