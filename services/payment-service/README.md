# Payment Service

Owns simulated payments, idempotency keys, payment records and refunds.

Run locally:

```bash
PYTHONPATH=../../shared/python uvicorn app.main:app --reload --port 8009
```
