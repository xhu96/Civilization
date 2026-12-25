"""GHS-POP R2023A on the occupied atlas hexes. Run --refresh to rebuild the pinned extract."""
import argparse
import hashlib
import io
import json
import math
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

from .geo import GRID, lonlat
from .output import OUTPUT

INPUT = Path(__file__).parent / "input"
SNAPSHOT = INPUT / "statistics/ghs-pop-1975-2020.json"
YEARS = list(range(1975, 2021, 5))
HOME = "https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php"
DOI = "https://doi.org/10.2905/2ff68a52-5b5b-4a22-8f40-c41da8332cfe"
LANDING = "https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php"
URL = ("https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/"
       "GHS_POP_E{year}_GLOBE_R2023A_54009_1000/V1-0/tiles/"
       "GHS_POP_E{year}_GLOBE_R2023A_54009_1000_V1_0_R{row}_C{col}.zip")
WEST_M, NORTH_M = -18_041_000, 9_000_000


def save(path, data):
    part = path.with_suffix(".part")
    part.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
    part.replace(path)


def source():
    return dict(id="jrc_ghs_pop", title="GHS-POP R2023A · population density through time",
                publisher="European Commission, Joint Research Centre · Schiavina, Freire, Carioli & MacManus",
                homepage=LANDING, doi=DOI, vintage="1975–2020 · five-year epochs, R2023A", license="CC BY 4.0",
                licenseUrl="https://creativecommons.org/licenses/by/4.0/",
                description="Modelled residents on the 1 km equal-area grid. AlvaCiv takes an area-weighted "
                            "mean within each country's portion of the hex. Missing raster cells are excluded. "
                            "These are gridded estimates, including in census years.",
                used_for=["Historical population density lens"], files=json.loads(SNAPSHOT.read_text())["files"])


def pixel_weights(world, cells):
    import numpy as np
    import shapely
    from pyproj import Transformer
    from shapely.geometry import Polygon, shape

    boundaries = {}
    for code, name in (("AL", "municipalities.geojson"), ("XK", "kosovo-municipalities.geojson")):
        features = json.loads((INPUT / name).read_text())["features"]
        boundaries[code] = shapely.union_all([shapely.make_valid(shape(f["geometry"])) for f in features])
        shapely.prepare(boundaries[code])
    project = Transformer.from_crs("EPSG:4326", "ESRI:54009", always_xy=True)
    polys, indices, columns, rows = [], [], [], []
    corners = [(GRID.radius * math.cos(math.radians(60 * k - 90)),
                GRID.radius * math.sin(math.radians(60 * k - 90))) for k in range(6)]
    for pos, cell in enumerate(cells):
        x, y = GRID.center(*GRID.col_row(cell))
        poly = Polygon([lonlat(x + dx, y + dy) for dx, dy in corners])
        country = boundaries[world["states"][world["owner"][cell]]["country"]]
        if not country.covers(poly):
            poly = poly.intersection(country)
        poly = shapely.transform(poly, project.transform, interleaved=False)
        polys.append(poly)
        if poly.is_empty:
            continue
        left, bottom, right, top = poly.bounds
        for row in range(math.floor((NORTH_M - top) / 1000), math.ceil((NORTH_M - bottom) / 1000)):
            for col in range(math.floor((left - WEST_M) / 1000), math.ceil((right - WEST_M) / 1000)):
                rows.append(row)
                columns.append(col)
                indices.append(pos)
    indices, rows, columns = map(np.array, (indices, rows, columns))
    x, y = WEST_M + columns * 1000, NORTH_M - rows * 1000
    squares = shapely.box(x, y - 1000, x + 1000, y)
    weights = shapely.area(shapely.intersection(np.asarray(polys)[indices], squares)) / 1_000_000
    valid = weights > 0
    return indices[valid], rows[valid], columns[valid], weights[valid]


def tile(job):
    import numpy as np
    from rasterio.io import MemoryFile

    year, row, col = job
    url = URL.format(year=year, row=row, col=col)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "AlvaCiv GHSL reader"}), timeout=45) as res:
                blob = res.read()
            with zipfile.ZipFile(io.BytesIO(blob)) as archive:
                tif, = (n for n in archive.namelist() if n.lower().endswith(".tif"))
                with MemoryFile(archive.read(tif)) as mem, mem.open() as ds:
                    left, top = WEST_M + (col-1)*1_000_000, NORTH_M - (row-1)*1_000_000
                    if (ds.shape != (1000, 1000) or ds.res != (1000, 1000)
                            or ds.transform.c != left or ds.transform.f != top):
                        raise ValueError(f"Unexpected GHS tile geometry at {url}")
                    values = ds.read(1, masked=True).astype("float64").filled(np.nan)
            break
        except (OSError, EOFError, zipfile.BadZipFile):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    return values, dict(url=url, file=url.rsplit("/", 1)[-1], bytes=len(blob),
                        sha256=hashlib.sha256(blob).hexdigest())


def refresh(world):
    import numpy as np

    cells = [i for i, owner in enumerate(world["owner"]) if owner >= 0]
    ids, rows, cols, weights = pixel_weights(world, cells)
    tiles = sorted(set(zip(rows // 1000 + 1, cols // 1000 + 1)))
    frames, files = [], []
    with ThreadPoolExecutor(max_workers=3) as executor:
        for year in YEARS:
            sums, areas = np.zeros(len(cells)), np.zeros(len(cells))
            for (row, col), (raster, file) in zip(tiles, executor.map(tile, [(year,*pair) for pair in tiles])):
                inside = (rows // 1000 + 1 == row) & (cols // 1000 + 1 == col)
                vals = raster[rows[inside] % 1000, cols[inside] % 1000]
                valid = np.isfinite(vals) & (vals >= 0)
                pixels, area = ids[inside][valid], weights[inside][valid]
                sums += np.bincount(pixels, weights=area * vals[valid], minlength=len(cells))
                areas += np.bincount(pixels, weights=area, minlength=len(cells))
                files.append(file)
            frame = [round(float(s / a), 3) if a > 0 else None for s, a in zip(sums, areas)]
            if not any(v is not None and v > 0 for v in frame):
                raise ValueError(f"Empty GHS population frame for {year}")
            frames.append(frame)
            print(f"GHS-POP {year}: {sum(x is not None for x in frame)} hexes", flush=True)
    save(SNAPSHOT, dict(years=YEARS, cells=cells, frames=frames, grid=world["grid"], files=files))


def build(refresh_input=False):
    world = json.loads((OUTPUT / "world.json").read_text())
    if refresh_input:
        refresh(world)
    data = json.loads(SNAPSHOT.read_text())
    cells = [i for i, owner in enumerate(world["owner"]) if owner >= 0]
    if (data["grid"] != world["grid"] or data["cells"] != cells or data["years"] != YEARS
            or len(data["frames"]) != len(YEARS)
            or any(len(frame) != len(cells) for frame in data["frames"])):
        raise ValueError("GHS extract and atlas grid disagree")
    save(OUTPUT / "density-history.json", {k: data[k] for k in ("years", "cells", "frames")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Read original JRC tiles and regenerate the extract")
    build(parser.parse_args().refresh)
