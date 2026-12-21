---
description: Runs ClauseClear's full verification suite and reports pass or fail per step
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: allow
---

Follow `.agents/skills/release-verify/SKILL.md` in order: backend pytest, frontend Vitest, `npx tsc --noEmit`, `npm run lint`, `npm run build`, then Chromium Playwright.

Do not edit files or install packages. Stop at the first failure, quote the failing line, and finish with a step / command / result / count table plus `git status --short`.
