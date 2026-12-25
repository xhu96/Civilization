"""Stage the public static atlas for hosting under any URL path."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from .core.paths import ROOT, WEB

DIST = ROOT / "dist"
SITE = DIST / "site"
ATTRIBUTION_NAME = "ATTRIBUTION.txt"
PUBLIC_ROOT_FILES = ("index.html", "og-image.png", "challenge-service.json")
PUBLIC_TREES = {
    "css": {".css"},
    "data": {".json"},
    "img": {".avif", ".gif", ".ico", ".jpeg", ".jpg", ".png", ".svg", ".webp"},
    "js": {".js", ".json"},
}
PRIVATE_NAMES = {"__pycache__", "cache", "dev", "local", "private", "tmp"}
DATA_LICENSES = ("CC-BY-4.0.txt", "Copernicus-DEM-license.pdf", "ODbL-1.0.txt", "Lucide.txt")
ATTRIBUTION = """AlvaCiv credits and data terms

USciv code, procedural artwork and icons © 2026 Andrej Karpathy (MIT).
https://karpathy.ai/usaciv/
See LICENSE for the full MIT notice.

The AlvaCiv eagle was redrawn in black and gold on red. The earlier icon
was cropped and recolored. Both reference Albanian Eagle.svg.
Albanian State, CC BY 3.0.
https://commons.wikimedia.org/wiki/File:Albanian_Eagle.svg
https://creativecommons.org/licenses/by/3.0/

© OpenStreetMap contributors. OpenStreetMap-derived data are under ODbL 1.0.
https://www.openstreetmap.org/copyright
See licenses/ODbL-1.0.txt.

Interface icons from Lucide 0.460.0 (ISC and MIT). See licenses/Lucide.txt.

© ESA WorldCover project 2021. Contains modified Copernicus Sentinel data
(2021) processed by ESA WorldCover consortium. See licenses/CC-BY-4.0.txt.

Copernicus DEM contains modified Copernicus data. Produced using Copernicus
WorldDEM-90 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018
provided under COPERNICUS by the European Union and ESA. All rights reserved.
See licenses/Copernicus-DEM-license.pdf.

Population grids from the European Commission Joint Research Centre,
GHS-POP R2023A, CC BY 4.0. Bathymetry from NOAA ETOPO1 and contextual boundaries
from Natural Earth.

Statistical processing and visualization by AlvaCiv, based on published data
from INSTAT, ASK and other catalogued sources.

The atlas Almanac and data/sources.json list individual data producers,
publications, attribution and applicable terms. Each source retains its own terms.
"""


def public_files(directory: Path, suffixes: set[str]):
    for child in sorted(directory.iterdir()):
        if child.name.startswith(".") or child.name.casefold() in PRIVATE_NAMES or child.is_symlink():
            continue
        if child.is_dir():
            yield from public_files(child, suffixes)
        elif child.is_file() and child.suffix.casefold() in suffixes:
            yield child


def check_content() -> None:
    required_files = (
        *(WEB / name for name in PUBLIC_ROOT_FILES),
        WEB / "css/style.css",
        WEB / "css/shell.css",
        WEB / "css/round.css",
        WEB / "img/alvaciv.svg",
        WEB / "js/main.js",
        WEB / "data/cities.json",
        WEB / "data/world.json",
        WEB / "data/sources.json",
        WEB / "data/challenge-places.json",
        ROOT / "LICENSE",
        *(ROOT / "docs/licenses" / name for name in DATA_LICENSES),
    )
    required_dirs = (WEB, ROOT / "docs", ROOT / "docs/licenses", *(WEB / tree for tree in PUBLIC_TREES))
    invalid = [path for path in required_dirs if path.is_symlink() or not path.is_dir()]
    invalid.extend(path for path in required_files if path.is_symlink() or not path.is_file())
    if invalid:
        paths = ", ".join(path.relative_to(ROOT).as_posix() for path in invalid)
        raise SystemExit(f"Cannot package missing or linked paths: {paths}")
    try:
        config = json.loads((WEB / "challenge-service.json").read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        config = None
    if config != {"api": None}:
        raise SystemExit('Expected static challenge-service.json to contain {"api":null}')


def cmd_package() -> None:
    check_content()
    if DIST.is_symlink() or SITE.is_symlink():
        raise SystemExit("Cannot package through a dist or dist/site symbolic link")
    if SITE.exists() and (not SITE.is_dir() or not (SITE / ATTRIBUTION_NAME).is_file()):
        raise SystemExit("Cannot replace an existing dist/site that was not staged by this command")
    DIST.mkdir(exist_ok=True)

    with TemporaryDirectory(prefix=".package-", dir=DIST) as work:
        stage = Path(work) / "site"
        stage.mkdir()
        for name in PUBLIC_ROOT_FILES:
            shutil.copyfile(WEB / name, stage / name)
        for tree, suffixes in PUBLIC_TREES.items():
            for source in public_files(WEB / tree, suffixes):
                target = stage / source.relative_to(WEB)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")
        (stage / "licenses").mkdir()
        for name in DATA_LICENSES:
            shutil.copyfile(ROOT / "docs/licenses" / name, stage / "licenses" / name)
        (stage / ATTRIBUTION_NAME).write_text(ATTRIBUTION, encoding="utf-8", newline="\n")
        (stage / ".nojekyll").touch()

        previous = Path(work) / "previous"
        if SITE.exists():
            SITE.rename(previous)
        try:
            stage.rename(SITE)
        except OSError:
            if previous.exists() and not SITE.exists():
                previous.rename(SITE)
            raise

    print(f"Static atlas staged in {SITE.relative_to(ROOT)}/")
