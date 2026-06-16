from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from uuid import uuid4

from .events import EventBus, EventEnvelope, utc_now
from .security import TokenPair, TokenService, hash_password, verify_password


def new_id() -> str:
    return str(uuid4())


def money(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class User:
    id: str
    email: str
    password_hash: str
    role: str
    full_name: str
    enabled: bool = True
    addresses: list[dict[str, str]] = field(default_factory=list)
    preferences: dict[str, Any] = field(default_factory=dict)


@dataclass
class Seller:
    id: str
    user_id: str
    store_name: str
    status: str = "pending"
    rating: Decimal = Decimal("0.00")
    performance: dict[str, Any] = field(default_factory=dict)


@dataclass
class Category:
    id: str
    name: str
    parent_id: str | None = None
    active: bool = True


@dataclass
class Product:
    id: str
    seller_id: str
    category_id: str
    name: str
    description: str
    price: Decimal
    sku: str
    brand: str
    images: list[str]
    attributes: dict[str, Any]
    status: str = "active"
    rating: Decimal = Decimal("0.00")


@dataclass
class InventoryRecord:
    product_id: str
    available: int
    reserved: int = 0
    low_stock_threshold: int = 3


@dataclass
class CartItem:
    id: str
    product_id: str
    quantity: int
    unit_price: Decimal


@dataclass
class Cart:
    customer_id: str
    items: list[CartItem] = field(default_factory=list)


@dataclass
class OrderItem:
    product_id: str
    seller_id: str
    quantity: int
    unit_price: Decimal
    name: str


@dataclass
class Order:
    id: str
    reference: str
    customer_id: str
    items: list[OrderItem]
    status: str
    total: Decimal
    created_at: str


@dataclass
class Payment:
    id: str
    order_id: str
    amount: Decimal
    status: str
    idempotency_key: str


@dataclass
class Shipment:
    id: str
    order_id: str
    tracking_number: str
    status: str
    estimated_delivery_date: str


@dataclass
class Review:
    id: str
    customer_id: str
    product_id: str
    rating: int
    text: str
    status: str = "published"


class MarketplaceError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class MarketplaceDomain:
    def __init__(self, source: str = "marketplace-core", jwt_secret: str = "local-development-secret") -> None:
        self.source = source
        self.bus = EventBus()
        self.tokens = TokenService(jwt_secret)
        self.users: dict[str, User] = {}
        self.sellers: dict[str, Seller] = {}
        self.categories: dict[str, Category] = {}
        self.products: dict[str, Product] = {}
        self.inventory: dict[str, InventoryRecord] = {}
        self.carts: dict[str, Cart] = {}
        self.orders: dict[str, Order] = {}
        self.payments: dict[str, Payment] = {}
        self.shipments: dict[str, Shipment] = {}
        self.reviews: dict[str, Review] = {}
        self.notifications: dict[str, list[dict[str, Any]]] = {}
        self.analytics_events: list[dict[str, Any]] = []
        self.payment_idempotency: dict[str, str] = {}

    def _publish(self, event_type: str, data: dict[str, Any], correlation_id: str | None = None) -> None:
        envelope = EventEnvelope.new(event_type, self.source, data, correlation_id)
        self.bus.publish(envelope)
        self.analytics_events.append({"event_type": event_type, "data": data, "occurred_at": envelope.occurred_at})

    def register_user(self, email: str, password: str, full_name: str, role: str = "customer") -> User:
        if role not in {"customer", "seller", "administrator"}:
            raise MarketplaceError("INVALID_ROLE", "Role is not supported.")
        if any(user.email.lower() == email.lower() for user in self.users.values()):
            raise MarketplaceError("EMAIL_ALREADY_REGISTERED", "A user with this email already exists.")
        user = User(id=new_id(), email=email.lower(), password_hash=hash_password(password), role=role, full_name=full_name)
        self.users[user.id] = user
        self._publish("user.registered", {"user_id": user.id, "role": role})
        return user

    def login(self, email: str, password: str) -> TokenPair:
        user = next((candidate for candidate in self.users.values() if candidate.email == email.lower()), None)
        if user is None or not user.enabled or not verify_password(password, user.password_hash):
            raise MarketplaceError("INVALID_CREDENTIALS", "Email or password is incorrect.")
        self._publish("user.logged_in", {"user_id": user.id, "role": user.role})
        return self.tokens.issue(user.id, user.role)

    def refresh(self, refresh_token: str) -> TokenPair:
        claims = self.tokens.verify(refresh_token, "refresh")
        user = self.users.get(str(claims["sub"]))
        if user is None or not user.enabled:
            raise MarketplaceError("INVALID_REFRESH_TOKEN", "Refresh token is not valid.")
        return self.tokens.issue(user.id, user.role)

    def disable_user(self, administrator_id: str, user_id: str) -> User:
        self.require_role(administrator_id, {"administrator"})
        user = self._user(user_id)
        user.enabled = False
        self._publish("audit.user_disabled", {"administrator_id": administrator_id, "user_id": user_id})
        return user

    def register_seller(self, user_id: str, store_name: str) -> Seller:
        user = self._user(user_id)
        if user.role not in {"seller", "administrator"}:
            raise MarketplaceError("SELLER_ROLE_REQUIRED", "Only seller users can register stores.")
        seller = Seller(id=new_id(), user_id=user_id, store_name=store_name)
        self.sellers[seller.id] = seller
        self._publish("seller.registered", {"seller_id": seller.id, "user_id": user_id})
        return seller

    def approve_seller(self, administrator_id: str, seller_id: str) -> Seller:
        self.require_role(administrator_id, {"administrator"})
        seller = self._seller(seller_id)
        seller.status = "approved"
        self.notify(seller.user_id, "seller_approved", f"{seller.store_name} is approved.")
        self._publish("seller.approved", {"seller_id": seller_id})
        return seller

    def create_category(self, administrator_id: str, name: str, parent_id: str | None = None) -> Category:
        self.require_role(administrator_id, {"administrator"})
        if parent_id is not None and parent_id not in self.categories:
            raise MarketplaceError("PARENT_CATEGORY_NOT_FOUND", "Parent category was not found.")
        category = Category(id=new_id(), name=name, parent_id=parent_id)
        self.categories[category.id] = category
        return category

    def category_tree(self) -> list[dict[str, Any]]:
        nodes = {category_id: {**asdict(category), "children": []} for category_id, category in self.categories.items()}
        roots: list[dict[str, Any]] = []
        for node in nodes.values():
            parent_id = node["parent_id"]
            if parent_id and parent_id in nodes:
                nodes[parent_id]["children"].append(node)
            else:
                roots.append(node)
        return roots

    def create_product(
        self,
        actor_user_id: str,
        seller_id: str,
        category_id: str,
        name: str,
        description: str,
        price: Decimal | int | float | str,
        sku: str,
        brand: str,
        images: list[str],
        attributes: dict[str, Any],
    ) -> Product:
        seller = self._seller(seller_id)
        if seller.status != "approved":
            raise MarketplaceError("SELLER_NOT_APPROVED", "Seller must be approved before adding products.")
        self.require_seller_owner_or_admin(actor_user_id, seller_id)
        if category_id not in self.categories:
            raise MarketplaceError("CATEGORY_NOT_FOUND", "Category was not found.")
        product = Product(
            id=new_id(),
            seller_id=seller_id,
            category_id=category_id,
            name=name,
            description=description,
            price=money(price),
            sku=sku,
            brand=brand,
            images=images,
            attributes=attributes,
        )
        self.products[product.id] = product
        self._publish("product.created", {"product_id": product.id, "seller_id": seller_id, "category_id": category_id})
        return product

    def update_product(self, actor_user_id: str, product_id: str, **changes: Any) -> Product:
        product = self._product(product_id)
        self.require_seller_owner_or_admin(actor_user_id, product.seller_id)
        allowed = {"name", "description", "price", "brand", "images", "attributes", "status", "category_id"}
        for key, value in changes.items():
            if key not in allowed:
                raise MarketplaceError("UNSUPPORTED_PRODUCT_FIELD", f"{key} cannot be updated.")
            setattr(product, key, money(value) if key == "price" else value)
        self._publish("product.updated", {"product_id": product_id})
        return product

    def set_inventory(self, actor_user_id: str, product_id: str, available: int) -> InventoryRecord:
        product = self._product(product_id)
        self.require_seller_owner_or_admin(actor_user_id, product.seller_id)
        record = self.inventory.get(product_id, InventoryRecord(product_id=product_id, available=0))
        record.available = available
        self.inventory[product_id] = record
        event_type = "inventory.low_stock" if available <= record.low_stock_threshold else "inventory.updated"
        self._publish(event_type, {"product_id": product_id, "available": available})
        return record

    def search_products(
        self,
        query: str = "",
        category_id: str | None = None,
        seller_id: str | None = None,
        min_price: Decimal | int | float | str | None = None,
        max_price: Decimal | int | float | str | None = None,
        min_rating: Decimal | int | float | str | None = None,
        in_stock: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort: str = "name",
    ) -> dict[str, Any]:
        query_lower = query.lower().strip()
        results = [product for product in self.products.values() if product.status == "active"]
        if query_lower:
            results = [
                product
                for product in results
                if query_lower in product.name.lower()
                or query_lower in product.description.lower()
                or query_lower in product.brand.lower()
                or query_lower in self._seller(product.seller_id).store_name.lower()
                or query_lower in self._category(product.category_id).name.lower()
            ]
        if category_id:
            results = [product for product in results if product.category_id == category_id]
        if seller_id:
            results = [product for product in results if product.seller_id == seller_id]
        if min_price is not None:
            results = [product for product in results if product.price >= money(min_price)]
        if max_price is not None:
            results = [product for product in results if product.price <= money(max_price)]
        if min_rating is not None:
            results = [product for product in results if product.rating >= money(min_rating)]
        if in_stock is not None:
            results = [product for product in results if (self.inventory.get(product.id, InventoryRecord(product.id, 0)).available > 0) is in_stock]
        if sort == "price":
            results.sort(key=lambda product: product.price)
        elif sort == "rating":
            results.sort(key=lambda product: product.rating, reverse=True)
        else:
            results.sort(key=lambda product: product.name)
        start = max(page - 1, 0) * page_size
        self._publish("search.performed", {"query": query, "result_count": len(results)})
        return {"items": [self.serialize(product) for product in results[start : start + page_size]], "total": len(results), "page": page}

    def get_cart(self, customer_id: str) -> Cart:
        self.require_role(customer_id, {"customer", "administrator"})
        return self.carts.setdefault(customer_id, Cart(customer_id=customer_id))

    def add_cart_item(self, customer_id: str, product_id: str, quantity: int) -> Cart:
        if quantity <= 0:
            raise MarketplaceError("INVALID_QUANTITY", "Quantity must be greater than zero.")
        product = self._product(product_id)
        record = self.inventory.get(product_id)
        if record is None or record.available < quantity:
            raise MarketplaceError("INSUFFICIENT_INVENTORY", "Not enough inventory is available.")
        cart = self.get_cart(customer_id)
        item = next((candidate for candidate in cart.items if candidate.product_id == product_id), None)
        if item:
            item.quantity += quantity
        else:
            cart.items.append(CartItem(id=new_id(), product_id=product_id, quantity=quantity, unit_price=product.price))
        self._publish("cart.item_added", {"customer_id": customer_id, "product_id": product_id, "quantity": quantity})
        return cart

    def update_cart_item(self, customer_id: str, item_id: str, quantity: int) -> Cart:
        cart = self.get_cart(customer_id)
        item = next((candidate for candidate in cart.items if candidate.id == item_id), None)
        if item is None:
            raise MarketplaceError("CART_ITEM_NOT_FOUND", "Cart item was not found.")
        if quantity <= 0:
            cart.items = [candidate for candidate in cart.items if candidate.id != item_id]
        else:
            item.quantity = quantity
        return cart

    def checkout(self, customer_id: str, payment_method: str, idempotency_key: str) -> dict[str, Any]:
        cart = self.get_cart(customer_id)
        if not cart.items:
            raise MarketplaceError("EMPTY_CART", "Cart is empty.")
        order = self.create_order_from_cart(customer_id)
        reservation_ids = self.reserve_order_inventory(order.id)
        payment = self.process_payment(order.id, payment_method, idempotency_key)
        if payment.status == "succeeded":
            self.confirm_inventory(order.id, reservation_ids)
            order.status = "paid"
            shipment = self.create_shipment(order.id)
            self.notify(customer_id, "payment_success", f"Order {order.reference} was paid.")
            cart.items.clear()
            return {"order": self.serialize(order), "payment": self.serialize(payment), "shipment": self.serialize(shipment)}
        self.release_inventory(order.id, reservation_ids)
        order.status = "cancelled"
        self.notify(customer_id, "payment_failed", f"Payment for order {order.reference} failed.")
        return {"order": self.serialize(order), "payment": self.serialize(payment), "shipment": None}

    def create_order_from_cart(self, customer_id: str) -> Order:
        cart = self.get_cart(customer_id)
        items: list[OrderItem] = []
        total = money(0)
        for cart_item in cart.items:
            product = self._product(cart_item.product_id)
            items.append(
                OrderItem(
                    product_id=product.id,
                    seller_id=product.seller_id,
                    quantity=cart_item.quantity,
                    unit_price=product.price,
                    name=product.name,
                )
            )
            total += product.price * cart_item.quantity
        order = Order(
            id=new_id(),
            reference=f"MC-{len(self.orders) + 1:08d}",
            customer_id=customer_id,
            items=items,
            status="awaiting_payment",
            total=money(total),
            created_at=utc_now().isoformat(),
        )
        self.orders[order.id] = order
        self._publish("order.created", {"order_id": order.id, "customer_id": customer_id, "total": str(order.total)})
        return order

    def reserve_order_inventory(self, order_id: str) -> list[str]:
        order = self._order(order_id)
        reserved: list[str] = []
        for item in order.items:
            record = self.inventory.get(item.product_id)
            if record is None or record.available < item.quantity:
                self.release_inventory(order_id, reserved)
                raise MarketplaceError("INSUFFICIENT_INVENTORY", "Inventory could not be reserved.")
            record.available -= item.quantity
            record.reserved += item.quantity
            reserved.append(item.product_id)
        self._publish("inventory.updated", {"order_id": order_id, "reserved_products": reserved})
        return reserved

    def confirm_inventory(self, order_id: str, product_ids: list[str]) -> None:
        order = self._order(order_id)
        for item in order.items:
            if item.product_id in product_ids:
                self.inventory[item.product_id].reserved -= item.quantity
        self._publish("inventory.updated", {"order_id": order_id, "confirmed_products": product_ids})

    def release_inventory(self, order_id: str, product_ids: list[str]) -> None:
        order = self._order(order_id)
        for item in order.items:
            if item.product_id in product_ids:
                record = self.inventory[item.product_id]
                record.available += item.quantity
                record.reserved -= item.quantity
        self._publish("inventory.updated", {"order_id": order_id, "released_products": product_ids})

    def process_payment(self, order_id: str, payment_method: str, idempotency_key: str) -> Payment:
        if idempotency_key in self.payment_idempotency:
            return self._payment(self.payment_idempotency[idempotency_key])
        order = self._order(order_id)
        status = "succeeded" if payment_method in {"test_success", "card_success"} else "failed"
        payment = Payment(id=new_id(), order_id=order_id, amount=order.total, status=status, idempotency_key=idempotency_key)
        self.payments[payment.id] = payment
        self.payment_idempotency[idempotency_key] = payment.id
        event_type = "payment.succeeded" if status == "succeeded" else "payment.failed"
        self._publish(event_type, {"payment_id": payment.id, "order_id": order_id, "amount": str(payment.amount)})
        return payment

    def refund_payment(self, payment_id: str) -> Payment:
        payment = self._payment(payment_id)
        payment.status = "refunded"
        self._publish("payment.refunded", {"payment_id": payment_id, "order_id": payment.order_id})
        return payment

    def create_shipment(self, order_id: str) -> Shipment:
        order = self._order(order_id)
        shipment = Shipment(
            id=new_id(),
            order_id=order_id,
            tracking_number=f"LOCAL{len(self.shipments) + 1:010d}",
            status="dispatched",
            estimated_delivery_date=utc_now().date().isoformat(),
        )
        self.shipments[shipment.id] = shipment
        self._publish("shipment.created", {"shipment_id": shipment.id, "order_id": order.id})
        self._publish("shipment.dispatched", {"shipment_id": shipment.id, "order_id": order.id})
        return shipment

    def update_shipment_status(self, shipment_id: str, status: str) -> Shipment:
        if status not in {"pending", "dispatched", "in_transit", "out_for_delivery", "delivered", "returned"}:
            raise MarketplaceError("INVALID_SHIPMENT_STATUS", "Shipment status is not supported.")
        shipment = self._shipment(shipment_id)
        shipment.status = status
        if status == "delivered":
            self._order(shipment.order_id).status = "delivered"
            self._publish("shipment.delivered", {"shipment_id": shipment.id, "order_id": shipment.order_id})
        return shipment

    def cancel_order(self, customer_id: str, order_id: str) -> Order:
        order = self._order(order_id)
        if order.customer_id != customer_id:
            self.require_role(customer_id, {"administrator"})
        if order.status in {"shipped", "delivered"}:
            raise MarketplaceError("ORDER_CANNOT_BE_CANCELLED", "Shipped or delivered orders cannot be cancelled.")
        order.status = "cancelled"
        self._publish("order.cancelled", {"order_id": order_id})
        return order

    def create_review(self, customer_id: str, product_id: str, rating: int, text: str) -> Review:
        if not 1 <= rating <= 5:
            raise MarketplaceError("INVALID_RATING", "Rating must be between 1 and 5.")
        purchased = any(
            order.customer_id == customer_id
            and order.status in {"paid", "processing", "shipped", "delivered"}
            and any(item.product_id == product_id for item in order.items)
            for order in self.orders.values()
        )
        if not purchased:
            raise MarketplaceError("REVIEW_REQUIRES_PURCHASE", "Customer can only review purchased products.")
        review = Review(id=new_id(), customer_id=customer_id, product_id=product_id, rating=rating, text=text)
        self.reviews[review.id] = review
        ratings = [candidate.rating for candidate in self.reviews.values() if candidate.product_id == product_id and candidate.status == "published"]
        self.products[product_id].rating = money(sum(ratings) / len(ratings))
        self._publish("review.created", {"review_id": review.id, "product_id": product_id, "rating": rating})
        return review

    def recommend_products(self, customer_id: str, limit: int = 8) -> list[dict[str, Any]]:
        bought_categories = {
            self.products[item.product_id].category_id
            for order in self.orders.values()
            if order.customer_id == customer_id
            for item in order.items
            if item.product_id in self.products
        }
        candidates = [product for product in self.products.values() if product.status == "active"]
        if bought_categories:
            candidates.sort(key=lambda product: (product.category_id not in bought_categories, -product.rating))
        else:
            candidates.sort(key=lambda product: product.rating, reverse=True)
        return [self.serialize(product) for product in candidates[:limit]]

    def notify(self, user_id: str, kind: str, message: str) -> dict[str, Any]:
        notification = {
            "id": new_id(),
            "user_id": user_id,
            "kind": kind,
            "message": message,
            "read": False,
            "created_at": utc_now().isoformat(),
        }
        self.notifications.setdefault(user_id, []).append(notification)
        return notification

    def analytics_summary(self) -> dict[str, Any]:
        revenue = sum(payment.amount for payment in self.payments.values() if payment.status in {"succeeded", "refunded"})
        best_products: dict[str, int] = {}
        best_sellers: dict[str, int] = {}
        for order in self.orders.values():
            if order.status in {"paid", "processing", "shipped", "delivered"}:
                for item in order.items:
                    best_products[item.product_id] = best_products.get(item.product_id, 0) + item.quantity
                    best_sellers[item.seller_id] = best_sellers.get(item.seller_id, 0) + item.quantity
        return {
            "registrations": len([event for event in self.analytics_events if event["event_type"] == "user.registered"]),
            "completed_orders": len([order for order in self.orders.values() if order.status in {"paid", "processing", "shipped", "delivered"}]),
            "payments": len(self.payments),
            "revenue": str(money(revenue)),
            "best_products": best_products,
            "best_sellers": best_sellers,
        }

    def require_role(self, user_id: str, roles: set[str]) -> None:
        user = self._user(user_id)
        if user.role not in roles:
            raise MarketplaceError("AUTHORIZATION_FAILED", "User does not have the required role.")

    def require_seller_owner_or_admin(self, user_id: str, seller_id: str) -> None:
        user = self._user(user_id)
        seller = self._seller(seller_id)
        if user.role == "administrator":
            return
        if user.role != "seller" or seller.user_id != user_id:
            raise MarketplaceError("AUTHORIZATION_FAILED", "User cannot manage this seller resource.")

    def serialize(self, value: Any) -> Any:
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, list):
            return [self.serialize(item) for item in value]
        if hasattr(value, "__dataclass_fields__"):
            return {key: self.serialize(item) for key, item in asdict(value).items()}
        if isinstance(value, dict):
            return {key: self.serialize(item) for key, item in value.items()}
        return value

    def _user(self, user_id: str) -> User:
        if user_id not in self.users:
            raise MarketplaceError("USER_NOT_FOUND", "User was not found.")
        return self.users[user_id]

    def _seller(self, seller_id: str) -> Seller:
        if seller_id not in self.sellers:
            raise MarketplaceError("SELLER_NOT_FOUND", "Seller was not found.")
        return self.sellers[seller_id]

    def _category(self, category_id: str) -> Category:
        if category_id not in self.categories:
            raise MarketplaceError("CATEGORY_NOT_FOUND", "Category was not found.")
        return self.categories[category_id]

    def _product(self, product_id: str) -> Product:
        if product_id not in self.products:
            raise MarketplaceError("PRODUCT_NOT_FOUND", "Product was not found.")
        return self.products[product_id]

    def _order(self, order_id: str) -> Order:
        if order_id not in self.orders:
            raise MarketplaceError("ORDER_NOT_FOUND", "Order was not found.")
        return self.orders[order_id]

    def _payment(self, payment_id: str) -> Payment:
        if payment_id not in self.payments:
            raise MarketplaceError("PAYMENT_NOT_FOUND", "Payment was not found.")
        return self.payments[payment_id]

    def _shipment(self, shipment_id: str) -> Shipment:
        if shipment_id not in self.shipments:
            raise MarketplaceError("SHIPMENT_NOT_FOUND", "Shipment was not found.")
        return self.shipments[shipment_id]


