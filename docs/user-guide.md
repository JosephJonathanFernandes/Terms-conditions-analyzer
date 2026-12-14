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
8. **Generates** a GDPR or CCPA/CPRA data-rights request letter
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
3. **Your action plan** — concrete steps such as checking an arbitration opt-out window, saving the deletion instructions, or setting a renewal reminder. Check items off as you handle them; progress is saved on your device.
4. **Dates and deadlines** — opt-out, renewal, cancellation, refund, retention, trial, and notice periods extracted from the text.
5. **Money terms** — prices, fees, penalties, and percentages found near billing language.
6. **Your data rights** — the rights described in the document and the privacy frameworks it appears to reference.
7. **Questions worth asking** — copy them into an email if you need clarification from the company.

## Generate a Data-Rights Request

If the document references GDPR or CCPA/CPRA, the brief offers **Generate a rights request**:

1. Choose GDPR (EU/UK) or CCPA/CPRA (California).
2. Optionally add your name, email, and the company name (otherwise they become placeholders).
3. Download the letter, review it, and send it through the company's privacy contact or email.

The letter cites the clauses ClauseClear found, requests access, correction, deletion, portability, and opt-out where applicable, and states the statutory response window. It is a template — review it before sending.

## Share a Brief

Signed-in users can create a **read-only share link**:

- Choose an expiry (7, 30, 90, or 365 days).
- Anyone with the link can read the brief and evidence; they do not need an account.
- The link never exposes your account details.
- Revoke it at any time from the same dialog. Revoked and expired links stop working immediately.

## Watch a Terms Page

The **Watchlist** page tracks a terms or privacy URL over time:

1. Paste the URL, add an optional label, and choose how often to re-check.
2. ClauseClear captures a baseline snapshot immediately.
3. Click **Check now** whenever you want, or run the scheduled sweep on your server.
4. When something changes, open **Changes** to see added, removed, and rewritten clauses with risk deltas and a link to the full side-by-side comparison.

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
