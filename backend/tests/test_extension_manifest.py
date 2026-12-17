"""Static checks for the unpacked Manifest V3 browser extension."""

import json
from pathlib import Path

EXTENSION_DIR = Path(__file__).resolve().parents[2] / "extension"


def test_manifest_v3_references_existing_files():
    manifest = json.loads((EXTENSION_DIR / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["manifest_version"] == 3
    assert manifest["name"] == "ClauseClear"
    assert manifest["action"]["default_popup"] == "popup.html"
    assert set(manifest["permissions"]) >= {"activeTab", "scripting", "storage", "contextMenus"}

    referenced = [
        manifest["action"]["default_popup"],
        manifest["background"]["service_worker"],
        *manifest["icons"].values(),
        *manifest["action"]["default_icon"].values(),
    ]
    for relative in referenced:
        assert (EXTENSION_DIR / relative).is_file(), relative

    popup = (EXTENSION_DIR / "popup.html").read_text(encoding="utf-8")
    assert 'src="popup.js"' in popup
    assert 'href="popup.css"' in popup

    background = (EXTENSION_DIR / manifest["background"]["service_worker"]).read_text(
        encoding="utf-8"
    )
    assert "autostart=1" in background

    popup_script = (EXTENSION_DIR / "popup.js").read_text(encoding="utf-8")
    assert "autostart=1" in popup_script
    assert "collectLegalLinks" in popup_script
