# Contributing to ClauseClear

Thanks for helping make Terms & Conditions more understandable. This guide covers local setup and the checks every change must pass. For agent/contributor working rules, see `AGENTS.md`; for test details, see `docs/testing.md`.

## Setup

```powershell
# Windows: install.bat    macOS/Linux: ./install.sh
# or manually:
cd backend;  python -m pip install -r requirements.txt;  Copy-Item .env.example .env
cd ../frontend; npm install;  Copy-Item .env.example .env
```

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env` before first run. Never commit `.env` files, tokens, or `*.db` files.

## Run locally

```powershell
# Backend (cd backend)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend (cd frontend)
npm run dev
```

Open http://localhost:5173; the backend health check is at http://127.0.0.1:8000/health.

## Workflow

1. Fork and create a branch: `git checkout -b feature/your-feature` (or `fix/...`).
2. Make one focused change. ClauseClear is built one phase at a time; keep PRs scoped.
3. Add or update tests for new behavior (tests never touch the network).
4. Run the full verification suite (below) and sync docs/test counts.
5. Commit in the repo style, e.g. `feat: Phase 15 <summary>` or `fix: <summary>`, and open a Pull Request.

## Verification (must pass before requesting review)

Run from the named directories (the `release-verify` skill owns the canonical order and expected counts):

```powershell
cd backend;  python -m pytest tests/ -q
cd frontend; npm test; npx tsc --noEmit; npm run lint; npm run build
npm run test:e2e -- --project=chromium
git diff --check
```

CI (`.github/workflows/ci.yml`) runs the backend tests, frontend typecheck/tests/lint/build, the extension packaging check, and Chromium E2E.

## Ground rules

- Detection, risk, compound patterns, the Decision Brief, the priority lens, and comparison are **deterministic** functions of stored evidence: no LLM, randomness, or wall clock in scoring. An LLM may only improve wording.
- Every finding cites the clause IDs and quotes it came from. Never invent a clause, deadline, amount, company, or contact detail; report missing evidence as missing.
- User-owned rows are scoped by `owner_id` (report preferences by `user_id`); a missing row and another user's row both return 404.
- Reuse the `app/security/` helpers (SSRF, files, HTML); never bypass them.
- Schema changes need an Alembic migration (see the `db-migration` skill) and registration in `app/models/__init__.py`, `alembic/env.py`, and `tests/conftest.py`.
- Avoid unnecessary abstractions and dependencies, and never require a paid service. Support CPU-only local development.
- Update docs (`docs/api.md`, `docs/user-guide.md`, `docs/testing.md`, roadmap, README counts) whenever behavior, endpoints, or test counts change.

## Reporting bugs and suggesting features

Use the issue templates. For security vulnerabilities, follow `SECURITY.md` — do not open a public issue.
