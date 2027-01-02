# ClauseClear — agent guide

ClauseClear helps people understand Terms & Conditions: extract text (URL, PDF, DOCX, TXT, paste), detect 21 legal clause categories deterministically, score risk, and build a Decision Brief with cited evidence, actions, and exportable letters.

**Read `docs/architecture.md` before changing the ingestion → analysis → brief pipeline.** Guiding rule: deterministic detection and evidence extraction first; an LLM may only improve wording, never decide a result.

## Layout

| Path | What lives there |
|---|---|
| `backend/app/api/` | FastAPI routers (one per feature) + `deps.py` auth dependencies |
| `backend/app/services/` | Deterministic engine: detection, risk, brief, patterns, lens, receipts, comparison, watch, shares, extraction |
| `backend/app/models/`, `backend/app/schemas/` | SQLAlchemy models / Pydantic schemas |
| `backend/app/security/` | SSRF, file validation, HTML sanitization |
| `backend/alembic/versions/` | Migrations; `backend/alembic/env.py` imports every model |
| `backend/scripts/` | `watch_sweep.py`, `retention_sweep.py` CLIs |
| `backend/tests/` | pytest suite; fixtures in `conftest.py` |
| `frontend/src/` | React 19 + Vite + TypeScript: pages, components, `services/api.ts`, `types/index.ts` |
| `frontend/e2e/` | Playwright specs and config (starts both servers) |
| `extension/` | Manifest V3 Chrome/Edge extension (no build step) |
| `docs/` | api, architecture, deployment, testing, user-guide, roadmap, threat-model |
| `.github/` | CI workflow, issue/PR templates, Dependabot |

## Commands

Run from the named directory. On Windows use PowerShell; if npm output is swallowed, use `cmd /c "npm ... 2>&1"`. Do not invent commands: if a command is not here, in `docs/testing.md`, or in a skill, ask first.

```powershell
# Backend (cd backend)
python -m pytest tests/ -q                 # 149 tests
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
python -m alembic upgrade head
python -m alembic revision --autogenerate -m "add x"
python -m scripts.watch_sweep --force
python -m scripts.retention_sweep --dry-run

# Frontend (cd frontend)
npm run dev
npm test                                   # Vitest, 37 tests
npx tsc --noEmit
npm run lint                               # oxlint
npm run build
npm run test:e2e -- --project=chromium     # Playwright, 8 tests
```

Setup: `install.bat` (Windows) or `./install.sh` (macOS/Linux).
CI (`.github/workflows/ci.yml`) runs backend pytest + extension packaging check, frontend `npx tsc --noEmit` + `npm test` + `npm run lint` + `npm run build`, and Chromium E2E. Alembic checks are local-only.

## Non-negotiables

- Detection, risk, compound patterns, the Decision Brief, priority lens, and comparison are deterministic functions of stored evidence: no LLM, randomness, or wall clock in scoring. Receipts add only `issued_at` and an HMAC signature.
- Every finding cites the clause IDs and quotes it came from. Never invent a clause, deadline, amount, company, or contact detail; report missing evidence as missing.
- User-owned rows (documents, analyses, shares, watches) are scoped by `owner_id`; report preferences are scoped by `user_id`. Missing or other users' owner-scoped rows return 404 (403 is admin-only).
- Tests never touch the network. Secrets come from `backend/.env` and `frontend/.env` (see `.env.example` files); never commit `.env`, tokens, or `*.db`.
- Reuse the `app/security/` helpers (SSRF, files, HTML); never bypass them.

## Scoped rules — read the matching file before editing

| You are editing | Read |
|---|---|
| `backend/**/*.py` | `.agents/rules/backend-python.md` |
| `frontend/src/**/*.ts(x)` | `.agents/rules/frontend-react.md` |
| tests (`backend/tests`, `__tests__`, `e2e`) | `.agents/rules/tests.md` |
| `extension/**` | `.agents/rules/extension.md` |

## Skills (load with the `skill` tool or `@skill-id`)

| Skill | Use when |
|---|---|
| `analysis-feature` | adding or changing an analysis endpoint or results UI end to end |
| `db-migration` | any model or schema change that needs Alembic |
| `clause-taxonomy` | adding a clause category, risk rule, compound pattern, or lens weight |
| `release-verify` | before committing, or when asked whether the repo is green |

## Definition of done

Run the `release-verify` skill before reporting done; it owns the command order, baselines, docs and test-count sync, and report format. New behavior needs a test; page-spanning UI needs a Playwright check. Never claim a suite passed without running it.
