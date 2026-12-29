# ClauseClear — User Guide

## What ClauseClear Does

ClauseClear helps you understand Terms & Conditions, Privacy Policies, and other legal documents before you accept them. It:

1. **Extracts** the actual legal text from a website URL, PDF, DOCX, or TXT file
2. **Detects** 21 types of legal clauses (data collection, payment terms, arbitration, etc.)
3. **Assesses risk** for each clause (LOW, MEDIUM, HIGH, CRITICAL)
4. **Simplifies** complex legal language into plain English
5. **Answers your questions** about the document with cited sources
6. **Summarizes** everything as a Decision Brief with a grade, action plan, deadlines, and money terms
7. **Compares** two versions of a document to show exactly what changed
8. **Generates** a GDPR, CCPA/CPRA, LGPD, or PIPEDA data-rights request letter
9. **Shares** a read-only brief with a revocable link
10. **Watches** a terms page and alerts you when it changes

> ⚠️ **Important**: ClauseClear provides informational explanations only. This is **not legal advice**. Consult a qualified attorney for legal interpretation.

## Getting Started

### 1. Open the Application

Navigate to `http://localhost:5173` (or your deployed URL).

### 2. Choose an Input Method

You can analyze a document three ways:

| Method | Best For |
|--------|----------|
| **Website URL** | Terms & Conditions or Privacy Policy hosted online |
| **Upload Document** | PDF, DOCX, or TXT files you already have |
| **Paste Text** | Copy/paste text directly |

### 3. Start Analysis

After providing your document, click "Analyze" to extract and process the text.

### 4. Review Results

The results dashboard shows:

- **Decision Brief**: A transparent grade and verdict, the concerns that matter most, and a practical action plan
- **Risk Distribution**: How many clauses are LOW/MEDIUM/HIGH/CRITICAL
- **Clause Explorer**: Every detected clause with original text, simplified explanation, and risk level
- **Charts**: Visual breakdown of risk levels and clause categories

## Using the Decision Brief

The brief is designed to answer three questions: *Is this okay? What should I worry about? What should I do?*

1. **Grade and verdict** — a 0–100 score and letter grade derived from the clauses that were actually found. The grade is a reading aid, not a legal opinion.
2. **What matters most** — up to five concerns, each with a quoted clause, a plain-English explanation, and a recommended action.
3. **Risks that compound** — optional cross-clause warnings that only appear when clauses read together create a bigger problem (for example mandatory arbitration plus a liability cap). Each flag cites the clauses that triggered it so you can check the reasoning yourself.
4. **Priority lens** — the same clause evidence re-weighted around what you care about: privacy, money, disputes, ownership, or exit. Toggle priorities on and off to see a score, status, and strongest clause for each. The document's overall grade is unchanged.
5. **Your action plan** — concrete steps such as checking an arbitration opt-out window, saving the deletion instructions, or setting a renewal reminder. Check items off as you handle them; progress is saved on your device.
6. **Dates and deadlines** — opt-out, renewal, cancellation, refund, retention, trial, and notice periods extracted from the text. Use **Add to calendar** to download them as an `.ics` file with reminders.
7. **Money terms** — prices, fees, penalties, and percentages found near billing language.
8. **Your data rights** — the rights described in the document and the privacy frameworks it appears to reference.
9. **Questions worth asking** — copy them into an email if you need clarification from the company.
10. **Terms Receipt** — download a signed JSON snapshot of this analysis and verify it later at **Verify a Terms Receipt** (also linked in the footer).

## Save and Verify a Terms Receipt

Use a Terms Receipt when you want a record of what the terms said when you reviewed them:

1. In the Decision Brief, click **Download receipt (JSON)**.
2. The file records the source, grade, score, clause count, top categories, a SHA-256 hash of the analyzed text, and an HMAC-SHA256 signature from the ClauseClear server that issued it.
3. To check a receipt later, open **Verify a Terms Receipt** (footer link) or `/verify`, paste the JSON or load the file, and click **Verify receipt**. No account is needed.
4. A verified receipt confirms the analysis summary was issued by this ClauseClear server and its signed fields have not been edited. It does not prove the underlying website never changed; it proves what was analyzed.

## Generate a Data-Rights Request

If the document references a privacy framework, or describes data rights, the brief offers **Generate a rights request**:

1. Choose GDPR (EU/UK), CCPA/CPRA (California), LGPD (Brazil), or PIPEDA (Canada). The dialog defaults to the first framework detected in the document, or your saved default framework from **Preferences** if you set one.
2. Optionally add your name, email, and the company name (otherwise they become placeholders).
3. Download the letter, review it, and send it through the company's privacy contact or email.

The letter cites the clauses ClauseClear found, requests access, correction, deletion, portability, and opt-out where applicable, and states the statutory response window: one month for GDPR, 45 days for CCPA/CPRA, 15 days for LGPD confirmation and access, and 30 days for PIPEDA (with a possible 30-day extension notice). LGPD letters address the data protection officer (encarregado) and ANPD; PIPEDA letters address the Privacy Officer and the Office of the Privacy Commissioner of Canada. The templates are in English; translate the letter if you prefer to send it in Portuguese or French. It is a template — review it before sending.

## Ask the Company to Change Its Terms

The brief also offers **Ask the company to change these terms**. This is a negotiation letter rather than a statutory request:

- It quotes the clauses that matter most and maps each one to a concrete ask (for example, remove mandatory arbitration or add an opt-out to data sharing).
- Add your name, email, and company name if you want them filled in.
- Review it before sending. It is a starting point for a conversation, not legal advice.

