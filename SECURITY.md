# Security Policy

ClauseClear treats all extracted content (URLs, uploads, pasted text) as untrusted data. We take reports of security issues seriously and appreciate responsible disclosure.

## Reporting a vulnerability

Please report suspected vulnerabilities **privately** through GitHub Security Advisories on this repository (the **Security** tab → **Report a vulnerability**). Do not open a public issue for a security problem, and do not include secrets, tokens, or private document content in any report.

If private reporting is unavailable to you, open a public issue that says only that you would like to report a security issue privately — without describing it — and a maintainer will arrange a private channel.

Please include, where you can:

- Affected component (backend API, frontend, browser extension) and version/commit
- Steps to reproduce, including any sample Terms & Conditions text needed
- Impact you observed and any suggested fix

## Supported versions

Security fixes are applied to the `main` branch. There are no separately maintained release branches; self-hosted deployments should update to the latest `main` (and run `python -m alembic upgrade head`) to receive fixes.

## Scope notes for reporters

Particularly in scope: SSRF or file-validation bypasses, cross-user data exposure (owner scoping), authentication/session flaws, stored XSS via extracted content, and extension permission misuse. The deterministic analysis engine never treats extracted text as instructions; prompt-injection via document text is in scope.

Out of scope: reports about the legal accuracy of explanations (ClauseClear is not legal advice), missing clause categories, and denial-of-service against third-party sites ClauseClear fetches at a user's request.

## Operational guidance

See `docs/threat-model.md` for the threat model and `docs/deployment.md` for the production security checklist (secret key, HTTPS, CORS restrictions, retention). Never commit `.env` files, tokens, or database files.
