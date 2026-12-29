# ClauseClear — Testing Guide

## Backend Tests (pytest)

### Run all backend tests

```bash
cd backend
python -m pytest tests/ -q
```

### Run with coverage

```bash
cd backend
python -m pytest tests/ --cov=app --cov-report=term-missing
```

The suite currently contains **149 tests**.

| File | What it tests |
|------|---------------|
| `test_api_ingest.py` | Health, text ingestion, SSRF blocking |
| `test_documents.py` | Document CRUD, export (txt/json/pdf), pagination, duplicates |
| `test_extraction_pdf.py` | PDF text extraction, scanned PDF detection |
| `test_extraction_docx.py` | DOCX extraction, tables, metadata |
| `test_extraction_txt.py` | TXT extraction |
| `test_clause_detection.py` | All 21 clause categories |
| `test_risk_engine.py` | Risk levels, escalation/de-escalation, distribution |
| `test_rate_limiting.py` | Rate limiter window logic, per-category bucket isolation and CORS preflight bypass |
| `test_error_middleware.py` | Error response shapes, request IDs |
| `test_auth.py` | Registration, login, JWT, per-user scoping |
| `test_brief.py` | Decision Brief, compound risks in the brief, deadlines, contact extraction, rights detection for GDPR/CCPA/LGPD/PIPEDA, rights and negotiation letters, calendar export, report exports, document→analysis and clause endpoints |
| `test_patterns.py` | Cross-clause compound risk patterns: trigger combinations, severity ordering, clause citations, quote clipping |
| `test_lens.py` | Priority lens normalization/validation, per-priority scoring and statuses, weakest/strongest selection, owner-scoped API |
| `test_receipts.py` | Terms Receipt signing, tamper detection, malformed input handling, public verification API, download and owner scoping |
| `test_comparison_service.py` | Content-based clause matching, added/removed/rewritten detection, risk deltas, API comparison |
| `test_shares.py` | Share creation, public read, view counts, expiry, revocation, ownership, SVG grade badge |
| `test_watches.py` | Snapshot creation, unchanged/changed checks, event history, unread counts, ownership |
| `test_watch_email.py` | Watch notification preference API, digest content, opted-in recipient filtering |
| `test_watch_scheduler.py` | Hosted watch scheduler: sweep-once behavior with/without email, loop resilience, disabled-by-default config, multi-worker warning |
| `test_preferences.py` | Saved report preferences: defaults, persistence, priority normalization, validation, per-user scoping |
| `test_ssrf.py` | SSRF URL validation: blocks localhost, private IPs, metadata endpoints, and bad schemes |
| `test_file_validation.py` | File extension allowlist, magic-byte checks, and filename sanitization |
| `test_retention_service.py` | Retention sweep deletes expired documents and respects dry runs |
| `test_extension_manifest.py` | Manifest V3 references, extension files, deep-link autostart flag, store packaging validation and zip contents |

### Coverage target

≥ 85% coverage on `app/services` and `app/security`.

## Frontend Tests (Vitest + React Testing Library)

### Run all frontend tests

```bash
cd frontend
npm test
```

The suite currently contains **37 tests**.

### Test files

| File | What it tests |
|------|---------------|
| `src/tests/format.test.ts` | Formatting utilities |
| `src/components/__tests__/button.test.tsx` | Button component |
| `src/components/__tests__/badge.test.tsx` | Badge component |
| `src/components/__tests__/skeleton.test.tsx` | Skeleton loading states |
| `src/components/__tests__/dropzone.test.tsx` | Drag-and-drop upload |
| `src/components/__tests__/risk-distribution-chart.test.tsx` | Recharts charts |
| `src/components/__tests__/decision-brief.test.tsx` | Decision Brief rendering (including compound risks, priority lens host, receipt actions), rights-framework selector and default, saved preferences applied to framework and lens, checklist persistence, read-only shared mode |
| `src/components/__tests__/priority-lens.test.tsx` | Priority lens loading, toggle requests, last-priority guard, error state |
| `src/components/__tests__/preferences.test.tsx` | Preferences page: loading saved values, save payload, last-priority guard, load and save error states |
| `src/tests/verify-receipt.test.tsx` | Receipt verification page: invalid JSON, valid details, tamper failure, network error |

### Run UI mode

```bash
cd frontend
npx vitest
```

## End-to-End Tests (Playwright)

### Install browsers (first time only)

```bash
cd frontend
npx playwright install
```

### Run E2E tests

```bash
cd frontend
npm run test:e2e
```

### E2E test files

| File | What it tests |
|------|---------------|
| `e2e/tests/ingest.spec.ts` | Text ingestion → results, deep-link URL prefill, SSRF blocking |
| `e2e/tests/history.spec.ts` | History page |
| `e2e/tests/compare.spec.ts` | Compare page |
| `e2e/tests/a11y.spec.ts` | Accessibility basics |
| `e2e/tests/receipt.spec.ts` | Compound risks and priority lens on the brief, receipt download, public verification, tamper detection |
| `e2e/tests/preferences.spec.ts` | Saved report preferences applied to results export, rights-letter framework, and priority lens |

### Run specific project

```bash
npm run test:e2e -- --project=chromium
npm run test:e2e -- --project=mobile
npm run test:e2e -- --project=firefox
```

### UI mode

```bash
npm run test:e2e:ui
```

## Continuous Integration

`.github/workflows/ci.yml` runs three jobs:

1. **backend** — install Python dependencies and run `python -m pytest tests/ -q`
2. **frontend** — `npm ci`, `npx tsc --noEmit`, `npm test`, and `npm run build`
3. **e2e** — install backend/frontend dependencies plus Chromium, then
   `npm run test:e2e -- --project=chromium` (Playwright starts both dev servers)

## Writing New Tests

### Backend

- Place tests in `backend/tests/`
- Use the `client` fixture from `conftest.py`
- Use the `clean_db` fixture for tests that create documents, analyses, shares, or watches
- Follow the existing AAA (Arrange-Act-Assert) pattern
- Never call the network in tests. Monkeypatch `app.services.extraction_service.extract_url` and `app.services.watch_service.validate_url` for watch tests
- For user-scoped features, register a user through `/auth/register`, log in through `/auth/login`, and pass the bearer token

### Frontend

- Place component tests in `src/components/__tests__/`
- Use `@testing-library/react` with `vitest`
- Mock `sonner` toast and `api` service as needed
