from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .domain import MarketplaceDomain, MarketplaceError, seed_marketplace
from .responses import api_error, api_success

LOGGER = logging.getLogger("microcommerce")
DOMAIN = MarketplaceDomain()
SEED: dict[str, Any] | None = None


def get_domain() -> MarketplaceDomain:
    global SEED
    if SEED is None:
        SEED = seed_marketplace(DOMAIN)
    return DOMAIN


def _extract_user_id(authorization: str | None, fallback_user_id: str | None = None) -> str:
    if fallback_user_id:
        return fallback_user_id
    if not authorization:
        raise MarketplaceError("AUTHENTICATION_REQUIRED", "A bearer token is required.")
    token = authorization.replace("Bearer ", "", 1)
    claims = get_domain().tokens.verify(token, "access")
    return str(claims["sub"])


def create_service_app(service_name: str, version: str = "0.1.0") -> Any:
    app = FastAPI(title=f"MicroCommerce {service_name}", version=version)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:3001"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def correlation_and_logging(request: Request, call_next: Callable[[Request], Any]) -> Any:
        correlation_id = request.headers.get("x-correlation-id", str(uuid4()))
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except MarketplaceError as exc:
            response = JSONResponse(status_code=_status_for(exc.code), content=api_error(exc.code, exc.message, correlation_id=correlation_id))
        except Exception:
            LOGGER.exception("Unhandled request error", extra={"correlation_id": correlation_id, "service": service_name})
            response = JSONResponse(
                status_code=500,
                content=api_error("INTERNAL_ERROR", "The request could not be completed.", correlation_id=correlation_id),
            )
        response.headers["x-correlation-id"] = correlation_id
        LOGGER.info(
            "request_completed",
            extra={
                "timestamp": time.time(),
                "service_name": service_name,
                "correlation_id": correlation_id,
                "path": request.url.path,
                "method": request.method,
                "response_status": response.status_code,
                "duration_ms": round((time.perf_counter() - start) * 1000, 2),
            },
        )
        return response

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "service": service_name}

    @app.get("/ready")
    def ready() -> dict[str, Any]:
        return {"status": "ready", "service": service_name}

    @app.get("/version")
    def app_version() -> dict[str, str]:
        return {"service": service_name, "version": version}

    domain = get_domain()
    register_routes(app, service_name, domain)
    return app


