# Search Service

Owns product search and filtering. The local implementation uses in-memory indexed product data with the same API shape expected from a future PostgreSQL full-text or OpenSearch adapter.

Run locally:

```bash
PYTHONPATH=../../shared/python uvicorn app.main:app --reload --port 8006
```
