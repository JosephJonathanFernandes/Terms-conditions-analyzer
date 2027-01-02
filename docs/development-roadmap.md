# ClauseClear — Development Roadmap

## Phase 1: Project Setup — Complete
- Initialize backend (FastAPI, SQLAlchemy, SQLite) and frontend (React, Vite, TypeScript, Tailwind)
- Configure `.env.example`, `requirements.txt`, `package.json`
- Base SQLAlchemy models + session management
- Landing page with input method selection (URL / upload / paste text)
- API health check `GET /api/health`
- Verify: uvicorn runs backend, vite runs frontend, health check returns 200

## Phase 2: Ingestion — Complete
- PDF extraction (PyMuPDF), DOCX (python-docx), TXT
- Website extraction (Trafilatura + BeautifulSoup), fallback
- URL validation, SSRF guards, redirect/DNS checks, timeouts, size limits
- robots.txt respect, legal-page discovery
- File validation, size limits, filename sanitization, duplicate text removal, metadata extraction
- **OCR fallback for scanned PDFs** (Tesseract + pytesseract, optional, configurable via .env)

## Phase 3: Analysis Engine — Complete
- Clause segmentation into 21 categories (rule-based baseline)
- Classification service, simplification service (3 levels: Simple/Standard/Detailed)
- Risk engine: LOW/MEDIUM/HIGH/CRITICAL with rationale + evidence
- LLM provider abstraction (OpenAI-compatible, Ollama) + rule-based fallback

## Phase 4: Results Dashboard — Complete
- Executive summary, key obligations, user rights, data collection, financial commitments
- Risk distribution bar + pie charts, clause category distribution bar chart
- Original vs simplified clause table, row click to clause detail
- PDF/TXT/JSON document export

## Phase 5: RAG and Q&A — Complete
- TF-IDF retrieval over document clauses
- Document-grounded Q&A with citations, source location references
- "Document does not specify" handling; no fabrication

## Phase 6: Advanced Features — Complete
- Document comparison (added/removed/modified clauses, impact analysis)
- History (view, reopen, delete)
- Document management (list, delete, export all)
- Document export (TXT, JSON, PDF, ZIP bulk export)

## Phase 7: Production Hardening — Complete
- Global error handling middleware (consistent JSON errors, no stack traces, X-Request-ID)
- Rate limiting middleware (per-IP fixed-window, 429 with Retry-After)
- Document CRUD router (list, get, delete, export)
- Failure status for failed extractions (no unhandled exceptions)
- Content-hash deduplication short-circuit
- 87 backend pytest tests, 19 frontend Vitest tests
- Playwright E2E test suite (4 test files)
- Deployment guide, testing guide, user guide, API docs
- `.env.example` for backend and frontend
- Docker deployment guidance

## Phase 8: Accounts & Authentication — Complete
- Email/password registration and login (bcrypt hashing, HS256 JWTs)
- Optional Google/GitHub OAuth with short-lived signed CSRF state
- Per-user scoping for documents, analyses, history, exports, chat, comparison, and reports
- Login/register/callback UI, token persistence, gated History and Documents pages
- 87 backend pytest tests, 19 frontend Vitest tests

## Phase 9: Decision Brief, Sharing, Rights Letters, and Change Watch — Complete
- Deterministic Decision Brief: score/grade/verdict, ranked concerns, action plan, deadlines, money terms, data rights, questions, positives
- GDPR and CCPA/CPRA rights-request generator with pre-filled detected clauses
- PDF/TXT/JSON exports upgraded to the full Decision Brief with an evidence table
- Read-only share links with expiry, revocation, and view counts; no account needed to view
- Watchlist: URL snapshots, on-demand and bulk checks, clause-level diffs, unread events, scheduling CLI
- Comparison engine rewritten to match clauses by category and text similarity, with risk deltas and impact summaries
- Fixed ingestion → analysis → results routing, clause detail lookup, and authenticated exports
- Alembic migration for `analysis_shares`, `watched_documents`, and `watch_events`
- 109 backend pytest tests, 22 frontend Vitest tests

## Phase 10: Adoption, Follow-through, and Action — Complete
- Manifest V3 browser extension (Chrome/Edge): one-click analysis of the current page, legal-link detection, context menu, configurable app URL
- Landing page deep links (`/?url=...&autostart=1`) so the extension reuses the normal extract → analyze → brief flow
- Embeddable SVG grade badge for shared reports; badge loads do not count as report views; one-click Markdown embed in the share dialog
- Calendar export (`deadlines.ics`) for detected deadlines, with one-day and one-week reminders
- Opt-in watch email digests: per-account preference, SMTP settings, digest builder, `watch_sweep --email`
- Negotiation letters that ask the company to change its riskiest clauses, plus contact extraction (privacy emails, postal address, company name)
- Alembic migration for the `watch_email_notifications` preference
- 116 backend pytest tests, 22 frontend Vitest tests, 6 Chromium E2E tests

