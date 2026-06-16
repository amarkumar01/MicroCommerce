import sys
from pathlib import Path

for parent in Path(__file__).resolve().parents:
    shared = parent / "shared" / "python"
    if shared.exists():
        sys.path.insert(0, str(shared))
        break

from microcommerce.service_factory import create_service_app

app = create_service_app("recommendation-service")
