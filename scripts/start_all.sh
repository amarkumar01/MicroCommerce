#!/usr/bin/env bash
set -euo pipefail

ROOT="$(pwd)"
export PYTHONPATH="$ROOT/shared/python"
mkdir -p .runtime
UVICORN="$ROOT/.venv/bin/uvicorn"

if [ ! -x "$UVICORN" ]; then
  UVICORN="uvicorn"
fi

start_service() {
  local name="$1"
  local directory="$2"
  local port="$3"
  (cd "$directory" && "$UVICORN" app.main:app --host 127.0.0.1 --port "$port") > ".runtime/$name.log" 2>&1 &
  echo "$!" > ".runtime/$name.pid"
  echo "started $name on $port"
}

start_service gateway gateway 8000
start_service auth-service services/auth-service 8001
start_service user-service services/user-service 8002
start_service product-service services/product-service 8003
start_service category-service services/category-service 8004
start_service inventory-service services/inventory-service 8005
start_service search-service services/search-service 8006
start_service cart-service services/cart-service 8007
start_service order-service services/order-service 8008
start_service payment-service services/payment-service 8009
start_service shipping-service services/shipping-service 8010
start_service review-service services/review-service 8011
start_service recommendation-service services/recommendation-service 8012
start_service notification-service services/notification-service 8013
start_service seller-service services/seller-service 8014
start_service analytics-service services/analytics-service 8015
