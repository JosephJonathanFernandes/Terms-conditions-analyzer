# ClauseClear — API Reference

Base path: `/api` for data endpoints. Authentication endpoints live at `/auth`.

## Authentication

Authentication is **optional**. Anonymous callers can ingest and analyze documents, but their data is only visible to other anonymous callers. Signed-in callers get their own scoped history and documents.

Send the token on protected/scoped requests:

```http
Authorization: Bearer <access_token>
```

### Register

`POST /auth/register`

Body:

```json
{ "email": "you@example.com", "password": "at-least-8-chars", "username": "optional" }
```

Returns `201` with the user object. Emails are normalized to lowercase.

### Login

`POST /auth/login`

Body: `{ "email": "you@example.com", "password": "..." }`

Returns:

```json
{ "access_token": "<jwt>", "token_type": "bearer" }
```

Tokens are HS256-signed and expire after 7 days.

### Current user

`GET /auth/me` (requires bearer token)

Returns the authenticated user.

### OAuth

`GET /auth/oauth/{provider}` — redirects to Google or GitHub (providers: `google`, `github`).

`GET /auth/oauth/{provider}/callback` — exchanges the provider code, links/creates the user, and redirects to `{FRONTEND_URL}/auth/callback?token=<jwt>`.

`GET /auth/providers` — lists providers and whether each is configured.

OAuth is enabled only when the matching client ID/secret is set in `backend/.env`. The callback URL to register with the provider is `{BASE_URL}/auth/oauth/{provider}/callback`. The flow uses a short-lived signed `state` value to prevent CSRF.

### Logout

`POST /auth/logout` — stateless; the client discards its token.


## Error Responses

All errors return a consistent JSON shape:

```json
{
  "error": {
    "code": "bad_request",
    "message": "Human-readable message",
    "request_id": "uuid"
  }
}
```

Common error codes:
- `bad_request` (400)
- `not_found` (404)
- `conflict` (409)
- `validation_error` (422)
- `rate_limited` (429)
- `internal_error` (500)

Every response includes an `X-Request-ID` header for tracing.

## Rate Limiting

Rate limits are applied per client IP. Response headers include:
- `X-RateLimit-Limit`: Requests allowed per minute
- `X-RateLimit-Remaining`: Requests remaining in current window
- `X-RateLimit-Reset`: Seconds until window resets
- `Retry-After`: Seconds to wait (on 429 responses)

| Endpoint | Limit (req/min) |
|----------|-----------------|
| `GET /health` | 60 |
| `POST /api/ingest/*` | 10 |
| `POST /api/analyze` | 10 |
| `POST /api/chat` | 20 |
| All other endpoints | 60 |

Limits are tracked separately for each row, so unrelated traffic (for example loading `/api/history`) never consumes an ingest or analyze quota.

## Endpoints

### Auth

