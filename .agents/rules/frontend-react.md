---
trigger: glob
globs: "frontend/src/*.ts, frontend/src/*.tsx, frontend/src/**/*.ts, frontend/src/**/*.tsx"
description: "ClauseClear frontend conventions: single API client, typed responses, React Query server state, shared UI primitives, and lazy route pages."
---

# Frontend (React 19 + Vite + TypeScript)

## Data access

- All HTTP goes through `src/services/api.ts`. Add methods to the exported `api` object using `request<T>()`; never call `fetch` from a component or page.
- Types live in `src/types/index.ts` and mirror backend schemas. No `any` for API payloads.
- Server state uses `@tanstack/react-query`; local UI state uses `useState`. Invalidate the relevant query key after a mutation.

## Structure

- Pages live in `src/pages/<Name>.tsx` and are lazy-loaded in `src/App.tsx` with a `<Route>`; components are grouped by area (`components/brief`, `components/ui`, `components/charts`, `components/layout`).
- Reuse `components/ui/*` (button, card, dialog, input, badge, skeleton, dropzone) and Tailwind classes; do not add a second design system.
- Formatting helpers come from `src/utils/format.ts` (`categoryLabel`, `riskColor`, `formatDate`, `formatFileSize`); do not re-implement them.
- Toasts go through `components/ui/toast.tsx` (sonner). Icons come from `lucide-react`.
- Use the `@/` import alias, not long relative chains.

## Behavior

- Every data view handles loading, empty, error, and signed-out states.
- Read-only and shared views never expose owner actions.
- Preserve the extension deep-link contract: `/?url=<encoded>&autostart=1` selects URL mode and starts analysis.
- Accessibility: labelled controls, keyboard-reachable dialogs, visible focus.

## Tests

Follow `.agents/rules/tests.md`; mock `@/services/api` and `sonner`.