def seed_marketplace(domain: MarketplaceDomain) -> dict[str, Any]:
    admin = domain.register_user("admin@example.test", "admin123", "Platform Admin", "administrator")
    customers = [
        domain.register_user("alex@example.test", "customer123", "Alex Customer", "customer"),
        domain.register_user("blair@example.test", "customer123", "Blair Customer", "customer"),
        domain.register_user("casey@example.test", "customer123", "Casey Customer", "customer"),
    ]
    seller_users = [
        domain.register_user("seller1@example.test", "seller123", "North Seller", "seller"),
        domain.register_user("seller2@example.test", "seller123", "Urban Seller", "seller"),
        domain.register_user("seller3@example.test", "seller123", "Home Seller", "seller"),
    ]
    sellers = [
        domain.approve_seller(admin.id, domain.register_seller(seller_users[0].id, "North Market").id),
        domain.approve_seller(admin.id, domain.register_seller(seller_users[1].id, "Urban Goods").id),
        domain.approve_seller(admin.id, domain.register_seller(seller_users[2].id, "Home Supply").id),
    ]
    category_names = ["Electronics", "Books", "Home", "Kitchen", "Fitness", "Beauty", "Toys", "Outdoors"]
    categories = [domain.create_category(admin.id, name) for name in category_names]
    products: list[Product] = []
    for index in range(30):
        seller = sellers[index % len(sellers)]
        seller_user = domain._user(seller.user_id)
        category = categories[index % len(categories)]
        product = domain.create_product(
            seller_user.id,
            seller.id,
            category.id,
            f"{category.name} Product {index + 1}",
            f"Durable {category.name.lower()} item from {seller.store_name}",
            Decimal("9.99") + Decimal(index * 3),
            f"SKU-{index + 1:04d}",
            ["Acme", "Northstar", "Vertex"][index % 3],
            [f"https://placehold.co/600x400?text=Product+{index + 1}"],
            {"color": ["black", "white", "green"][index % 3], "warranty_months": 12},
        )
        domain.set_inventory(seller_user.id, product.id, 10 + index)
        products.append(product)
    domain.add_cart_item(customers[0].id, products[0].id, 2)
    completed = domain.checkout(customers[0].id, "test_success", "seed-payment-1")
    domain.create_review(customers[0].id, products[0].id, 5, "Exactly as described.")
    domain.add_cart_item(customers[1].id, products[1].id, 1)
    failed = domain.checkout(customers[1].id, "test_failed", "seed-payment-2")
    return {
        "admin": domain.serialize(admin),
        "customers": domain.serialize(customers),
        "sellers": domain.serialize(sellers),
        "categories": domain.serialize(categories),
        "products": domain.serialize(products),
        "completed_checkout": completed,
        "failed_checkout": failed,
    }
