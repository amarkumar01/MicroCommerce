from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared" / "python"))

from microcommerce.domain import MarketplaceDomain, seed_marketplace


def main() -> None:
    domain = MarketplaceDomain()
    seed = seed_marketplace(domain)
    print(json.dumps(seed, indent=2))


if __name__ == "__main__":
    main()
