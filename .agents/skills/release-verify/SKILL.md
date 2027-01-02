---
name: release-verify
description: Run ClauseClear's full verification suite in order (backend pytest, frontend Vitest, TypeScript, oxlint, build, Chromium Playwright), then sync test counts and docs before committing. Use before any commit or push, or when asked whether the repo is green.
---

# Release verification

Run every step from the stated directory and record the real result. If a step fails, stop and report the failure; do not fix unrelated code without asking.

## 1. Backend

```powershell
cd backend
python -m pytest tests/ -q
```

Expected baseline: 149 passed.

## 2. Frontend static checks

```powershell
cd frontend
npm test
npx tsc --noEmit
npm run lint
npm run build
```

Expected baseline: 37 passed, 0 lint errors.

## 3. End-to-end

```powershell
cd frontend
npm run test:e2e -- --project=chromium
```

Expected baseline: 8 passed. Playwright starts the backend on `127.0.0.1:8000` and the frontend on `localhost:5173`; stop stray servers first if a port is busy. Under load, add `--workers=2`.

CI note: `.github/workflows/ci.yml` runs pytest + extension packaging check, frontend `npx tsc --noEmit` + `npm test` + `npm run lint` + `npm run build`, and Chromium E2E. It does not run Alembic, so run migration checks locally when the schema changes.

## 4. Docs sync

- `README.md` badge: `tests-<backend+frontend>-green` and the alt-text counts.
- `docs/testing.md`: backend and frontend counts; add or remove rows in the test-file table when files change.
- `docs/development-roadmap.md`: phase status and the count line.
- `docs/api.md` and `docs/user-guide.md` when behavior changed.

## 5. Report

Return a table of step, command, result, and count, then `git status --short` and a proposed commit message in the repo's style, for example `feat: Phase 15 <summary>` or `fix: <summary>`.

## Windows notes

- If npm output is swallowed by PowerShell, use `cmd /c "npm ... 2>&1"` as noted in `AGENTS.md`.
- If Chromium launch flakes, rerun once with `--workers=2` before declaring failure.