## Phase 11: Compound Risks, Priority Lens, and Terms Receipts — Complete
- Cross-clause compound risk patterns: deterministic rules over detected clause categories that fire only when every required group is present (e.g. arbitration + liability cap = "no practical path to challenge a charge"); each result cites its supporting clauses and is included in the Decision Brief and text summary
- Personal priority lens (`GET /api/analysis/{id}/lens?priorities=...`): re-weights the same deterministic clause evidence around privacy, money, disputes, ownership, and exit priorities, returning per-priority scores, statuses, top clauses, and an overall lens score without changing the document's grade
- Verifiable Terms Receipts (`GET /api/analysis/{id}/receipt`, `POST /api/receipts/verify`): signed JSON snapshots with an HMAC-SHA256 signature (server secret) and SHA-256 of the analyzed text; tamper-evident and publicly verifiable with no account
- Public `/verify` page with paste/load-file verification and a footer link; receipt download and priority lens integrated into the owner's Decision Brief
- 134 backend pytest tests, 29 frontend Vitest tests, 7 Chromium E2E tests

## Phase 12: LGPD and PIPEDA Rights Letters — Complete
- LGPD (Brazil) and PIPEDA (Canada) data-rights request templates alongside GDPR and CCPA/CPRA (`GET /api/analysis/{id}/rights-letter?framework=lgpd|pipeda`)
- LGPD letters cite Article 18 rights, address the controller's data protection officer (encarregado), state the Article 19 15-day confirmation/access window, and point to ANPD
- PIPEDA letters cite Principle 4.9 access and correction rights, address the Privacy Officer, state the subsection 8(3) 30-day window and 8(4) extension rules, and point to the Office of the Privacy Commissioner of Canada
- Decision Brief rights detection adds LGPD/PIPEDA-specific rights; the letter dialog offers all four frameworks and defaults to the first one detected
- 136 backend pytest tests, 30 frontend Vitest tests, 7 Chromium E2E tests

## Phase 13: Saved Report Preferences — Complete
- Account-level report preferences (`GET /api/preferences/report`, `PUT /api/preferences/report`) stored in the new `report_preferences` table: default export format (`pdf`, `txt`, `json`), default rights framework (`gdpr`, `ccpa`, `lgpd`, `pipeda`, or auto-detect), and priority lens selection (at least one of the five, normalized to canonical order)
- New `/preferences` page linked from the navigation for signed-in users, with loading, retry, saving, and validation states
- The Results download button uses the saved export format (PDF/TXT/JSON); the rights-request dialog pre-selects the saved framework without overwriting a manual choice; the priority lens opens with the saved priorities; read-only shared briefs are unchanged
- Deterministic analysis, grade, brief, and lens scoring are unchanged; preferences only choose defaults
- Alembic migration for `report_preferences`
- 142 backend pytest tests, 37 frontend Vitest tests, 8 Chromium E2E tests

## Phase 14: Hosted Watch Scheduler and Extension Packaging — Complete
- Hosted watch scheduler (`WATCH_SCHEDULER_ENABLED`): the app itself re-checks due watches on an interval using the same sweep as the `watch_sweep` CLI, with optional opted-in email digests (`WATCH_SCHEDULER_EMAIL`); disabled by default, single-process only, no schema change
- Browser extension store packaging: `extension/package_extension.py` validates the MV3 manifest and icon dimensions and builds a clean runtime-only zip; `extension/STORE.md` carries the Chrome/Edge listing copy, permission justifications, and privacy disclosures (actual store submission needs publisher accounts)
- Deferred with rationale: true Web Push notifications (VAPID keys, subscription storage, service worker) and team/advisor workspaces (touches every owner-scoped query) move to Phase 15
- 149 backend pytest tests, 37 frontend Vitest tests, 8 Chromium E2E tests

## Phase 15: Professional Polish — Complete
- Repository community files: `SECURITY.md` (private vulnerability reporting), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md` (Keep-a-Changelog, backfilled by phase), GitHub issue/PR templates, and Dependabot (pip/npm/GitHub Actions, weekly)
- CI hardening: least-privilege `contents: read` permissions, concurrency cancellation, per-job timeouts, pip caching, frontend lint step, and an extension packaging check
- `.editorconfig` and `.gitattributes` (LF normalization, binary assets marked); Vite/Vitest `__dirname` deprecation fixed via `import.meta.dirname`; duplicate `REDIS_URL` removed from `backend/.env.example`; unused `redis_available` setting removed; frontend package named `clauseclear-frontend` v1.0.0; deployment env-var table completed
- Deferred with rationale: dependency upgrades (FastAPI/Starlette), `datetime.utcnow()` migration (22 sites; naive-database semantics need their own tested phase), oxlint zero-warning cleanup, `pyproject.toml`/Ruff/pre-commit tooling, and Docker packaging move to Phase 16
- 149 backend pytest tests, 37 frontend Vitest tests, 8 Chromium E2E tests (counts unchanged; no behavior change)

## Phase 16: Future Enhancements (Backlog)
- Web Push notifications for watch changes (VAPID, subscriptions, service worker)
- Team/advisor workspaces for shared review and collaboration
- Dependency upgrades (FastAPI/Starlette) and the `datetime.utcnow()` to timezone-aware migration
- oxlint zero-warning cleanup; optional `pyproject.toml`/Ruff/pre-commit and Docker packaging