See [Authentication](#authentication) above for `/auth/*` endpoints.

### Health

`GET /health`

Returns service status and LLM mode.

### Ingestion

`POST /api/ingest/url`

Body: `{ "url": "https://example.com/terms" }`

Validates the URL (SSRF protection), extracts text, and stores the document.

`POST /api/ingest/file`

Form: `file` (PDF, DOCX, TXT; max 25 MB)

Validates file type (extension + magic bytes), extracts text, stores the document.

`POST /api/ingest/text`

Form: `text=...`

Stores pasted text as a document.

Response (all ingest endpoints):

```json
{
  "document_id": 1,
  "status": "extracted",
  "extracted_length": 1234,
  "source_type": "text",
  "discovered_documents": null,
  "message": "Text ingested successfully."
}
```

### Analysis

`POST /api/analyze`

Body: `{ "document_id": 1, "explanation_level": "standard" }`

Runs clause detection, risk assessment, and simplification. Returns the full analysis with clauses.

`GET /api/analysis/{id}`

Returns the stored analysis result.

`GET /api/documents/{id}/analysis`

Returns the newest analysis for a document. Use this after ingestion, which returns a `document_id`, to resolve the report without guessing an analysis id.

`GET /api/clauses/{id}`

Returns one clause, its risk and evidence fields, and related clauses from the same analysis/category.

`GET /api/analysis/{id}/brief`

Returns the deterministic **Decision Brief** used by the results dashboard and exports:

```json
{
  "analysis_id": 1,
  "score": 62,
  "grade": "C",
  "verdict": "Review the key clauses before accepting",
  "headline": "3 high-risk clauses need attention.",
  "top_concerns": [{ "label": "Arbitration", "risk_level": "HIGH", "quote": "...", "why_it_matters": "...", "recommended_action": "..." }],
  "actions": [{ "id": "action-arbitration", "priority": "now", "title": "Check the arbitration opt-out window", "deadline": { "label": "Arbitration opt-out window", "value": "30 days" } }],
  "deadlines": [],
  "money_terms": [],
  "rights": { "frameworks": ["gdpr", "ccpa"], "items": [] },
  "contact": {
    "company": "Example",
    "website": "https://example.com/terms",
    "emails": ["privacy@example.com"],
    "address": "123 Main Street, Springfield, IL 62704"
  },
  "questions_to_ask": [],
  "positives": [],
  "compound_risks": [
    {
      "id": "no_effective_remedy",
      "title": "No practical path to challenge a charge",
      "severity": "CRITICAL",
      "summary": "Dispute terms steer claims away from court while a liability cap limits what you could recover.",
      "why_it_matters": "...",
      "recommended_action": "...",
      "categories": ["arbitration", "liability_limitations"],
      "clauses": [
        { "clause_id": 4, "category": "arbitration", "label": "Arbitration", "risk_level": "HIGH", "quote": "You agree to binding arbitration." }
      ]
    }
  ],
  "stats": { "total_clauses": 12, "high_or_critical": 3 }
}
```

`compound_risks` is a deterministic cross-clause list. A pattern only fires when every required clause group is present (for example arbitration or dispute resolution plus a liability limitation), so a single clause never triggers one. Rules are ordered by severity and each result cites up to four supporting clauses.

`GET /api/analysis/{id}/lens`

Query params: optional comma-separated `priorities` from `privacy`, `money`, `disputes`, `ownership`, `exit` (defaults to all). Unknown priorities return `422`.

Returns a personal priority view of the same clause evidence:

```json
{
  "analysis_id": 1,
  "selected": ["privacy", "money", "disputes"],
  "priorities": [
    {
      "id": "disputes",
      "label": "Disputes & liability",
      "description": "Arbitration, class actions, liability caps, and indemnity.",
      "score": 78,
      "grade": "B",
      "verdict": "Mostly standard with a few points to check",
      "status": "watch",
      "status_label": "Watch",
      "clause_count": 2,
      "categories_found": ["arbitration", "liability_limitations"],
      "top_clause": { "clause_id": 4, "category": "arbitration", "label": "Arbitration", "risk_level": "HIGH", "quote": "..." }
    }
  ],
  "overall": { "score": 87, "grade": "A", "verdict": "Broadly balanced terms" },
  "weakest": "disputes",
  "strongest": "money",
  "headline": "...",
  "summary": "...",
  "disclaimer": "..."
}
```

Each priority counts a category once at its highest detected risk. The lens never changes the document's overall grade.

`GET /api/analysis/{id}/receipt`

Query params: optional `download=true` to return an attachment (`clauseclear-receipt-{id}.json`).

Issues a **Terms Receipt**: a signed JSON snapshot containing `receipt_version`, `issued_at`, `analysis_id`, `document` (id, filename, source, upload time), `document_sha256` (SHA-256 of the analyzed text), `clause_count`, `grade`, `score`, `risk_distribution`, `top_categories`, `signature`, and `signature_algorithm` (`HMAC-SHA256`). The signature covers the canonical JSON of every field except `signature` and `signature_algorithm`, keyed with the server's `SECRET_KEY`, so editing any signed field breaks verification. It is issued on demand and not stored.

`POST /api/receipts/verify`

Body: `{ "receipt": { ... } }`. No account required.

Returns `{ "valid": true | false, "reason": "..." }`, plus `issued_at`, `analysis_id`, `grade`, `score`, `clause_count`, and `document_sha256` when valid. Malformed receipts and mismatched signatures return `200` with `valid: false` and an explanatory reason.

`GET /api/analysis/{id}/rights-letter`

Query params: `framework=gdpr|ccpa|lgpd|pipeda`, optional `name`, `email`, `company`, `download=true`.

Returns a ready-to-send data-rights request whose subject and body reference the detected clauses and the correct statutory response window: one month for GDPR, 45 days for CCPA/CPRA, 15 days for LGPD confirmation/access under Article 19, and 30 days for PIPEDA under subsection 8(3) with a possible 30-day extension. LGPD requests address the controller's data protection officer (encarregado) and ANPD; PIPEDA requests address the Privacy Officer and the Office of the Privacy Commissioner of Canada. With `download=true` the response is a `text/plain` attachment. The letter is a template, not legal advice.

`GET /api/analysis/{id}/negotiation-letter`

Query params: optional `name`, `email`, `company`, and `download=true`.

Generates a deterministic request asking the company to change its riskiest clauses. The body cites the top concerns and maps each category to a concrete ask (for example, removing mandatory arbitration or adding an opt-out to data sharing). With `download=true` the response is a `text/plain` attachment.

`GET /api/analysis/{id}/deadlines.ics`

Downloads an RFC 5545 all-day calendar containing the detected deadlines. Dates are relative to the day the file is generated (for example, "30 days" becomes a date 30 days from today) and include one-day-before reminders. Returns `text/calendar` with an attachment filename.

### Document Management

`GET /api/documents`

Query params: `page`, `page_size`, `status`, `source_type`

Returns paginated document list.

`GET /api/documents/{id}`

Returns document metadata.

`DELETE /api/documents/{id}`

Deletes a document and its analysis. Returns 204.

`GET /api/documents/{id}/export?format=txt\|json\|pdf`

Exports a single document as a file download.

`GET /api/documents/export/all?format=txt\|json\|pdf`

Exports all documents as a ZIP archive.

### Q&A (RAG)

`POST /api/chat`

Body: `{ "analysis_id": 1, "question": "Can they share my data?" }`

Returns a grounded answer with citations:

```json
{
  "answer": "Based on the document...",
  "citations": [
    {
      "clause_id": 5,
      "category": "third_party_data_sharing",
      "source_location": "Paragraph 3",
      "quote": "We share your data with third parties."
    }
  ],
  "document_does_not_specify": false
}
```

### Comparison

`POST /api/compare`

Body: `{ "analysis_id_a": 1, "analysis_id_b": 2 }`

Clauses are matched within the same legal category by text similarity, so analysis-scoped IDs never produce false add/remove noise. Returns:

- `added`, `removed`, `modified` arrays. Each item includes `category`, `text_a`/`text_b`, `risk_level_a`/`risk_level_b`, `risk_delta`, and a plain-language `impact`.
- `counts` — `{ added, removed, modified, total }`.
- `risk_changes` — `{ escalated, reduced, unchanged }`.
- `impact_summary` — a one-line explanation of what changed.

### Sharing

Share links are read-only and require sign-in to create. Viewing a share link is public.

`POST /api/analysis/{id}/share`

Body: `{ "expires_in_days": 30 }` (1–365; omit or use `0` for no expiry).

Returns the share record plus a frontend `url` of the form `{FRONTEND_URL}/share/{token}`.

`GET /api/analysis/{id}/shares`

Lists the caller's share links for an analysis, including view counts.

`DELETE /api/shares/{token}`

Revokes a link. Revoked and expired links return `404` from the public endpoint.

`GET /api/shared/{token}`

Public. Returns `{ share, analysis, brief }` and increments the view count. No account required.

`GET /api/shared/{token}/badge.svg`

Public. Returns a self-contained SVG grade badge for embedding in a README, article, or policy page. Loading the badge does not increment the share's view count. Revoked and expired links return `404`.

### Watchlist

All watch endpoints require sign-in.

`POST /api/watches`

Body: `{ "url": "https://example.com/terms", "label": "Example", "check_interval_days": 7 }`

Creates a watch and immediately captures the first snapshot. Returns `400` for a blocked URL and enforces a 25-watch limit per account.

`GET /api/watches` — list watches with unread event counts.

`GET /api/watches/{id}` — one watch.

`PATCH /api/watches/{id}` — update `label`, `check_interval_days`, or `is_active`.

`DELETE /api/watches/{id}` — remove the watch (existing reports remain in history).

`POST /api/watches/{id}/check` — re-fetch now. Returns `{ watch, event, changed, comparison }`.

`POST /api/watches/check-all?due_only=true&limit=20` — re-check the caller's due watches.

`GET /api/watches/unread-count` — unread change/error event count.

`GET /api/watches/notifications` — returns `{ enabled, email }` for watch-change email digests.

`PATCH /api/watches/notifications` — body `{ "enabled": true }` opts the account in or out of email digests.

`GET /api/watches/{id}/events?limit=50` — event history, including the stored clause diff.

`POST /api/watches/{id}/events/seen` — mark events read.

For unattended checks, see `backend/scripts/watch_sweep.py`. Pass `--email` to send one digest per opted-in account when SMTP is configured. Without SMTP, checks still record in-app events. Alternatively set `WATCH_SCHEDULER_ENABLED=true` and the server runs the same due-watch sweep itself on an interval (single process only; see the deployment guide).

### History

`GET /api/history`

Returns a list of previous analyses.

`DELETE /api/history/{id}`

Deletes an analysis record.

### Report

`GET /api/report/{id}/pdf`

Downloads a PDF Decision Brief: grade, ranked concerns with quoted evidence, action plan, deadlines, money terms, questions, data rights, and an evidence table.

`GET /api/report/{id}/txt` and `GET /api/report/{id}/json`

The same content in plain text or structured JSON (the JSON includes the full `brief` object). All report endpoints honor owner scoping. The Results dashboard download button uses the signed-in user's saved `default_format` preference, falling back to PDF.

### Preferences

Saved report defaults are per account. They affect only UI defaults and do not change deterministic analysis output (grade, brief, or lens scores).

`GET /api/preferences/report`

Returns the signed-in user's saved defaults:

```json
{
  "default_format": "pdf",
  "rights_framework": null,
  "lens_priorities": ["privacy", "money", "disputes", "ownership", "exit"],
  "updated_at": null
}
```

`default_format` is `pdf`, `txt`, or `json`. `rights_framework` is `gdpr`, `ccpa`, `lgpd`, `pipeda`, or `null` (auto-detect the first framework found in the document). `lens_priorities` is a non-empty subset of `privacy`, `money`, `disputes`, `ownership`, `exit`, normalized to that canonical order. Requires authentication.

`PUT /api/preferences/report`

Body: `{ "default_format": "txt", "rights_framework": "pipeda", "lens_priorities": ["privacy", "money"] }`. `rights_framework` may be `null`. At least one priority is required; duplicates, unknown values, or an empty list return `422`. Returns the saved preferences with `updated_at` set.

## OpenAPI Docs

Interactive API documentation is available at `GET /docs` when the server is running.
