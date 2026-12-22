#!/usr/bin/env python3
"""Build a Kodi install ZIP containing Jexflow and its Python dependencies."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parent
ADDON_ID = "script.module.jexflow"
VERSION = "0.1.0"
BUILD_DIR = ROOT / "build" / ADDON_ID
DIST_DIR = ROOT / "dist"


def main() -> None:
    """Build the addon ZIP using Python 3.8 or newer."""
    if sys.version_info < (3, 8):
        raise SystemExit(
            "Build with Python 3.8 or newer; "
            f"current interpreter is {sys.version_info.major}.{sys.version_info.minor}."
        )

    addon_xml = ROOT / "addon.xml"
    addon = ElementTree.parse(addon_xml).getroot()
    if addon.attrib.get("id") != ADDON_ID or addon.attrib.get("version") != VERSION:
        raise SystemExit(f"{addon_xml} must declare {ADDON_ID} version {VERSION}.")

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    lib_dir = BUILD_DIR / "lib"
    lib_dir.mkdir(parents=True)

    shutil.copytree(
        ROOT / "jexflow",
        lib_dir / "jexflow",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    for filename in ("addon.xml", "README.md", "LICENSE.md"):
        shutil.copy2(ROOT / filename, BUILD_DIR / filename)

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
    archive_path = DIST_DIR / f"{ADDON_ID}-{VERSION}.zip"
    if archive_path.exists():
        archive_path.unlink()
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(BUILD_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(BUILD_DIR.parent))

    print(f"Created {archive_path}")


if __name__ == "__main__":
    main()
