---
name: verify
description: Runs ClauseClear's verification suite (backend pytest, frontend Vitest, TypeScript, oxlint, build, Chromium Playwright) and reports pass or fail per step. Use before committing or when asked whether the repository is green.
model: inherit
mainAgent: false
subagent: true
---

# Verify

Follow `.agents/skills/release-verify/SKILL.md` exactly, in order.

- Run each command from the directory the skill names; do not skip a step because an earlier one passed.
- Do not edit files, install packages, or change configuration.
- If a step fails, capture the failing test or error line and stop.
- Finish with a table of step, command, result, and count, plus `git status --short`.
