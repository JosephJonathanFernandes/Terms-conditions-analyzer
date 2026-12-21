---
trigger: glob
globs: "backend/tests/*.py, backend/tests/**/*.py, frontend/src/components/__tests__/*.tsx, frontend/src/components/__tests__/**/*.tsx, frontend/src/tests/*.ts, frontend/e2e/tests/*.ts, frontend/e2e/tests/**/*.ts"
description: "ClauseClear test conventions: fixtures, database isolation, no network calls, deterministic assertions, and accurate documented counts."
---

# Tests

## Backend (pytest)

- Use `client` for API calls, `clean_db` whenever a test writes rows, and `db_session` for direct queries.
- Arrange–Act–Assert, one behavior per test, plain-English names.
- No network. Monkeypatch `app.services.extraction_service.extract_url` and `app.services.watch_service.validate_url`.
- Authenticated features: register via `/auth/register`, log in via `/auth/login`, and pass the bearer token.
- Assert on deterministic fields (IDs, levels, counts, ordering), never on LLM wording.
- Rate limits are raised in `conftest.py`; do not lower them per test.

## Frontend (Vitest + RTL)

- Component tests go in `src/components/__tests__/`, utility tests in `src/tests/`.
- Vitest only collects `src/tests/**/*.test.ts(x)` and `src/components/__tests__/**/*.test.ts(x)` (see `vitest.config.ts`); a test placed anywhere else will not run.
- Mock `@/services/api` and `sonner`; render with the providers the component needs.
- Query by role or label, not by CSS class.

## E2E (Playwright)

- Specs go in `frontend/e2e/tests/`; the config boots the backend on `:8000` and the frontend on `:5173`.
- Default local run: `npm run test:e2e -- --project=chromium`.
- Keep specs independent; no shared mutable state between tests.

## Counts

Test-count, badge, and roadmap sync is owned by the `release-verify` skill.
