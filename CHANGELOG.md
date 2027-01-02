# Changelog

All notable changes to ClauseClear are documented here, following
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) conventions.
ClauseClear is versioned `1.0.0` (app and browser extension); changes land
on `main` phase by phase and are summarized here by phase. For the full
per-phase narrative, see `docs/development-roadmap.md`. ClauseClear provides
informational explanations only and is not legal advice.

## [Unreleased]

### Added — Phase 15: Professional polish

- Repository community files: `SECURITY.md` (private vulnerability reporting),
  `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, GitHub issue/PR templates, and
  Dependabot configuration.
- CI hardening: least-privilege workflow permissions, concurrency cancellation,
  job timeouts, pip caching, frontend lint step, and an extension packaging
  check.
- `.editorconfig` and `.gitattributes` for consistent line endings across
  operating systems.

### Fixed — Phase 15: Professional polish

- Vite/Vitest `__dirname` deprecation warnings (now `import.meta.dirname`).
- Duplicate `REDIS_URL` in `backend/.env.example`; removed the unused
  `redis_available` setting.
- Completed the deployment environment-variable reference table.

## [1.0.0] — 2026-12-29 (Phase 14)

### Added

- Hosted watch scheduler: the server can check due watches itself
  (`WATCH_SCHEDULER_ENABLED`, off by default, single-process only), reusing
  the `watch_sweep` CLI sweep with optional opted-in email digests.
- Browser extension store packaging: `extension/package_extension.py`
  validates the Manifest V3 package and builds a runtime-only zip;
  `extension/STORE.md` carries Chrome/Edge listing copy and disclosures.

## Phase 13 — 2026-12-27

### Added

- Saved report preferences: per-account default export format (PDF/TXT/JSON),
  rights-letter framework, and priority lens selection at `/preferences`
  (`GET/PUT /api/preferences/report`, `report_preferences` table + migration).

## Phase 12 — 2026-12-22

### Added

- LGPD (Brazil) and PIPEDA (Canada) data-rights request letters alongside
  GDPR and CCPA/CPRA, with framework detection in the Decision Brief.

## Phase 11 — 2026-12-20

### Added

- Compound risk patterns (deterministic cross-clause flags), the personal
  priority lens, and verifiable HMAC-signed Terms Receipts with a public
  `/verify` page.

## Phase 10 — 2026-12-17

### Added

- Manifest V3 browser extension with landing-page deep links, embeddable SVG
  grade badge, calendar (`.ics`) deadline export, opt-in watch email digests,
  and negotiation letters with contact extraction.

## Earlier phases (1–9) — 2026-11-10 to 2026-12-14

### Added

- Ingestion (URL/PDF/DOCX/TXT/paste with SSRF/file security, OCR fallback),
  deterministic 21-category clause detection and explainable risk scoring,
  RAG Q&A ("Ask Your Terms"), document comparison and history, the Decision
  Brief with GDPR/CCPA rights letters, PDF/TXT/JSON export, read-only share
  links, change watch with clause-level diffs, accounts (JWT/OAuth) with
  per-user scoping, Alembic migrations, retention sweep, production
  hardening (error middleware, rate limiting), and the CI workflow.
