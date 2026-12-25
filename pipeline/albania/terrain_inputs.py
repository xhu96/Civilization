"""Sources for the Albanian tile build. Cached originals are verified against the supplied manifest."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from urllib.request import Request, urlopen
from shutil import copyfileobj
from time import sleep

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/albanian-terrain"
INPUT = ROOT / "pipeline/albania/input"
WC_BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
DEM_BASE = "https://copernicus-dem-90m.s3.amazonaws.com"
OCEAN = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_ocean.geojson"
PBF = "https://download.geofabrik.de/europe/albania/albania-260101.osm.pbf"
KOSOVO_PBF = "https://download.geofabrik.de/europe/kosovo/kosovo-260101.osm.pbf"
ASK_CODES = "https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/tab04census.px"
KEPA_WATER = (
    "https://ammk-rks.net/assets/cms/uploads/files/Publikime-raporte/ANGLISHT_WEB.pdf"
)
DEPTH = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.csv?altitude%5B(39.3):1:(43.6)%5D%5B(15.8):1:(24.4)%5D"


def fetch(url, filename=None):
    name = filename or url.rsplit("/", 1)[-1]
    path = RAW / name
    if path.exists():
        return path
    for attempt in range(3):
        try:
            with urlopen(
                Request(url, headers={"User-Agent": "AlvaCiv data builder"}), timeout=90
            ) as stream:
                with path.with_suffix(".part").open("wb") as out:
                    copyfileobj(stream, out)
            path.with_suffix(".part").replace(path)
            return path
        except OSError:
            if attempt == 2:
                raise
            sleep(2**attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record",
        action="store_true",
        help="Record SHA-256 after checking a new source revision",
    )
    args = parser.parse_args()
    RAW.mkdir(exist_ok=True, parents=True)
    tile_index = fetch(DEM_BASE + "/tileList.txt")
    valid = set(tile_index.read_text().splitlines())
    urls = [OCEAN, PBF, KOSOVO_PBF]
    for lat, lon in product((39, 42), (15, 18, 21, 24)):
        urls.append(
            f"{WC_BASE}/ESA_WorldCover_10m_2021_v200_N{lat:02}E{lon:03}_Map.tif"
        )
    for lat, lon in product(range(39, 44), range(15, 25)):
        key = f"Copernicus_DSM_COG_30_N{lat:02}_00_E{lon:03}_00_DEM"
        if key in valid:
            urls.append(f"{DEM_BASE}/{key}/{key}.tif")
    with ThreadPoolExecutor(max_workers=8) as pool:
        paths = list(pool.map(fetch, urls))
    manifest = {
        p.name: {"url": url, "sha256": checksum(p)} for p, url in zip(paths, urls)
    }
    bathymetry = fetch(DEPTH, "bathymetry-extended.csv")
    manifest[bathymetry.name] = {"url": DEPTH, "sha256": checksum(bathymetry)}
    codebook = fetch(ASK_CODES, "ask-municipality-codebook.json")
    manifest[codebook.name] = {"url": ASK_CODES, "sha256": checksum(codebook)}
    report = fetch(KEPA_WATER, "kepa-status-of-water-2020.pdf")
    manifest[report.name] = {"url": KEPA_WATER, "sha256": checksum(report)}
    record = INPUT / "terrain-manifest.json"
    if args.record:
        record.write_text(json.dumps(manifest, indent=2) + "\n")
    else:
        expected = json.loads(record.read_text())
        if manifest != expected:
            raise ValueError(
                "Tile inventory or checksum differs from the recorded revision"
            )
    print(f"Verified {len(manifest)} files.")


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


if __name__ == "__main__":
    main()
