#!/usr/bin/env bash
set -euo pipefail

ROOT="$(pwd)"
export PYTHONPATH="$ROOT/shared/python"
UVICORN="$ROOT/.venv/bin/uvicorn"

if [ ! -x "$UVICORN" ]; then
  echo "Missing $UVICORN. Run scripts/setup_local.sh first."
  exit 1
fi

mkdir -p .runtime

check_service() {
  local name="$1"
  local directory="$2"
  local port="$3"
  local log_file=".runtime/check-$name.log"

  (cd "$directory" && "$UVICORN" app.main:app --host 127.0.0.1 --port "$port") > "$log_file" 2>&1 &
  local pid="$!"

  for _ in 1 2 3 4 5; do
    if curl -fsS "http://127.0.0.1:${port}/health" >/dev/null 2>&1; then
      echo "$name:$port ok"
      kill "$pid" >/dev/null 2>&1 || true
      wait "$pid" >/dev/null 2>&1 || true
      return 0
    fi
    sleep 0.5
  done

  echo "$name:$port failed"
  sed -n '1,80p' "$log_file"
  kill "$pid" >/dev/null 2>&1 || true
  wait "$pid" >/dev/null 2>&1 || true
  return 1
}

check_service gateway gateway 8000
check_service auth-service services/auth-service 8001
check_service user-service services/user-service 8002
check_service product-service services/product-service 8003
check_service category-service services/category-service 8004
check_service inventory-service services/inventory-service 8005
check_service search-service services/search-service 8006
check_service cart-service services/cart-service 8007
check_service order-service services/order-service 8008
check_service payment-service services/payment-service 8009
check_service shipping-service services/shipping-service 8010
check_service review-service services/review-service 8011
check_service recommendation-service services/recommendation-service 8012
check_service notification-service services/notification-service 8013
check_service seller-service services/seller-service 8014
check_service analytics-service services/analytics-service 8015