def register_routes(app: Any, service_name: str, domain: MarketplaceDomain) -> None:
    if service_name in {"auth-service", "gateway"}:

        @app.post("/api/v1/auth/register")
        def register(payload: dict[str, Any]) -> dict[str, Any]:
            user = domain.register_user(payload["email"], payload["password"], payload["full_name"], payload.get("role", "customer"))
            return api_success(domain.serialize(user))

        @app.post("/api/v1/auth/login")
        def login(payload: dict[str, Any]) -> dict[str, Any]:
            return api_success(domain.serialize(domain.login(payload["email"], payload["password"])))

        @app.post("/api/v1/auth/refresh")
        def refresh(payload: dict[str, Any]) -> dict[str, Any]:
            return api_success(domain.serialize(domain.refresh(payload["refresh_token"])))

        @app.post("/api/v1/auth/logout")
        def logout() -> dict[str, Any]:
            return api_success({"logged_out": True})

        @app.get("/api/v1/auth/me")
        def me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
            return api_success(domain.serialize(domain._user(_extract_user_id(authorization))))

    if service_name in {"user-service", "gateway"}:

        @app.get("/api/v1/users/{user_id}")
        def get_user(user_id: str) -> dict[str, Any]:
            return api_success(domain.serialize(domain._user(user_id)))

        @app.put("/api/v1/users/{user_id}")
        def update_user(user_id: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            actor = _extract_user_id(authorization, payload.get("actor_user_id"))
            if actor != user_id:
                domain.require_role(actor, {"administrator"})
            user = domain._user(user_id)
            for key in {"full_name", "addresses", "preferences"} & payload.keys():
                setattr(user, key, payload[key])
            return api_success(domain.serialize(user))

    if service_name in {"seller-service", "gateway"}:

        @app.post("/api/v1/sellers")
        def register_seller(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            user_id = _extract_user_id(authorization, payload.get("user_id"))
            return api_success(domain.serialize(domain.register_seller(user_id, payload["store_name"])))

        @app.post("/api/v1/sellers/{seller_id}/approve")
        def approve_seller(seller_id: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            admin_id = _extract_user_id(authorization, payload.get("administrator_id"))
            return api_success(domain.serialize(domain.approve_seller(admin_id, seller_id)))

        @app.get("/api/v1/sellers")
        def sellers() -> dict[str, Any]:
            return api_success(domain.serialize(list(domain.sellers.values())))

    if service_name in {"category-service", "gateway"}:

        @app.get("/api/v1/categories")
        def categories() -> dict[str, Any]:
            return api_success(domain.category_tree())

        @app.post("/api/v1/categories")
        def create_category(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            admin_id = _extract_user_id(authorization, payload.get("administrator_id"))
            return api_success(domain.serialize(domain.create_category(admin_id, payload["name"], payload.get("parent_id"))))

    if service_name in {"product-service", "gateway"}:

        @app.get("/api/v1/products")
        def products(
            q: str = "",
            category_id: str | None = None,
            seller_id: str | None = None,
            min_price: str | None = None,
            max_price: str | None = None,
            min_rating: str | None = None,
            in_stock: bool | None = None,
            page: int = 1,
            page_size: int = 20,
            sort: str = "name",
        ) -> dict[str, Any]:
            return api_success(domain.search_products(q, category_id, seller_id, min_price, max_price, min_rating, in_stock, page, page_size, sort))

        @app.get("/api/v1/products/{product_id}")
        def product(product_id: str) -> dict[str, Any]:
            domain._publish("product.viewed", {"product_id": product_id})
            return api_success(domain.serialize(domain._product(product_id)))

        @app.post("/api/v1/products")
        def create_product(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            actor = _extract_user_id(authorization, payload.get("actor_user_id"))
            product = domain.create_product(
                actor,
                payload["seller_id"],
                payload["category_id"],
                payload["name"],
                payload["description"],
                payload["price"],
                payload["sku"],
                payload["brand"],
                payload.get("images", []),
                payload.get("attributes", {}),
            )
            return api_success(domain.serialize(product))

        @app.put("/api/v1/products/{product_id}")
        def update_product(product_id: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            actor = _extract_user_id(authorization, payload.pop("actor_user_id", None))
            return api_success(domain.serialize(domain.update_product(actor, product_id, **payload)))

        @app.delete("/api/v1/products/{product_id}")
        def delete_product(product_id: str, payload: dict[str, Any] | None = None, authorization: str | None = Header(default=None)) -> dict[str, Any]:
            actor = _extract_user_id(authorization, (payload or {}).get("actor_user_id"))
            return api_success(domain.serialize(domain.update_product(actor, product_id, status="inactive")))

    if service_name in {"inventory-service", "gateway"}:

        @app.put("/api/v1/inventory/{product_id}")
        def set_inventory(product_id: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            actor = _extract_user_id(authorization, payload.get("actor_user_id"))
            return api_success(domain.serialize(domain.set_inventory(actor, product_id, int(payload["available"]))))

        @app.get("/api/v1/inventory/{product_id}")
        def get_inventory(product_id: str) -> dict[str, Any]:
            return api_success(domain.serialize(domain.inventory.get(product_id)))

    if service_name in {"search-service", "gateway"}:

        @app.get("/api/v1/search/products")
        def search(q: str = "", page: int = 1, page_size: int = 20) -> dict[str, Any]:
            return api_success(domain.search_products(query=q, page=page, page_size=page_size))

    if service_name in {"cart-service", "gateway"}:

        @app.get("/api/v1/cart")
        def get_cart(authorization: str | None = Header(default=None), customer_id: str | None = None) -> dict[str, Any]:
            return api_success(domain.serialize(domain.get_cart(_extract_user_id(authorization, customer_id))))

        @app.post("/api/v1/cart/items")
        def add_cart_item(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            customer_id = _extract_user_id(authorization, payload.get("customer_id"))
            return api_success(domain.serialize(domain.add_cart_item(customer_id, payload["product_id"], int(payload["quantity"]))))

        @app.put("/api/v1/cart/items/{item_id}")
        def update_cart_item(item_id: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            customer_id = _extract_user_id(authorization, payload.get("customer_id"))
            return api_success(domain.serialize(domain.update_cart_item(customer_id, item_id, int(payload["quantity"]))))

        @app.delete("/api/v1/cart/items/{item_id}")
        def delete_cart_item(item_id: str, payload: dict[str, Any] | None = None, authorization: str | None = Header(default=None)) -> dict[str, Any]:
            customer_id = _extract_user_id(authorization, (payload or {}).get("customer_id"))
            return api_success(domain.serialize(domain.update_cart_item(customer_id, item_id, 0)))

    if service_name in {"order-service", "payment-service", "shipping-service", "gateway"}:

        @app.post("/api/v1/orders")
        def create_order(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            customer_id = _extract_user_id(authorization, payload.get("customer_id"))
            return api_success(domain.checkout(customer_id, payload.get("payment_method", "test_success"), payload["idempotency_key"]))

        @app.get("/api/v1/orders")
        def orders(customer_id: str | None = None) -> dict[str, Any]:
            values = list(domain.orders.values())
            if customer_id:
                values = [order for order in values if order.customer_id == customer_id]
            return api_success(domain.serialize(values))

        @app.get("/api/v1/orders/{order_id}")
        def order(order_id: str) -> dict[str, Any]:
            return api_success(domain.serialize(domain._order(order_id)))

        @app.post("/api/v1/orders/{order_id}/cancel")
        def cancel_order(order_id: str, payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            customer_id = _extract_user_id(authorization, payload.get("customer_id"))
            return api_success(domain.serialize(domain.cancel_order(customer_id, order_id)))

        @app.post("/api/v1/payments")
        def payment(payload: dict[str, Any]) -> dict[str, Any]:
            return api_success(domain.serialize(domain.process_payment(payload["order_id"], payload["payment_method"], payload["idempotency_key"])))

        @app.get("/api/v1/payments/{payment_id}")
        def get_payment(payment_id: str) -> dict[str, Any]:
            return api_success(domain.serialize(domain._payment(payment_id)))

        @app.post("/api/v1/payments/{payment_id}/refund")
        def refund_payment(payment_id: str) -> dict[str, Any]:
            return api_success(domain.serialize(domain.refund_payment(payment_id)))

        @app.get("/api/v1/shipments")
        def shipments(order_id: str | None = None) -> dict[str, Any]:
            values = list(domain.shipments.values())
            if order_id:
                values = [shipment for shipment in values if shipment.order_id == order_id]
            return api_success(domain.serialize(values))

    if service_name in {"review-service", "gateway"}:

        @app.post("/api/v1/reviews")
        def review(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
            customer_id = _extract_user_id(authorization, payload.get("customer_id"))
            return api_success(domain.serialize(domain.create_review(customer_id, payload["product_id"], int(payload["rating"]), payload["text"])))

        @app.get("/api/v1/reviews")
        def reviews(product_id: str | None = None) -> dict[str, Any]:
            values = list(domain.reviews.values())
            if product_id:
                values = [review for review in values if review.product_id == product_id]
            return api_success(domain.serialize(values))

    if service_name in {"recommendation-service", "gateway"}:

        @app.get("/api/v1/recommendations")
        def recommendations(customer_id: str, limit: int = 8) -> dict[str, Any]:
            return api_success(domain.recommend_products(customer_id, limit))

    if service_name in {"notification-service", "gateway"}:

        @app.get("/api/v1/notifications")
        def notifications(user_id: str) -> dict[str, Any]:
            return api_success(domain.notifications.get(user_id, []))

    if service_name in {"analytics-service", "gateway"}:

        @app.get("/api/v1/analytics/summary")
        def analytics_summary() -> dict[str, Any]:
            return api_success(domain.analytics_summary())

        @app.get("/api/v1/analytics/events")
        def analytics_events() -> dict[str, Any]:
            return api_success(domain.analytics_events)


def _status_for(code: str) -> int:
    if code in {"AUTHENTICATION_REQUIRED", "INVALID_CREDENTIALS", "INVALID_REFRESH_TOKEN"}:
        return 401
    if code == "AUTHORIZATION_FAILED":
        return 403
    if code.endswith("_NOT_FOUND"):
        return 404
    if code in {"EMAIL_ALREADY_REGISTERED", "INSUFFICIENT_INVENTORY", "DUPLICATE_PAYMENT"}:
        return 409
    return 400
