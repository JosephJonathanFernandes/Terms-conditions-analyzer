# ClauseClear Browser Extension

A lightweight Manifest V3 extension for Chrome and Edge. It puts ClauseClear one click away while browsing:

- **Analyze this page** opens ClauseClear with the current URL pre-filled and analysis started.
- **Legal pages linked here** scans the current page for terms, privacy, cookie, and legal links and lets you analyze any of them directly.
- **Right-click → Analyze this page with ClauseClear** works from the page or from a link.
- The app URL is configurable in the popup's **Settings** section (default `http://127.0.0.1:5173`).

The extension does not send data anywhere itself. It opens the ClauseClear frontend you configure, and all extraction and analysis stay in your ClauseClear backend.

## Package for the stores

```powershell
python extension/package_extension.py            # extension/dist/clauseclear-extension-<version>.zip
python extension/package_extension.py --check    # validate manifest + icons only
```

The zip holds only the runtime files at its root, ready to upload to the
Chrome Web Store or Edge Add-ons. Listing copy, permission justifications,
and privacy disclosures live in [`STORE.md`](./STORE.md).

## Install (unpacked)

1. Start the ClauseClear backend (`http://127.0.0.1:8000`) and frontend (`http://127.0.0.1:5173`), or use your deployed URL.
2. Open `chrome://extensions` (Chrome) or `edge://extensions` (Edge).
3. Turn on **Developer mode**.
4. Choose **Load unpacked** and select this `extension/` folder.
5. Pin ClauseClear to the toolbar, open any website, and click the icon.

If you use a different frontend address, open the popup → **Settings**, enter the URL, and click **Save**.

## How deep links work

The extension opens:

```text
{frontend_url}/?url={encoded_page_url}&autostart=1
```

The landing page reads the `url` and `autostart` query parameters, selects the URL method, and starts the normal extract → analyze → Decision Brief flow. Without `autostart=1`, the page is only pre-filled.

## Permissions

| Permission | Why it is needed |
|------------|------------------|
| `activeTab` | Read the current tab's URL and title when you click the extension icon |
| `scripting` | Scan the active page's links for terms and privacy pages, only on click |
| `storage` | Remember your configured ClauseClear frontend URL |
| `contextMenus` | Add the right-click "Analyze with ClauseClear" action |

There are no host permissions and no background network requests.

## Icons

The PNG icons are generated with the standard library only:

```powershell
python extension/generate_icons.py
```

## Files

| File | Purpose |
|------|---------|
| `manifest.json` | Manifest V3 definition |
| `popup.html` / `popup.css` / `popup.js` | Toolbar popup and link scanner |
| `background.js` | Context menu registration and deep-link opening |
| `icons/` | Generated 16/32/48/128 px icons |
| `generate_icons.py` | Reproducible icon generator |
| `package_extension.py` | Validates the manifest and builds the store zip |
| `STORE.md` | Store listing copy, permission justifications, privacy disclosures |
