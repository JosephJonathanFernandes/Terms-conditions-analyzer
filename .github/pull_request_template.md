## Summary

<!-- What does this PR change, and why? One focused change per PR, please. -->

## Verification

<!-- Paste the actual results (counts/exit status), don't just claim success -->

- [ ] `cd backend && python -m pytest tests/ -q` — result:
- [ ] `cd frontend && npm test && npx tsc --noEmit && npm run lint && npm run build` — result:
- [ ] `npm run test:e2e -- --project=chromium` (page-spanning UI) — result:
- [ ] `git diff --check` clean

## Checklist

- [ ] Tests added/updated for new behavior (no network in tests)
- [ ] Deterministic analysis unchanged, or deliberately changed with tests/docs
- [ ] Owner scoping preserved (missing/other-user rows return 404)
- [ ] Schema changes include an Alembic migration + model registration
- [ ] Docs updated (`docs/api.md`, `docs/user-guide.md`, `docs/testing.md`, roadmap, README counts) and test counts synced
- [ ] No secrets, `.env` files, tokens, or `*.db` files committed
