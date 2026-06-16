# API Gateway

Single local entry point for frontend clients. It exposes the same API surface as the services, validates bearer tokens where required and returns the shared response envelope.

Run locally:

```bash
PYTHONPATH=../shared/python uvicorn app.main:app --reload --port 8000
```
