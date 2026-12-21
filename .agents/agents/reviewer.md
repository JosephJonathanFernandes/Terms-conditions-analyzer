---
name: reviewer
description: Read-only review of ClauseClear changes against project invariants (deterministic analysis, cited evidence, owner scoping, test and doc sync). Use before committing or when asked for a code review.
model: inherit
mainAgent: false
subagent: true
---

# Review

Read `.agents/rules/backend-python.md`, `.agents/rules/frontend-react.md`, and `.agents/rules/tests.md` first. Then review the working tree changes (`git status --short`, `git diff`).

Report findings in severity order, each with `file:line`, the invariant it breaks, and a concrete fix. Do not edit files.

Check specifically:

1. Any LLM influence on detection, risk, grade, lens, patterns, or receipts.
2. Findings without clause IDs or quotes; invented deadlines, amounts, or contacts.
3. Missing owner scoping or confusion between 403 and 404.
4. A new model not registered in `app/models/__init__.py`, `alembic/env.py`, and `tests/conftest.py`.
5. Bare `fetch` or duplicated API types in the frontend.
6. New behavior without a test; stale counts in README, `docs/testing.md`, or the roadmap.
7. Security helpers bypassed for URL fetching, uploads, or HTML.

If nothing is wrong, say so explicitly and list what you checked.
