#!/usr/bin/env python3
"""Build a Kodi install ZIP containing Jexflow and its Python dependencies."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parent
ADDON_ID = "script.module.jexflow"
JEXFLOW_VERSION_FILE = ROOT / "jexflow-version.txt"
JEXFLOW_RELEASE_API = (
    "https://api.github.com/repos/detobel36/Jexflow/releases/tags/v{version}"
)
BUILD_DIR = ROOT / "build" / ADDON_ID
DIST_DIR = ROOT / "dist"
RELEASE_TAG_PATTERN = re.compile(r"v(?P<version>\d+\.\d+\.\d+)")


def addon_version(addon: ElementTree.Element) -> str:
    """Use a release tag version in CI, or addon.xml's version for local builds."""
    release_tag = os.environ.get("GITHUB_REF_NAME")
    if release_tag is not None:
        match = RELEASE_TAG_PATTERN.fullmatch(release_tag)
        if not match:
            raise SystemExit(
                f"Release tag must use the format v<major>.<minor>.<patch>; got {release_tag!r}."
            )
        return match.group("version")

    version = addon.attrib.get("version")
    if not version:
        raise SystemExit(f"{ROOT / 'addon.xml'} must declare an add-on version.")
    return version


def download_jexflow_wheel(destination: Path) -> Path:
    """Download the pinned Jexflow wheel from its GitHub release."""
    version = JEXFLOW_VERSION_FILE.read_text(encoding="utf-8").strip()
    if not version:
        raise SystemExit(f"{JEXFLOW_VERSION_FILE} must contain a Jexflow release version.")

    request = urllib.request.Request(
        JEXFLOW_RELEASE_API.format(version=version),
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{ADDON_ID}-build",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            release = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise SystemExit(f"Could not fetch Jexflow release v{version}: {error}") from error

    if release.get("tag_name") != f"v{version}":
        raise SystemExit(
            f"Expected Jexflow release v{version}, got {release.get('tag_name')!r}."
        )

    wheels = [
        asset
        for asset in release.get("assets", [])
        if asset.get("name", "").startswith("jexflow-")
        and asset.get("name", "").endswith("-py3-none-any.whl")
    ]
    if len(wheels) != 1:
        raise SystemExit(
            f"Expected one pure-Python Jexflow wheel in release v{version}; "
            f"found {len(wheels)}."
        )

    asset = wheels[0]
    if Path(asset["name"]).name != asset["name"]:
        raise SystemExit("Jexflow release contains an invalid wheel filename.")
    try:
        wheel_request = urllib.request.Request(
            asset["browser_download_url"],
            headers={"User-Agent": f"{ADDON_ID}-build"},
        )
        with urllib.request.urlopen(wheel_request, timeout=60) as response:
            wheel_bytes = response.read()
    except (KeyError, urllib.error.URLError, TimeoutError) as error:
        raise SystemExit(
            f"Could not download {asset.get('name', 'Jexflow wheel')}: {error}"
        ) from error

    expected_digest = asset.get("digest")
    if not expected_digest or not expected_digest.startswith("sha256:"):
        raise SystemExit(f"Jexflow release does not provide a SHA-256 digest for {asset['name']}.")
    actual_digest = hashlib.sha256(wheel_bytes).hexdigest()
    if actual_digest != expected_digest[len("sha256:"):]:
        raise SystemExit(f"SHA-256 verification failed for {asset['name']}.")

    wheel_path = destination / asset["name"]
    wheel_path.write_bytes(wheel_bytes)
    try:
        with zipfile.ZipFile(wheel_path) as wheel:
            if "jexflow/__init__.py" not in wheel.namelist():
                raise SystemExit(f"{asset['name']} does not contain the Jexflow package.")
    except zipfile.BadZipFile as error:
        raise SystemExit(f"Downloaded Jexflow wheel is invalid: {error}") from error
    return wheel_path


def main() -> None:
    """Build the addon ZIP using the pinned Jexflow release and Python dependencies."""
    if sys.version_info < (3, 8):
        raise SystemExit(
            "Build with Python 3.8 or newer; "
            f"current interpreter is {sys.version_info.major}.{sys.version_info.minor}."
        )

    addon_xml = ROOT / "addon.xml"
    addon = ElementTree.parse(addon_xml).getroot()
    if addon.attrib.get("id") != ADDON_ID:
        raise SystemExit(f"{addon_xml} must declare add-on id {ADDON_ID}.")
    version = addon_version(addon)
    addon.set("version", version)

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    lib_dir = BUILD_DIR / "lib"
    lib_dir.mkdir(parents=True)

    for filename in ("README.md", "LICENSE.md"):
        shutil.copy2(ROOT / filename, BUILD_DIR / filename)
    ElementTree.ElementTree(addon).write(
        BUILD_DIR / "addon.xml", encoding="UTF-8", xml_declaration=True
    )

    with tempfile.TemporaryDirectory(prefix="jexflow-wheel-") as temporary_directory:
        wheel_path = download_jexflow_wheel(Path(temporary_directory))
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-cache-dir",
                "--no-deps",
                "--target",
                str(lib_dir),
                str(wheel_path),
            ],
            check=True,
        )

    environment = os.environ.copy()
    # pyrsistent's pure-Python implementation keeps the ZIP portable.
    environment["PYRSISTENT_SKIP_EXTENSION"] = "1"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-cache-dir",
            "--no-compile",
            "--no-deps",
            "--no-binary=pyrsistent",
            "--target",
            str(lib_dir),
            "-r",
            str(ROOT / "requirements-bundle.txt"),
        ],
        check=True,
        env=environment,
    )

    native_extensions = [
        path for path in lib_dir.rglob("*") if path.suffix.lower() in {".so", ".pyd"}
    ]
    if native_extensions:
        names = ", ".join(str(path.relative_to(lib_dir)) for path in native_extensions)
        raise SystemExit(f"The portable Kodi ZIP cannot contain native extensions: {names}")

    DIST_DIR.mkdir(exist_ok=True)
    archive_path = DIST_DIR / f"{ADDON_ID}-{version}.zip"
    if archive_path.exists():
        archive_path.unlink()
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(BUILD_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(BUILD_DIR.parent))

    print(f"Created {archive_path}")


if __name__ == "__main__":
    main()
