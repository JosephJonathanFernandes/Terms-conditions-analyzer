---
name: clause-taxonomy
description: Add or adjust ClauseClear's deterministic legal taxonomy — a clause category, base risk level, escalation keyword, compound risk pattern, or priority-lens weight — and keep every consumer and test in sync. Use when detection misses a clause type or a risk judgment needs tuning.
---

# Clause taxonomy change

The taxonomy is deliberately spread across deterministic modules. Change them together or results drift.

## Touch points

| Concern | File |
|---|---|
| Category detection patterns | `backend/app/services/clause_detection.py` → `CLAUSE_PATTERNS` |
| Base risk and rationale | `backend/app/services/risk_engine.py` → `BASE_RISK` |
| Escalation keywords | `backend/app/services/risk_engine.py` → `ESCALATE_KEYWORDS` |
| Display labels, compound patterns | `backend/app/services/pattern_service.py` → `CATEGORY_LABELS`, `PATTERNS` |
| Brief weights, severity, grade | `backend/app/services/brief_service.py` → `CATEGORY_META`, `CATEGORY_WEIGHT`, `SEVERITY` |
| Priority lens groups | `backend/app/services/lens_service.py` → `PRIORITY_GROUPS` |
| UI label fallback | `frontend/src/utils/format.ts` → `categoryLabel` |

## Procedure

1. Add the category key in `snake_case` and use the identical key everywhere.
2. Patterns: regex plus weight (3 = explicit statement, 2 = strong signal, 1 = weak signal). Prefer precise phrases; broad words create false positives.
3. Risk: pick LOW / MEDIUM / HIGH / CRITICAL, write a one-sentence plain-language rationale, and add escalation keywords only when they genuinely worsen the term.
4. Compound patterns: fire only when every category group has a match; cite the triggering clause IDs; state severity, why it matters, and one concrete action.
5. Lens: assign the category to the priority group(s) where a real person would care.
6. Tests:
   - `backend/tests/test_clause_detection.py` — positive and negative text
   - `backend/tests/test_risk_engine.py` — base level and escalation
   - `backend/tests/test_patterns.py` — pattern fires only with all groups
   - `backend/tests/test_lens.py` — group membership and score movement
7. If the category count changes, update "21" in `README.md`, `docs/architecture.md`, `docs/user-guide.md`, and the `docs/testing.md` table.

## Invariants

- Same input → same categories, order, and scores. Each paragraph maps to one category: the highest total pattern weight wins, and ties go to whichever category appears first in `CLAUSE_PATTERNS`. Do not reorder that list unless you intend to change tie-breaks.
- An LLM never adds, removes, or re-weights a category at runtime.
- Every risk level has a rationale and at least one quoted clause behind it.
