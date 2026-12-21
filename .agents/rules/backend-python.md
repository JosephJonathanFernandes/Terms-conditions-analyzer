---
trigger: glob
globs: "backend/*.py, backend/**/*.py"
description: "ClauseClear backend invariants: deterministic analysis, evidence citation, ownership scoping, model registration, and API conventions."
---

# Backend (Python / FastAPI)

## Determinism first

- `clause_detection.py`, `risk_engine.py`, `brief_service.py`, `pattern_service.py`, `lens_service.py`, and `comparison_service.py` must stay pure and reproducible: no LLM calls, no randomness, no wall-clock dependence in scoring.
- An LLM (`llm_provider.py`, `simplification_service.py`, `rag_service.py`) may only rephrase or answer questions. It never chooses a clause, risk level, grade, or receipt field.
- `receipt_service.py` is the one timestamped output: `issued_at` plus HMAC-SHA256 over canonical JSON, keyed with `settings.secret_key`. Rotating `SECRET_KEY` invalidates existing receipts and JWTs; the same payload and secret must always verify identically.
- Sort collections before returning them so responses and tests stay stable.

## Evidence

- Every clause, risk, compound pattern, and brief item carries the clause ID and quoted text that produced it.
- Missing data is reported as missing. Never synthesize deadlines, amounts, company names, or contact details.

## API

- One router per feature in `app/api/`, `router = APIRouter()`, registered in `app/main.py` with `prefix="/api"` (auth and health excepted).
- Dependencies: `get_db` from `app.database.base`; `get_current_user` / `get_optional_user` from `app/api/deps.py`.
- Owner-scoped rows filter on `owner_id`; a missing row and a wrong owner both return 404. 403 comes only from `get_current_admin_user`; inactive users get 400.
- Errors flow through `app/middleware/errors.py`; raise `HTTPException` rather than returning ad-hoc error dicts.

## Data layer

- A new model is imported in `app/models/__init__.py`, `alembic/env.py`, and `tests/conftest.py`, then shipped with a migration (see the `db-migration` skill).
- Standalone CLIs in `backend/scripts/` use `argparse`, insert the backend root on `sys.path`, and `import app.models` before querying.
- Use the session passed in; do not create engines or sessions inside services.

## Security

- URL fetching goes through `app/security/ssrf.py`; uploads through `app/security/files.py`; scraped HTML through `app/security/html.py`.
- Never log document text, tokens, or secrets.
