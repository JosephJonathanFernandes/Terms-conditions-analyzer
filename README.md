# ClauseClear

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF.svg)](https://vitejs.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests: 149 backend + 37 frontend](https://img.shields.io/badge/tests-186-green.svg)](./backend/tests/)
[![SQLite](https://img.shields.io/badge/database-SQLite-blue.svg)](https://sqlite.org)

## 📖 About

**ClauseClear** helps ordinary people understand what they are agreeing to — and what to do about it. It extracts Terms & Conditions from a URL, PDF, DOCX, or pasted text; detects 21 legal clause categories; assigns explainable risk levels (LOW/MEDIUM/HIGH/CRITICAL); and turns the result into a **Decision Brief**: a transparent grade, the clauses that matter most, a checked-off action plan, deadlines, money terms, and the data rights you can exercise.

It also flags **compound risks** when clauses read together create a bigger problem, re-weights the same evidence through a personal **priority lens**, and issues **verifiable Terms Receipts** that anyone can check later. It compares two policy versions clause-by-clause, generates GDPR, CCPA/CPRA, LGPD, and PIPEDA rights requests and negotiation letters, exports deadlines to your calendar, shares read-only briefs with a revocable link and embeddable grade badge, and watches a terms page for future changes — with optional email digests and a one-click browser extension.

> ⚠️ **Not legal advice.** ClauseClear provides informational explanations only. Consult a qualified attorney for legal interpretation.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **🔗 URL Ingestion** | Enter a website URL to discover and extract its Terms & Conditions / Privacy Policy |
| **📄 File Upload** | Upload PDF, DOCX, or TXT files (max 25 MB each) |
| **🔍 OCR for Scanned PDFs** | Tesseract-powered OCR extracts text from image-based PDFs (optional, requires Tesseract installed) |
| **📝 Text Input** | Paste legal text directly into the editor |
| **🔍 Clause Detection** | 21 legal categories (data sharing, arbitration, liability, renewal, etc.) |
| **⚠️ Risk Engine** | LOW / MEDIUM / HIGH / CRITICAL with explainable rationale and evidence |
| **💬 Simplification** | Simple / Standard / Detailed explanation levels |
| **🤖 Ask Your Terms** | RAG-powered Q&A with citations to original clauses |
| **📊 Results Dashboard** | Risk distribution charts, clause category breakdown, executive summary |
| **🧭 Decision Brief** | A one-page, deterministic verdict with a transparent score/grade, ranked concerns, a persistent action checklist, deadlines, money terms, questions to ask, and what looks reasonable |
| **🧱 Compound Risk Detection** | Deterministic flags for risky clause combinations (for example mandatory arbitration plus a liability cap), each citing the clauses that triggered it |
| **🎯 Priority Lens** | Re-weight the same clause evidence around privacy, money, disputes, ownership, or exit priorities — with a per-priority score, without changing the overall grade |
| **🧾 Verifiable Terms Receipts** | Download a signed JSON snapshot of an analysis (HMAC-SHA256 + document SHA-256) and verify publicly at `/verify` that it was issued here and has not been edited |
| **🔄 Document Comparison** | Match clauses by category and text similarity (not database IDs) — see added, removed, and rewritten clauses with risk deltas |
| **🕵️ Change Watch** | Save a terms URL, re-check it on demand or on a schedule, and get the exact clause-level diff with a clear impact summary |
| **📬 Watch Email Digests** | Opt in to one digest per check, delivered by the scheduled sweep when SMTP is configured (off by default; no paid service required) |
| **Hosted Watch Scheduler** | Optionally let the server check due watches itself on an interval (`WATCH_SCHEDULER_ENABLED`) instead of running the sweep CLI from cron |
| **🧩 Browser Extension** | Chrome/Edge Manifest V3 extension: analyze the current page in one click, scan for legal links, and use a right-click menu (store-ready packaging script included) |
| **🔗 Share Links** | Create expiring, revocable, read-only brief links. Recipients need no account |
| **🏅 Embeddable Grade Badge** | Copy a Markdown embed for a self-contained SVG grade badge on any shared report |
| **✉️ Data Rights Letters** | Generate ready-to-send GDPR, CCPA/CPRA, LGPD, or PIPEDA access, correction, deletion, and opt-out requests pre-filled with the clauses found |
| **🤝 Negotiation Letters** | Ask the company to change its riskiest clauses, with concrete category-specific asks and quoted evidence |
| **🗓️ Calendar Export** | Download detected deadlines as an `.ics` file with automatic reminders |
| **📥 Export** | Download the Decision Brief and evidence table as PDF, JSON, or TXT |
| **Saved Report Preferences** | Save an account-level default export format (PDF/TXT/JSON), rights-letter framework, and priority lens selection; manage them at `/preferences` |
| **🗂️ History** | View, reopen, delete, and export previous analyses |
| **🔐 Accounts & OAuth** | Email/password accounts with JWT sessions, plus optional Google/GitHub sign-in; history, documents, shares, and watches are scoped per user |
| **🔒 Security** | SSRF protection, file magic-byte validation, HTML sanitization, prompt-injection guards, bcrypt password hashing |
| **⚡ CPU-Friendly** | Rule-based by default — works offline, no GPU, no paid API required |

### Why ClauseClear is different

- **Evidence first, AI second.** Clause detection, risk scoring, comparison, and the Decision Brief are deterministic and reproducible. An LLM only improves explanations; it is never required for a result.
- **Action, not just analysis.** Every report ends with concrete next steps, deadlines to calendar, and letters you can actually send.
- **Honest about uncertainty.** Scores are explainable, quotes are linked to source clauses, and missing information is called out instead of invented.

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** (tested on 3.14)
- **Node.js 18+** (tested on 20)
- **8 GB RAM** recommended; CPU-only (no GPU required)

### One-Command Setup (Windows)

```powershell
.\install.bat
```

### One-Command Setup (macOS / Linux)

```bash
chmod +x install.sh
./install.sh
```

### Manual Setup

**Backend:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows
# OR: source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
copy .env.example .env          # Windows
# OR: cp .env.example .env      # macOS/Linux
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. The backend health check is at **http://127.0.0.1:8000/health**.

### Browser Extension

The unpacked Manifest V3 extension in [`extension/`](./extension/README.md) adds one-click analysis and legal-link detection to Chrome and Edge:

1. Open `chrome://extensions` (or `edge://extensions`) and enable **Developer mode**.
2. Choose **Load unpacked** and select the `extension/` folder.
3. Pin ClauseClear, open any site, and click the icon.

It opens `{frontend}/?url=...&autostart=1`, so the extension uses the same extract → analyze → Decision Brief flow as the website. The app URL is configurable in the popup settings.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React + Vite)                │
│  Landing | Brief | Compare | Q&A | Watch | Share | Auth     │
└──────────────────┬──────────────────────────────────────────┘
                   │ HTTPS/JSON (CORS-restricted, rate-limited)
┌──────────────────▼──────────────────────────────────────────┐
│                    Backend (FastAPI + SQLAlchemy)           │
│  /auth/register  /auth/login  /auth/oauth/{provider}        │
│  /api/ingest   /api/analyze   /api/chat                     │
│  /api/compare  /api/history   /api/documents                │
│  /api/analysis/{id}/brief      /api/shared/{token}          │
│  /api/watches  /api/report     /health                      │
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
    │  (PostgreSQL-swappable, Alembic migrations)          │
    └──────────────────────────────────────────────────────┘
```

### Authentication

ClauseClear works anonymously, and accounts are optional:

- **Email/password** — `POST /auth/register` and `POST /auth/login` issue a 7-day HS256 JWT. Passwords are hashed with bcrypt.
- **OAuth** — set `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` and/or `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` in `backend/.env`. Register the redirect URI `{BASE_URL}/auth/oauth/{provider}/callback` with each provider.
- **Scoping** — documents and analyses created while signed in are tied to that user. Anonymous data is stored with no owner. The History, Documents, and Watchlist pages require sign-in, and the API returns only the caller's records.
- **Sharing** — creating a share link requires sign-in, but viewing one does not. Links are unguessable, optionally expiring, and revocable; the public payload is a read-only brief and never exposes the owner's account.
- **Token storage** — the frontend keeps the JWT in `localStorage` and sends it as `Authorization: Bearer <token>`. Signing out clears it immediately; server-side revocation is unnecessary because tokens are stateless and short-lived.

### AI Modes

| Mode | Description | LLM Required |
|------|-------------|--------------|
| **Rule-based** (default) | Deterministic detection, risk, simplification | ❌ No |
| **AI-assisted** | LLM-powered explanations via Ollama or OpenAI-compatible API | ✅ Optional |

Set `LLM_PROVIDER=ollama` or `openai-compatible` in `.env` to enable AI-assisted mode.

### Scheduled Change Watch

The in-app **Check now** button re-fetches one page immediately. For unattended checks, run the included sweep from cron or Windows Task Scheduler:

```powershell
cd backend
python -m scripts.watch_sweep            # check watches whose interval has elapsed
python -m scripts.watch_sweep --force    # check every active watch
python -m scripts.watch_sweep --email    # also send opted-in email digests
python -m scripts.watch_sweep --json     # machine-readable output
```

The sweep records a `WatchEvent` for each check, stores the new analysis, and computes a clause-level diff against the previous snapshot. Results appear in the Watchlist page by default.

Email digests are opt-in per account (toggle on the Watchlist page) and require SMTP settings in `backend/.env` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS` / `SMTP_USE_SSL`). Without SMTP, the `--email` flag is simply skipped; no paid service is required.

---

## 🧪 Testing

### Backend (149 tests)

```powershell
cd backend
python -m pytest tests/ -q
```

### Frontend (37 tests)

```powershell
cd frontend
npm test
```

### End-to-End (Playwright)

```powershell
cd frontend
npm run test:e2e
```

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [API Reference](./docs/api.md) | Complete REST API documentation |
| [Architecture](./docs/architecture.md) | System design and data flow |
| [Deployment](./docs/deployment.md) | Production deployment guide |
| [Testing](./docs/testing.md) | How to run all test suites |
| [User Guide](./docs/user-guide.md) | End-user how-to |
| [Browser Extension](./extension/README.md) | Install, permissions, and deep-link behavior |
| [Threat Model](./docs/threat-model.md) | Security threat analysis |
| [Security Policy](./SECURITY.md) | How to report vulnerabilities privately |
| [Contributing](./CONTRIBUTING.md) | Setup, workflow, and verification commands |
| [Changelog](./CHANGELOG.md) | Release history by phase |
| [Roadmap](./docs/development-roadmap.md) | Release phases and backlog |

---

## 🔒 Security

ClauseClear treats all extracted website and document content as **untrusted data**:

- **SSRF Protection** — blocks localhost, private IP ranges (RFC 1918), cloud metadata endpoints, and validates redirects
- **File Validation** — extension + magic-byte verification, size limits, filename sanitization
- **HTML Sanitization** — strips scripts, styles, iframes, and dangerous attributes
- **Prompt Injection Guards** — system instructions separated from document content
- **Secure Error Handling** — no stack traces leaked to clients
- **Secrets via Environment Variables** — no hardcoded API keys
- **Password & Session Security** — bcrypt hashing, signed 7-day JWTs, and short-lived signed OAuth state (CSRF protection)

See [`docs/threat-model.md`](./docs/threat-model.md) for the full threat model. To report a vulnerability privately, follow the [Security Policy](./SECURITY.md).

---

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](./CONTRIBUTING.md) for setup, the verification commands every change must pass, and the project ground rules (deterministic, evidence-cited analysis; owner-scoped data; no mandatory paid services; CPU-only local development). Please also follow the [Code of Conduct](./CODE_OF_CONDUCT.md), and report security vulnerabilities privately per the [Security Policy](./SECURITY.md) instead of opening a public issue.

---

## 📜 License

This project is licensed under the **MIT License**. See [LICENSE](./LICENSE) for details.

---

## 🙏 Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com) — Backend framework
- [React](https://react.dev) — Frontend library
- [Vite](https://vitejs.dev) — Build tool
- [Tailwind CSS](https://tailwindcss.com) — Styling
- [Recharts](https://recharts.org) — Data visualization
- [PyMuPDF](https://pymupdf.readthedocs.io) — PDF extraction
- [python-docx](https://python-docx.readthedocs.io) — DOCX extraction
- [Trafilatura](https://trafilatura.readthedocs.io) — Web extraction
- [Sonner](https://sonner.emilkowal.ski) — Toast notifications
- [TanStack Query](https://tanstack.com/query) — Server state

---

<div align="center">
  <b>ClauseClear</b> — Understand what you're agreeing to.
  <br><br>
  <sub>⚠️ Informational explanations only — not legal advice.</sub>
</div>
