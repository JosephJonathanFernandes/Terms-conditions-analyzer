---
name: analysis-feature
description: Add or change a ClauseClear analysis feature end to end — Pydantic schema, deterministic service, FastAPI router, frontend API method and types, page or panel, tests, and docs. Use when adding an endpoint, a Decision Brief section, a results view, or a new export.
---

# Analysis feature slice

ClauseClear ships features as vertical slices. Follow the order below; each step names the existing file pattern to copy.

## 1. Decide where the logic belongs

- Pure computation (detection, scoring, patterns, lens, receipts, comparison) goes in a new module in `backend/app/services/` with no FastAPI imports.
- Orchestration that reads or writes rows goes in a service function that takes `db: Session` and `owner_id`, mirroring `watch_service.py` and `share_service.py`.
- Read `docs/architecture.md` before touching ingestion → analysis → brief.

## 2. Backend

1. `backend/app/schemas/<area>.py`: request/response models. Reuse existing clause/analysis models instead of duplicating fields.
2. `backend/app/services/<name>_service.py`: a deterministic function with a docstring stating inputs, outputs, and why the result is reproducible. Sort collections before returning so output is stable.
3. `backend/app/api/<area>.py`: `router = APIRouter()`; path like `@router.get("/analysis/{analysis_id}/<thing>")`; `db: Session = Depends(get_db)`; `current_user: User = Depends(get_current_user)` for owner-only data, `get_optional_user` for anonymous-friendly reads. Missing row → 404, wrong owner → 403.
4. Register in `backend/app/main.py`: `app.include_router(<area>.router, prefix="/api")` (auth and health have no prefix).
5. A missing row and a wrong owner both return 404 (only `get_current_admin_user` returns 403). New table or column? Stop and use the `db-migration` skill.

## 3. Frontend

1. `frontend/src/types/index.ts`: add interfaces next to their relatives.
2. `frontend/src/services/api.ts`: add a method on the exported `api` object using `request<T>(...)`. Never call `fetch` from a component.
3. New page → `frontend/src/pages/<Name>.tsx`, lazy-imported in `frontend/src/App.tsx` with a `<Route>`; new panel → `frontend/src/components/brief/` or `components/ui/`.
4. Use `@tanstack/react-query` for server state, existing `components/ui/*` primitives, sonner via `components/ui/toast.tsx`, and `categoryLabel` / `riskColor` from `utils/format.ts`.
5. Handle loading, empty, error, and signed-out states explicitly.

## 4. Tests

- Backend: `backend/tests/test_<area>.py`; use the `client`, `clean_db`, `db_session` fixtures; cover success, validation failure, missing row, and wrong-owner access.
- Frontend: `frontend/src/components/__tests__/<name>.test.tsx`; mock `@/services/api` and `sonner`.
- E2E only when the feature spans pages: `frontend/e2e/tests/<name>.spec.ts`.

## 5. Docs and verification

- Add new endpoints to `docs/api.md` and user-visible behavior to `docs/user-guide.md`.
- Run the `release-verify` skill before reporting done; it owns test counts, the README badge, the roadmap, and the verification commands.
