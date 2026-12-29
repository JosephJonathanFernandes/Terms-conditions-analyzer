# Store listing — ClauseClear browser extension

Everything needed to submit the extension to the Chrome Web Store and Edge
Add-ons. Submission itself needs a publisher account at each store (outside
this repo); the package and copy below are ready to upload.

## Build the package

```powershell
python extension/package_extension.py            # writes extension/dist/clauseclear-extension-<version>.zip
python extension/package_extension.py --check    # validate only
```

The zip contains just the runtime files (`manifest.json`, popup, background
service worker, icons) at the archive root — no dev scripts or docs. Bump
`version` in `manifest.json` for every submission.

## Listing copy

- **Name:** ClauseClear
- **Summary (≤132 chars):** Understand the Terms & Conditions or Privacy Policy on the page you're visiting — risk grade, key clauses, and what to do next.
- **Category:** Productivity (or Tools)
- **Detailed description:**

> Before you click "I agree", see what you're agreeing to. ClauseClear analyzes
> the Terms & Conditions or Privacy Policy of the page you are visiting and
> opens a clear Decision Brief in your browser: a transparent risk grade, the
> clauses that matter most with quoted evidence, deadlines and money terms,
> the data rights you can exercise, and concrete next steps.
>
> Click the toolbar icon to analyze the current page, pick directly from the
> legal links found on the page (Terms, Privacy, Cookies), or right-click any
> page or link. Detection is deterministic and rule-based — no data is read by
> the extension itself; it opens the ClauseClear app you configure and keeps
> extraction and analysis there.
>
> ClauseClear provides informational explanations only and is not legal advice.

- **Single purpose:** Start a ClauseClear analysis of the current page or a link on it by opening the configured ClauseClear app with that URL.
- **Language:** English

## Permission justifications (for store review forms)

| Permission | Justification |
|------------|---------------|
| `activeTab` | Reads the current tab's URL/title only when the user clicks the extension icon, to pre-fill that page in ClauseClear. |
| `scripting` | Scans the active page for terms/privacy links only after the user opens the popup, to offer them for analysis. |
| `storage` | Stores the user's configured ClauseClear app URL in `chrome.storage.local`. Nothing else is stored. |
| `contextMenus` | Adds an "Analyze with ClauseClear" entry to the right-click menu for pages and links. |

There are **no host permissions** and the extension makes **no network
requests of its own**: it opens the user-configured ClauseClear frontend URL
in a tab. It asks for no remote code.

## Privacy practices disclosures

- **Data collected by the extension:** none. The page URL and legal-link URLs
  are read locally and passed as query parameters to the ClauseClear app URL
  the user configured (default `http://127.0.0.1:5173`).
- **Data transmitted to third parties:** none by the extension itself.
- **Trigger for the permissions:** each permission is used only in response to
  an explicit user action (clicking the icon, opening the popup, or using the
  context menu).

## Screenshots checklist

Capture at 1280×800 (Chrome) / 1280×800 or larger (Edge), showing real,
non-personal content:

1. Toolbar popup open on a sample terms page, legal links listed.
2. The Decision Brief result for that page (grade, top concerns).
3. Popup Settings showing the app URL field.
4. (Optional) Right-click menu with "Analyze with ClauseClear".

Use a demo/self-hosted ClauseClear instance with public sample terms; never
screenshot a signed-in account, email address, or private document.

## Submission steps

1. `python extension/package_extension.py` and upload the zip.
2. Paste the listing copy and permission justifications above; answer the
   privacy/data-use questionnaire per the disclosures above.
3. Upload the screenshots.
4. Chrome: follow the Web Store developer dashboard review (new accounts may
   face a one-time verification step and publication delay).
5. Edge: upload the same zip in Partner Center; the same manifest and listing
   apply. Keep the Edge and Chrome version numbers in sync.
