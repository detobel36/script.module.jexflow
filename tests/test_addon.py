from __future__ import annotations

from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def test_addon_declares_only_kodi_provided_python_dependency() -> None:
    addon = ET.parse(ROOT / "addon.xml").getroot()
    imports = {item.attrib["addon"]: item.attrib.get("version") for item in addon.findall("./requires/import")}

    assert imports == {"xbmc.python": "3.0.0"}
    assert sys.version_info >= (3, 8)


def test_runtime_dependencies_are_bundled_and_do_not_include_lxml() -> None:
    requirements = {
        line.split("==", maxsplit=1)[0].lower().replace("_", "-")
        for line in (ROOT / "requirements-bundle.txt").read_text().splitlines()
        if line and not line.startswith("#")
    }

    assert {"httpx", "htmlement", "elementpath", "jsonschema"} <= requirements
    assert "lxml" not in requirements


def test_jexflow_release_is_pinned_separately_from_addon_version() -> None:
    assert (ROOT / "jexflow-version.txt").read_text().strip()
    assert not (ROOT / "jexflow").exists()
