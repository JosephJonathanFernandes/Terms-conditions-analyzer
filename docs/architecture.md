# ClauseClear — System Architecture

## 1. Overview

ClauseClear is a full-stack web application that helps ordinary users understand Terms & Conditions, Privacy Policies, and other legal documents before accepting them.

**Guiding design decision:** Build a deterministic clause-detection and evidence-extraction engine first, then use an LLM to explain findings. Do not make an LLM responsible for everything. This makes the system testable, explainable, and technically defensible.

**Stack priorities:** Simplicity, maintainability, CPU-friendly execution, no mandatory paid dependencies, local development supported on an 8 GB RAM i5 laptop.

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React + Vite)                │
│  Landing | Brief | Results | Q&A | Compare | History        │
│  Watchlist | Shared report | Documents                      │
└──────────────────┬──────────────────────────────────────────┘
                   │ HTTPS/JSON (CORS-restricted, rate-limited)
┌──────────────────▼──────────────────────────────────────────┐
│                    Backend (FastAPI)                        │
│  /api/ingest   /api/analyze   /api/chat                     │
│  /api/compare  /api/history   /api/documents                │
│  /api/analysis/{id}/brief   /api/analysis/{id}/rights-letter│
│  /api/analysis/{id}/share   /api/shared/{token}             │
│  /api/watches  /api/report    /health                       │
└──────────────┬───────────┬───────────┬─────────────────────┘
               │           │           │
    ┌──────────▼──┐ ┌──────▼──────┐ ┌─▼─────────────┐
    │ Ingestion   │ │ Analysis    │ │ RAG / Q&A     │
    │ Service     │ │ Engine      │ │ Service       │
    └──────────┬──┘ └──────┬──────┘ └───────┬────────┘
               │           │                │
    ┌──────────▼──┐ ┌──────▼──────┐ ┌──────▼───────┐
    │ URL / PDF   │ │ Clause      │ │ TF-IDF       │
    │ DOCX / TXT  │ │ Detection   │ │ Retrieval    │
    │ Text        │ │ Classification│ │ LLM Explain  │
    └──────────┬──┘ └──────┬──────┘ └──────┬───────┘
               │           │                │
    ┌──────────▼──┐ ┌──────▼──────┐ ┌──────▼───────┐
    │ Security:   │ │ Risk Engine │ │ Evidence     │
    │ SSRF guard, │ │ (rule-based)│ │ Store        │
    │ file scan,  │ │             │ │              │
    │ sanitization│ └─────────────┘ └──────────────┘
    └──────────┬──┘
               │
    ┌──────────▼──────────────────────────────────────────┐
    │                      SQLite                           │
    │  users, documents, analyses, clauses, shares,         │
    │  watched_documents, watch_events                      │
    │  (PostgreSQL-swappable via DATABASE_URL)             │
    └──────────────────────────────────────────────────────┘
