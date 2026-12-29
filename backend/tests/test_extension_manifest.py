"""Static checks for the unpacked Manifest V3 browser extension."""

import importlib.util
import json
import subprocess
import sys
import zipfile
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


def _load_packager():
    spec = importlib.util.spec_from_file_location(
        "package_extension", EXTENSION_DIR / "package_extension.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_packager_validates_manifest_and_icon_sizes():
    packager = _load_packager()

    files = packager.validate()
    assert "manifest.json" in files
    assert "icons/icon128.png" in files

    manifest = packager.load_manifest()
    for size, relative in manifest["icons"].items():
        assert packager.png_size(EXTENSION_DIR / relative) == (int(size), int(size))


def test_packager_builds_clean_store_zip(tmp_path):
    output = tmp_path / "clauseclear-extension.zip"
    result = subprocess.run(
        [sys.executable, str(EXTENSION_DIR / "package_extension.py"), "--output", str(output)],
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        packaged_manifest = json.loads(archive.read("manifest.json").decode("utf-8"))

    assert set(names) == {
        "manifest.json",
        "popup.html",
        "popup.css",
        "popup.js",
        "background.js",
        "icons/icon16.png",
        "icons/icon32.png",
        "icons/icon48.png",
        "icons/icon128.png",
    }
    assert packaged_manifest["version"] == "1.0.0"
    assert not any(name.endswith((".py", ".md")) for name in names)