When the brief detects contact details — privacy emails, a postal address, or the company name from the source URL — they appear under **Who to contact** so you can send the letter.

## Share a Brief

Signed-in users can create a **read-only share link**:

- Choose an expiry (7, 30, 90, or 365 days).
- Anyone with the link can read the brief and evidence; they do not need an account.
- The link never exposes your account details.
- Revoke it at any time from the same dialog. Revoked and expired links stop working immediately.
- Each live link shows a preview of its **grade badge**. Click **Copy badge embed** to copy Markdown that displays the badge and links to the shared report. Badge loads do not count as report views.

## Watch a Terms Page

The **Watchlist** page tracks a terms or privacy URL over time:

1. Paste the URL, add an optional label, and choose how often to re-check.
2. ClauseClear captures a baseline snapshot immediately.
3. Click **Check now** whenever you want. Depending on how your ClauseClear server is set up, due watches are also checked automatically in the background (hosted scheduler) or by the operator's scheduled sweep.
4. When something changes, open **Changes** to see added, removed, and rewritten clauses with risk deltas and a link to the full side-by-side comparison.

To get updates by email, turn on **Email me when watched terms change**. ClauseClear sends one digest per check to your account email when the server has SMTP configured and the sweep runs with email enabled (the scheduled sweep's `--email` flag or the hosted scheduler's `WATCH_SCHEDULER_EMAIL`). In-app notifications always work even without email.

## Browser Extension

The optional Chrome/Edge extension lets you analyze a page without copying its URL:

- Click the toolbar icon and choose **Analyze this page**, or pick one of the detected terms/privacy links.
- Right-click a page or link and choose **Analyze this page with ClauseClear**.
- Set your ClauseClear app URL under **Settings** if you do not use `http://127.0.0.1:5173`.

See [`extension/README.md`](../extension/README.md) for installation and permissions.

## Understanding Risk Levels

| Level | Meaning |
|-------|---------|
| **LOW** | Standard clause, minimal concern |
| **MEDIUM** | Notable terms worth reviewing |
| **HIGH** | Significant terms that may affect your rights |
| **CRITICAL** | Very concerning terms requiring close attention |

Risk levels are determined by the clause's wording, scope, exceptions, and context — not just by the category. Every risk assessment includes a rationale explaining why it was assigned.

## Ask Your Terms

Use the Q&A feature to ask specific questions:

- "Can they sell my data?"
- "Can I delete my account?"
- "Will my subscription renew automatically?"
- "Do I get a refund if I cancel?"

Answers are **grounded in the document** with citations to specific clauses. If the document doesn't specify something, ClauseClear will tell you.

## Compare Documents

Choose two saved analyses to see:
- **Added clauses** — new terms in the later version
- **Removed clauses** — terms that disappeared
- **Rewritten clauses** — same topic, changed wording, with a similarity score and risk delta

The comparison also reports whether risk went up or down and explains the practical impact (billing, data sharing, account access, liability, and so on).

## Export Reports

Download the Decision Brief as PDF, TXT, or JSON. Exports include:
- The grade, verdict, and ranked concerns with quoted evidence
- The action plan, deadlines, and money terms
- Questions to ask, data rights, and positives
- The full evidence table of detected clauses
- The disclaimer (not legal advice)

Signed-in users can pick PDF, TXT, or JSON as the default export format in **Preferences**.

## Save Report Preferences

Signed-in users can save defaults that apply whenever they review or export a Decision Brief. Open **Preferences** in the navigation bar (or go to `/preferences`):

- **Default export format**: choose PDF, TXT, or JSON. The Results dashboard download button shows and downloads that format (for example **Download TXT**). Signed-out visitors always get PDF.
- **Default rights framework**: choose GDPR, CCPA/CPRA, LGPD, or PIPEDA to pre-select that framework in the **Generate a rights request** dialog. Keep **Auto-detect from the document** to use the first framework detected in the document. Picking another framework in the dialog still works for that letter.
- **Default priority lens**: choose the priorities that should start selected in the Priority lens. At least one stays selected. Toggling other priorities on the brief still works without changing your saved defaults.

Click **Save preferences** to store them to your account. Preferences only choose defaults: they do not change the deterministic grade, ranked concerns, or lens scores. Read-only shared briefs never load them.

## Accounts & Sign-in

ClauseClear can be used without an account, but signing in gives you a private, persistent workspace:

- **Create an account** with an email and a password of at least 8 characters.
- **Sign in with Google or GitHub** when the deployment has OAuth configured.
- Your documents and analyses are linked to your account and are not visible to other users.
- The **History**, **Documents**, and **Watchlist** pages require sign-in.
- **Share links** require sign-in to create, but anyone can open one.
- Use **Sign out** in the navigation bar to end your session.

## History & Document Management

Sign in to access these features:

- View all previous analyses
- Reopen any past analysis
- Export documents (TXT, JSON, PDF)
- Delete documents you no longer need

> Documents are subject to a retention policy. By default, uploaded documents are eligible for deletion after 30 days.

## Tips for Best Results

- **PDFs**: Text-based PDFs work best. Scanned/image-based PDFs are processed using OCR (if Tesseract is installed). Without Tesseract, scanned PDFs will show a warning but no text will be extracted.
- **Websites**: Some sites block automated extraction or require JavaScript. If extraction fails, try pasting the text manually.
- **Long documents**: Very large documents are truncated to 200,000 characters for performance.
