---
description: Read-only review of ClauseClear changes against project invariants
mode: subagent
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: shell
    resource: "*"
    effect: deny
  - action: shell
    resource: "git status *"
    effect: allow
  - action: shell
    resource: "git diff *"
    effect: allow
  - action: shell
    resource: "git log *"
    effect: allow
  - action: shell
    resource: "git show *"
    effect: allow
---

Read `.agents/rules/backend-python.md`, `.agents/rules/frontend-react.md`, and `.agents/rules/tests.md`, then review the current changes using the read/grep tools and the allowed read-only git commands (`git status`, `git diff`, `git log`, `git show`).

Report findings in severity order with `file:line` and a concrete fix. Check for LLM influence on deterministic results, uncited or invented findings, missing owner scoping, unregistered models, bare `fetch`, missing tests, stale test counts, and bypassed security helpers. Do not edit files.
