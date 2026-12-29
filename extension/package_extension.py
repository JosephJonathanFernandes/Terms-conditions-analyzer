"""Build a store-ready zip of the ClauseClear browser extension.

Usage:
    python extension/package_extension.py [--check] [--output PATH]

Validates the manifest (Manifest V3, referenced files present, icon PNG
dimensions matching the manifest) and writes a zip containing only the
runtime files at the archive root, as the Chrome Web Store and Edge
Add-ons expect. Standard library only; the output defaults to
``extension/dist/clauseclear-extension-<version>.zip`` (gitignored).
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

RUNTIME_FILES = (
    "manifest.json",
    "popup.html",
    "popup.css",
    "popup.js",
    "background.js",
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_size(path: Path) -> tuple[int, int]:
    """Return the (width, height) of a PNG from its IHDR header."""
    data = path.read_bytes()
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError(f"not a PNG file: {path}")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def load_manifest(root: Path = ROOT) -> dict:
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"manifest.json not found in {root}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("manifest_version") != 3:
        raise ValueError("extension must be Manifest V3")
    if not manifest.get("version"):
        raise ValueError("manifest is missing a version")
    return manifest


def referenced_files(manifest: dict) -> list[str]:
    referenced = [
        manifest["action"]["default_popup"],
        manifest["background"]["service_worker"],
    ]
    referenced.extend(manifest.get("icons", {}).values())
    referenced.extend(manifest.get("action", {}).get("default_icon", {}).values())
    return referenced


def validate(root: Path = ROOT, manifest: dict | None = None) -> list[str]:
    """Check every referenced file exists and icon dimensions match."""
    manifest = manifest or load_manifest(root)
    for relative in referenced_files(manifest):
        if not (root / relative).is_file():
            raise ValueError(f"manifest references a missing file: {relative}")
    icons = {**manifest.get("icons", {}), **manifest.get("action", {}).get("default_icon", {})}
    for size, relative in icons.items():
        width, height = png_size(root / relative)
        if (width, height) != (int(size), int(size)):
            raise ValueError(
                f"icon {relative} is {width}x{height}, expected {size}x{size}"
            )
    for relative in RUNTIME_FILES:
        if not (root / relative).is_file():
            raise ValueError(f"runtime file missing: {relative}")
    return sorted(set(referenced_files(manifest)) | set(RUNTIME_FILES))


def build_zip(output: Path, root: Path = ROOT) -> Path:
    manifest = load_manifest(root)
    files = validate(root, manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            archive.write(root / relative, relative)
    return output


def default_output(root: Path = ROOT) -> Path:
    version = load_manifest(root)["version"]
    return root / "dist" / f"clauseclear-extension-{version}.zip"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="zip path (default: extension/dist/)")
    parser.add_argument("--check", action="store_true", help="validate only; do not write a zip")
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest()
        files = validate(manifest=manifest)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"extension validation failed: {exc}", file=sys.stderr)
        return 1

    if args.check:
        print(f"extension OK: version {manifest['version']}, {len(files)} files")
        return 0

    output = (args.output or default_output()).resolve()
    build_zip(output)
    print(f"wrote {output} ({len(files)} files, version {manifest['version']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
