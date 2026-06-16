#!/usr/bin/env bash
set -euo pipefail

python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements/backend.txt

echo "Backend environment ready. Install frontend packages from frontend/customer-app and frontend/admin-seller-app with npm install."
