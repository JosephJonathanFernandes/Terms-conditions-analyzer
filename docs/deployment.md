# ClauseClear — Deployment Guide

## Production Deployment Options

### Option 1: Docker (Recommended)

Build and run with Docker Compose:

```bash
# From the clauseclear directory
docker-compose up --build
```

This starts:
- Backend (FastAPI + uvicorn) on port 8000
- Frontend (Vite dev server, or served static files) on port 5173

#### `docker-compose.yml`

Create this at the repo root:

```yaml
version: "3.8"
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    env_file:
      - ./backend/.env
    volumes:
      - ./backend/clauseclear.db:/app/clauseclear.db
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    env_file:
      - ./frontend/.env
    depends_on:
      - backend
    restart: unless-stopped
```

#### `backend/Dockerfile`

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### OCR Support (for scanned PDFs)

ClauseClear uses Tesseract OCR to extract text from scanned/image-based PDFs. Tesseract is a system dependency — it must be installed separately:

**Ubuntu/Debian:**
```bash
sudo apt-get update && sudo apt-get install -y tesseract-ocr
```

**Windows:**
Download and install from [UB-Mannheim Tesseract builds](https://github.com/UB-Mannheim/tesseract/wiki), then set `TESSERACT_CMD` in `.env`:
```
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

**macOS:**
```bash
brew install tesseract
```

Set `OCR_ENABLED=true` in `.env` (default). Without Tesseract installed, scanned PDFs will produce a warning but no text will be extracted.

### Option 2: Manual (Bare Metal)

#### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your production values
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

#### Frontend

```bash
cd frontend
npm install
cp .env.example .env   # set VITE_API_BASE=http://your-backend:8000/api
npm run build
npm run preview   # or serve dist/ with nginx/Caddy
```

### Environment Variables

#### Backend (`backend/.env`)

| Variable | Description | Default | Required in Prod |
|----------|-------------|---------|------------------|
| `APP_ENV` | `development` \| `production` | `development` | Yes |
| `SECRET_KEY` | Random string for sessions | `change-me-in-production` | **Yes** |
| `DEBUG` | Enable debug mode | `false` | No |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` | Yes |
| `BASE_URL` | Public backend URL, used for OAuth callbacks | `http://127.0.0.1:8000` | Yes |
| `FRONTEND_URL` | Public frontend URL, used to build share links | `http://127.0.0.1:5173` | Yes |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///./clauseclear.db` | No |
| `LLM_PROVIDER` | `none` \| `ollama` \| `openai-compatible` | `none` | No |
| `OPENAI_API_KEY` | OpenAI-compatible API key | `` | No (if using LLM) |
| `MAX_UPLOAD_SIZE_MB` | Max file upload size in MB | `25` | No |
| `DOCUMENT_RETENTION_DAYS` | Days before auto-deletion | `30` | No |
| `OCR_ENABLED` | Enable OCR for scanned PDFs | `true` | No |
| `TESSERACT_CMD` | Path to tesseract executable | `` | No |
| `OCR_LANGUAGES` | Tesseract language codes | `eng` | No |
| `OCR_DPI` | DPI for rendering PDF pages | `300` | No |
| `SMTP_HOST` | SMTP server for opted-in watch digests | empty (disabled) | No |
| `WATCH_SCHEDULER_ENABLED` | Let the app check due watches itself (same sweep as the CLI) | `false` | No |
| `WATCH_SCHEDULER_INTERVAL_SECONDS` | Seconds between hosted watch sweeps | `3600` | No |
| `WATCH_SCHEDULER_LIMIT` | Max watches per hosted sweep | `50` | No |
| `WATCH_SCHEDULER_EMAIL` | Also send opted-in email digests on hosted sweeps (needs SMTP) | `false` | No |
| `SMTP_PORT` | SMTP port | `587` | No |
| `SMTP_USERNAME` | SMTP username | empty | No |
| `SMTP_PASSWORD` | SMTP password or app password | empty | No |
| `SMTP_FROM` | Sender address for digests | `ClauseClear <no-reply@clauseclear.local>` | No |
| `SMTP_USE_TLS` | STARTTLS on a non-SSL port | `true` | No |
| `SMTP_USE_SSL` | Use implicit TLS (for example port 465) | `false` | No |
| `SMTP_TIMEOUT_SECONDS` | SMTP connection timeout | `20` | No |
| `APP_NAME` | Display name returned by the root/health endpoints | `ClauseClear` | No |
| `LOG_LEVEL` | Python log level | `INFO` | No |
| `HOST` / `PORT` / `WORKERS` | Bind address, port, and Uvicorn worker count defaults | `127.0.0.1` / `8000` / `1` | No |
| `REQUEST_TIMEOUT_SECONDS` | Per-request timeout | `30` | No |
| `MAX_EXTRACTED_CHARS` | Extraction truncation limit | `200000` | No |
| `RATE_LIMIT_HEALTH` / `_INGEST` / `_ANALYZE` / `_CHAT` / `_DEFAULT` | Per-IP rate limits (requests/minute) by endpoint group | see `backend/.env.example` | No |
| `REDIS_URL` | Redis for multi-worker rate limiting (empty = in-memory) | empty | No |
| `GOOGLE_CLIENT_ID` / `_SECRET`, `GITHUB_CLIENT_ID` / `_SECRET` | OAuth provider credentials | empty | No (OAuth only) |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Local LLM endpoint/model when `LLM_PROVIDER=ollama` | `http://127.0.0.1:11434` / `llama3.2` | No |
| `EXPORT_MAX_CHARS` | Max characters included in exports | `500000` | No |

#### Frontend (`frontend/.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `VITE_API_BASE` | Backend API base URL | `http://127.0.0.1:8000/api` |

### Reverse Proxy (nginx)

Example nginx config for production:

```nginx
server {
    listen 80;
    server_name clauseclear.example.com;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        client_max_body_size 25M;
    }

    location / {
        proxy_pass http://127.0.0.1:5173;
        proxy_set_header Host $host;
    }
}
```

### Database Migration (SQLite → PostgreSQL)

ClauseClear uses SQLAlchemy, so switching databases is straightforward:

1. Set `DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/dbname`
2. Install `psycopg2-binary`: `pip install psycopg2-binary`
3. Run `alembic upgrade head` to create tables
4. The existing `create_all()` on startup will also work for fresh databases

### Security Checklist

- [ ] Change `SECRET_KEY` from the default
- [ ] Set `APP_ENV=production`
- [ ] Disable `DEBUG`
- [ ] Restrict `CORS_ORIGINS` to your domain(s)
- [ ] Use HTTPS (TLS termination at reverse proxy)
- [ ] Set `DATABASE_URL` to PostgreSQL for production workloads
- [ ] Configure rate limits appropriately for your traffic
- [ ] Set up document retention (`DOCUMENT_RETENTION_DAYS`)

### Database Migrations

Run migrations during deployment, before starting the new application version:

```bash
cd backend
python -m alembic upgrade head
```

The current head includes the users/ownership migration, the sharing/watchlist migration (`analysis_shares`, `watched_documents`, `watch_events`), the `users.watch_email_notifications` preference column, and the `report_preferences` table for saved report defaults.

### Scheduled Jobs

ClauseClear ships two idempotent sweep CLIs. Run them from cron, systemd timers, or Windows Task Scheduler.

Alternatively, enable the hosted watch scheduler (`WATCH_SCHEDULER_ENABLED=true`): the app runs the same due-watch sweep itself on `WATCH_SCHEDULER_INTERVAL_SECONDS`, and with `WATCH_SCHEDULER_EMAIL=true` also sends the opted-in email digests. Enable it in **exactly one process** — with multiple workers each worker would run its own sweep (production settings warn about this). The CLI remains the right choice for multi-worker or externally scheduled deployments.

**Retention sweep** — delete documents past `DOCUMENT_RETENTION_DAYS`:

```bash
cd backend
python -m scripts.retention_sweep --dry-run   # preview
python -m scripts.retention_sweep             # apply
```

**Watch sweep** — re-fetch watched terms pages that are due:

```bash
cd backend
python -m scripts.watch_sweep                 # due watches
python -m scripts.watch_sweep --force         # all active watches
python -m scripts.watch_sweep --limit 200     # bound work per run
python -m scripts.watch_sweep --email         # send opted-in email digests
```

Example cron entry (daily at 03:00):

```cron
0 3 * * * cd /srv/clauseclear/backend && .venv/bin/python -m scripts.watch_sweep >> /var/log/clauseclear-watch.log 2>&1
```

Windows Task Scheduler action:

```powershell
powershell.exe -NoProfile -Command "cd C:\path\to\clauseclear\backend; python -m scripts.watch_sweep"
```

The sweep records an in-app `WatchEvent` for every check. With `--email` and `SMTP_HOST` configured, it also sends one digest per account that enabled **Email me when watched terms change** on the Watchlist page. Without SMTP the flag is skipped and the Watchlist page still surfaces unread changes. A typical cron entry for email delivery adds `--email` after the watch sweep runs.

For a hosted deployment, set `FRONTEND_URL` to the public frontend URL so email links, share links, calendar descriptions, and the browser extension deep links point to the right place.

### Monitoring

- Health check: `GET /health`
- API docs: `GET /docs`
- Rate limit headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- Request tracing: `X-Request-ID` header on all responses