```

## 3. Middleware Stack

| Order | Middleware | Purpose |
|-------|-----------|---------|
| 1 | CORS | Restricted origins |
| 2 | Rate Limiting | Per-IP fixed-window limits |
| 3 | Error Handling | Consistent JSON errors, no stack traces, X-Request-ID |

## 4. Layer Responsibilities

### Frontend (React + TypeScript + Vite + Tailwind)
- Pages: Landing, Results Dashboard (Decision Brief + evidence), Ask Your Terms (Q&A), Compare Documents, History, Documents, Clause Detail, Watchlist, Preferences (`/preferences`), Shared Report, Auth, Receipt Verification (`/verify`)
- State management: React Query (server state), React hooks (local state); action-checklist progress stored per analysis in `localStorage`
- UI: Tailwind CSS, Lucide icons, Recharts charts, Sonner toasts, Framer Motion
- Accessibility: ARIA labels, focus management, prefers-reduced-motion

### Backend (FastAPI + Python)
- `api/` — route handlers (auth, ingestion, analysis, chat, comparison, history, documents, report, preferences, shares, watches, health)
- `services/` — business logic (ingestion, extraction, clause_detection, risk_engine, simplification, llm_provider, rag, comparison, brief, pattern, lens, receipt, share, watch, watch_scheduler, export, report, retention, auth, email, badge, preference, metrics)
- `middleware/` — error handling, rate limiting
- `models/` — SQLAlchemy models (user, document, clause, analysis, share, watch, preference)
- `schemas/` — Pydantic request/response schemas
- `database/` — SQLite engine/session, PostgreSQL-swappable
- `security/` — SSRF guard, file validation, filename sanitization, HTML sanitization
- `scripts/` — retention sweep and watch sweep CLIs
- `utils/` — logging, config, text helpers

### Data Flow

1. User submits URL / file / text
2. Backend validates input (SSRF checks, file type/size, filename sanitization)
3. Rate limit check per client IP
4. Extraction service extracts raw text + metadata (PyMuPDF with OCR fallback via Tesseract, python-docx, Trafilatura, BeautifulSoup)
5. Text is cleaned (duplicate removal, HTML cleanup, truncation)
6. Document stored in SQLite with content hash for deduplication
7. Clause detection engine segments text into clauses and classifies into 21 categories (rule-based baseline)
8. Risk engine assigns LOW/MEDIUM/HIGH/CRITICAL with rationale + evidence
9. Optional LLM (OpenAI-compatible or Ollama) simplifies clauses; rule-based fallback when no LLM
10. Deterministic brief service derives the grade, ranked concerns, action plan, deadlines, money terms, and rights summary
11. Compound-risk patterns, the personal priority lens, and signed Terms Receipts are derived deterministically from the stored analysis
12. RAG service indexes chunks for Q&A with TF-IDF retrieval
13. Results stored in SQLite; report generated; PDF/TXT/JSON export available
14. Share links resolve the owner-scoped analysis and brief through an expiring, revocable token
15. Watch checks re-fetch a URL, store a new snapshot only when the content hash changes, and compare it with the previous analysis

## 5. Data Models (SQLite, PostgreSQL-ready)

- **Document**: id, filename, source_type, source_url, content_hash, file_size, mime_type, extracted_text, metadata_json, status, failure_reason, page_count, language, extraction_warnings_json, downloaded_at, uploaded_at, retention_delete_at, owner_id
- **Analysis**: id, document_id, status, summary, risk_distribution_json, explanation_level, llm_mode, created_at, owner_id
- **Clause**: id, analysis_id, category, original_text, simplified_text, risk_level, risk_rationale, confidence, source_location, paragraph_index, evidence_json, suggested_questions_json, created_at
- **User**: id, email, username, hashed_password, oauth_provider, oauth_id, is_active, is_superuser, role, watch_email_notifications, created_at, updated_at
- **AnalysisShare**: id, analysis_id, created_by, token, created_at, expires_at, revoked_at, view_count, last_viewed_at
- **WatchedDocument**: id, owner_id, url, label, check_interval_days, is_active, last_document_id, last_analysis_id, last_content_hash, last_checked_at, last_change_at, last_status, last_error, timestamps
- **WatchEvent**: id, watch_id, document_id, analysis_id, previous_analysis_id, change_type, summary, diff_json, seen, created_at
- **ReportPreference**: id, user_id, default_format, rights_framework, lens_priorities, updated_at

## 6. AI Provider Abstraction

- `BaseLLMProvider` — interface
- `NoneProvider` — rule-based fallback (default)
- `OllamaProvider` — local Ollama
- `OpenAICompatibleProvider` — OpenAI-compatible API

Two modes: AI-assisted (LLM) and rule-based fallback (no LLM configured). Structured JSON outputs with schema validation. System instructions are separated from document content to resist prompt injection.

## 7. Security Boundaries

- SSRF protection: block localhost, private IP ranges (RFC 1918), link-local, cloud metadata endpoints; validate redirects; DNS/IP checks; timeouts and size limits
- File validation: extension + magic-byte content verification, size limits, filename sanitization, safe temp-file handling, no execution of uploaded files
- HTML sanitization on extracted content
- Rate limiting, CORS configuration, secure error handling (no stack traces to client)
- Secrets via environment variables only; `.env.example` provided, no hardcoded keys
- Document retention policy with explicit deletion

## 8. Testing

- Backend: pytest (149 tests covering API, extraction, detection, risk, documents, rate limiting, errors, brief, compound patterns, priority lens, receipts, comparison, shares, watches, watch scheduler, preferences, retention, and extension manifest/packaging)
- Frontend: Vitest + React Testing Library (37 tests)
- E2E: Playwright (8 Chromium tests: ingestion, history, compare, accessibility, receipts and priority lens, saved report preferences)
- Migrations: Alembic revisions are verified locally with upgrade/downgrade round-trips. CI runs backend pytest + extension packaging check, frontend `tsc --noEmit` + tests + lint + build, and Chromium E2E; it does not run Alembic.

## 9. Phased Roadmap

| Phase | Focus | Status |
|-------|-------|--------|
| 1 | Project setup, frontend+backend init, SQLite, landing page, health check | Complete |
| 2 | Ingestion (PDF/DOCX/TXT/text/URL), validation & security | Complete |
| 3 | Analysis engine (clause detection, classification, simplification, risk) | Complete |
| 4 | Results dashboard, risk indicators, side-by-side view, PDF export | Complete |
| 5 | RAG chunking/retrieval, document-grounded Q&A, citations | Complete |
| 6 | Document comparison, history, document management, export | Complete |
| 7 | Production hardening (error middleware, rate limiting, tests, docs, deployment) | Complete |
| 8 | Accounts, JWT/OAuth, and per-user scoping | Complete |
| 9 | Decision Brief, sharing, rights letters, Change Watch, content-based comparison | Complete |
| 10 | Adoption, Follow-through, and Action (browser extension, embeddable badge, calendar export, watch email digests, negotiation letters) | Complete |
| 11 | Compound Risks, Priority Lens, and Terms Receipts | Complete |
| 12 | LGPD and PIPEDA rights letters | Complete |
| 13 | Saved report preferences | Complete |
| 14 | Hosted watch scheduler and extension packaging | Complete |
| 15 | Professional polish (community files, CI hardening, config fixes) | Complete |
| 16 | Future Enhancements (backlog) | Backlog |
