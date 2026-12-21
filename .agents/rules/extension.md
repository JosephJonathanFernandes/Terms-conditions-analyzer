---
trigger: glob
globs: "extension/*.js, extension/**/*.js, extension/manifest.json"
description: "ClauseClear browser extension constraints: Manifest V3, no host permissions, no remote code, and the deep-link contract."
---

# Browser extension (Manifest V3)

- Chrome/Edge MV3 only. No background network requests, no remote code, no `eval`, no inline scripts: popup JS stays in `popup.js`.
- Permissions stay minimal: `activeTab`, `scripting`, `storage`, `contextMenus`. No host permissions.
- The extension never analyzes anything itself. It opens `{frontend_url}/?url=<encoded>&autostart=1`; keep that contract aligned with `frontend/src/pages/LandingPage.tsx`.
- User settings live in `chrome.storage`; the app URL defaults to `http://127.0.0.1:5173`.
- Icons are generated, not hand-edited: `python extension/generate_icons.py`.
- `backend/tests/test_extension_manifest.py` asserts the manifest references; update it when files or permissions change.
- Test manually via `chrome://extensions` → Developer mode → Load unpacked → `extension/`.
