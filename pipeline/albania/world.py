"""Build the USciv world contract from independent Albanian land-cover and height observations."""

from collections import defaultdict
from contextlib import ExitStack
from math import ceil
from functools import lru_cache
import json
import warnings

import numpy as np
import osmium
import rasterio
from rasterio.features import rasterize
from rasterio.merge import merge
from shapely import clip_by_rect, contains_xy, from_wkb, line_merge, prepare, union_all
from shapely.geometry import MultiLineString, shape

from pipeline.build.world import COVER, hex_lattice
from .output import OUTPUT
from .geo import (
    GRID,
    HEIGHT,
    KM_LAT,
    KM_LON,
    NORTH,
    SHARE_OFFSET_Y,
    UNITS_PER_KM,
    WEST,
    WIDTH,
    lonlat,
    project,
)
from .terrain_inputs import DEPTH, INPUT, RAW, ROOT, fetch

# Cover IDs are the upstream renderer contract. WorldCover does not distinguish tree species or pasture.
CODES = {10: 3, 20: 4, 30: 5, 40: 7, 50: 9, 60: 10, 70: 11, 80: 0, 90: 8, 95: 8, 100: 5}
PCT = {"forest": 3, "crop": 7, "grass": 5, "shrub": 4, "wetland": 8, "developed": 9}
BOUNDS = (
    WEST - 0.07,
    lonlat(0, HEIGHT)[1] - 0.09,
    lonlat(WIDTH, 0)[0] + 0.09,
    ceil((NORTH + 0.07) * 1200) / 1200,
)
SPACING = 2.4  # 150 real metres, measured in renderer units
ARRAYS = ("elev", "elev_max", "relief", "cover", "water", "owner", "county")


def read_mosaic(pattern, resolution, dtype, nodata):
    with ExitStack() as stack:
        # Read native classes and elevations. Categorical overviews would change the minority classes.
        # Only files recorded in this edition may participate. Extra cached revisions are ignored.
        inventory = json.loads((INPUT / "terrain-manifest.json").read_text())
        src = [
            stack.enter_context(rasterio.open(p, overview_level="NONE"))
            for p in sorted(RAW.glob(pattern))
            if p.name in inventory
        ]
        mosaic, matrix = merge(
            src,
            bounds=BOUNDS,
            res=resolution,
            nodata=nodata,
            dtype=dtype,
            resampling=rasterio.enums.Resampling.nearest,
        )
    return mosaic[0], matrix


def at(raster, trans, lon, lat):
    return raster[
        ((lat - trans.f) / trans.e).astype(int), ((lon - trans.c) / trans.a).astype(int)
    ]


def ocean_mask(matrix, raster_shape):
    ocean = json.loads((RAW / "ne_10m_ocean.geojson").read_bytes())
    parts = [clip_by_rect(shape(f["geometry"]), *BOUNDS) for f in ocean["features"]]
    return rasterize(
        [p for p in parts if not p.is_empty],
        out_shape=raster_shape,
        transform=matrix,
        dtype="uint8",
    )


def measured_depth(lon, lat):
    rows = np.genfromtxt(
        fetch(DEPTH, "bathymetry-extended.csv"), delimiter=",", skip_header=2
    )
    if rows.shape[1] != 3 or not np.isfinite(rows).all():
        raise ValueError("Incomplete NOAA ETOPO1 window")
    y, x = np.unique(rows[:, 0]), np.unique(rows[:, 1])
    raster = rows[:, 2].reshape(len(y), len(x))
    ix = np.rint((lon - x[0]) / (x[1] - x[0])).astype(int)
    iy = np.rint((lat - y[0]) / (y[1] - y[0])).astype(int)
    return np.minimum(0, raster[iy, ix]).astype(int)


@lru_cache(maxsize=1)
def kosovo_reservoirs():
    # KEPA's reservoir inventory identifies the named sites; geometry uses these dated OSM features.
    features = {
        (False, 2515976): "ujman",
        (True, 8027166): "batllava",
        (False, 14503088): "badoc",
        (True, 372019449): "radoniq",
        (True, 230219197): "perlepnica",
    }
    factory = osmium.geom.WKBFactory()
    reader = osmium.FileProcessor(RAW / "kosovo-260101.osm.pbf").with_areas()
    water = reader.with_filter(osmium.filter.EntityFilter(osmium.osm.AREA)).with_filter(
        osmium.filter.KeyFilter("natural")
    )
    out = []
    for area in water:
        key = (area.from_way(), area.orig_id())
        if key not in features:
            continue
        geometry = from_wkb(factory.create_multipolygon(area))
        kind = "way" if key[0] else "relation"
        out.append(
            (
                features[key],
                area.tags.get("name:sq") or area.tags["name"],
                f"https://www.openstreetmap.org/{kind}/{key[1]}",
                geometry,
            )
        )
    if len(out) != len(features):
        raise ValueError("Kosovo reservoir polygons incomplete")
    return sorted(out, key=lambda item: item[0])


def projected_reservoirs():
    outlines = []
    for ident, name, url, geom in kosovo_reservoirs():
        simplified = geom.simplify(0.00016)
        polygons = (
            simplified.geoms if simplified.geom_type == "MultiPolygon" else [simplified]
        )
        rings = []
        for poly in polygons:
            for ring in [poly.exterior, *poly.interiors]:
                rings.append(
                    [round(v, 2) for coord in ring.coords for v in project(*coord)]
                )
        outlines.append({"id": ident, "name": name, "url": url, "rings": rings})
    return outlines


def reservoir_shapes():
    landmarks = json.loads((INPUT / "network/landmarks.json").read_text())["items"]
    return [
        shape(item["geometry"]) for item in landmarks if item["kind"] == "hydro"
    ] + [item[3] for item in kosovo_reservoirs()]


def terrain():
    land, transform = read_mosaic("ESA_WorldCover*Map.tif", 1 / 1200, "uint8", 0)
    heights, dz = read_mosaic("Copernicus_*DEM.tif", 1 / 1200, "float32", -9999)
    sea = ocean_mask(transform, land.shape)
    land[(sea == 1) & (land == 0)] = 80
    map_code = np.zeros(101, dtype="uint8")
    for original, code in CODES.items():
        map_code[original] = code

    xy = np.array([GRID.center(*GRID.col_row(i)) for i in range(GRID.size)])
    lon, lat = lonlat(*xy.T)
    depth = measured_depth(lon, lat)
    dxy = np.array(hex_lattice(GRID.radius, SPACING))
    dlons, dlats = (
        dxy[:, 0] / (KM_LON * UNITS_PER_KM),
        -dxy[:, 1] / (KM_LAT * UNITS_PER_KM),
    )
    # These surveyed OSM shorelines are painted continuously at every zoom.
    # Even a mostly-water cell needs its own observed bank samples under the polygon;
    # otherwise rounded lake hexes visibly protrude from the long, narrow gorges.
    reservoirs = reservoir_shapes()
    for geom in reservoirs:
        prepare(geom)
    output = {key: np.zeros(GRID.size, dtype="int32") for key in ARRAYS}
    pct = {key: np.zeros(GRID.size, dtype="int16") for key in PCT}
    for start in range(0, GRID.size, 1000):
        s = slice(start, min(start + 1000, GRID.size))
        xs = lon[s, None] + dlons
        ys = lat[s, None] + dlats
        observed = at(land, transform, xs, ys)
        marine = at(sea, transform, xs, ys) != 0
        valid = observed != 0
        marine_water = ((observed == 80) & marine).sum(axis=1)
        wet_count = (observed == 80).sum(axis=1)
        wet_share = wet_count / np.maximum(1, valid.sum(axis=1))
        # Centre-water tie-break keeps narrow reservoir reaches on the mapped drainage.
        center_water = at(land, transform, lon[s], lat[s]) == 80
        wet = (wet_share >= 0.5) | (center_water & (wet_share >= 0.28))
        for geometry in reservoirs:
            west, south, east, north = geometry.bounds
            candidate = (
                wet
                & (lon[s] > west - 0.025)
                & (lon[s] < east + 0.025)
                & (lat[s] > south - 0.018)
                & (lat[s] < north + 0.018)
            )
            if not candidate.any():
                continue
            overlaps = contains_xy(geometry, xs[candidate], ys[candidate]).sum(axis=1)
            # A majority of the water samples must belong to this exact reservoir.
            underlay = (overlaps >= wet_count[candidate] * 0.5) & np.any(
                (observed[candidate] != 80) & (observed[candidate] != 0), axis=1
            )
            wet[np.flatnonzero(candidate)[underlay]] = False
        ocean = wet & (marine_water >= 0.5 * wet_count)
        output["water"][s] = np.where(
            ocean, np.where(depth[s] >= -200, 2, 1), np.where(wet, 3, 0)
        )
        mapped = map_code[observed]
        counts = np.stack([(mapped == k).sum(axis=1) for k in range(1, 12)], axis=1)
        land_n = np.maximum(1, counts.sum(axis=1))
        dominant = np.argmax(counts, axis=1) + 1
        dominant[counts.sum(axis=1) == 0] = 0
        for key, code in PCT.items():
            pct[key][s] = np.where(wet, 0, np.rint(100 * counts[:, code - 1] / land_n))
        dominant[pct["developed"][s] >= 30] = 9
        output["cover"][s] = np.where(wet, 0, dominant)
        z = at(heights, dz, xs, ys)
        z[(z == -9999) | (mapped == 0)] = np.nan
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            lo, med, hi = np.nanpercentile(z, [5, 50, 95], axis=1)
            high = np.nanmax(z, axis=1)
        if np.any(~wet & ~np.isfinite(med)):
            raise ValueError("Missing terrain heights on land")
        spread = hi - lo
        relief = np.select(
            [
                (high >= 2050) & (med >= 1500) & (spread >= 250),
                (spread >= 340) | ((med >= 1450) & (spread >= 160)),
                spread >= 85,
            ],
            [3, 2, 1],
            default=0,
        )
        output["relief"][s] = np.where(wet, 0, relief)
        output["elev"][s] = np.rint(np.where(ocean, depth[s], np.where(wet, 0, med)))
        output["elev_max"][s] = np.rint(np.where(wet, 0, high))
    # A generalized coastline can place a marine hex on the inland side of its line.
    # Resolve marginal wet cells adjoining the open sea using ETOPO's negative height.
    marine = np.isin(output["water"], (1, 2))
    for i in np.flatnonzero((output["water"] == 3) & (depth < 0)):
        if any(marine[j] for j in GRID.neighbours(int(i))):
            output["water"][i] = 2
            output["elev"][i] = depth[i]
    # Also mark offshore cells next to land, independently of the 1 arc-minute depth reading.
    for i in np.flatnonzero(output["water"] == 1):
        if any(output["water"][j] == 0 for j in GRID.neighbours(int(i))):
            output["water"][i] = 2
    return output, pct, lon, lat


def boundaries(arrays, lon, lat):
    states, counties = [], []
    land = arrays["water"] == 0
    owner, county = arrays["owner"], arrays["county"]
    owner[:] = np.where(land, -2, -1)
    county[:] = -1
    for country, filename in (
        ("AL", "municipalities.geojson"),
        ("XK", "kosovo-municipalities.geojson"),
    ):
        boundaries = json.loads((INPUT / filename).read_bytes())
        regions = sorted(
            (f["properties"] for f in boundaries["counties"]), key=lambda p: p["id"]
        )
        indices = {r["id"]: len(states) + i for i, r in enumerate(regions)}
        states.extend(
            {"fips": r["id"], "abbr": r["id"], "country": country, "name": r["name"]}
            for r in regions
        )
        for f in boundaries["features"]:
            p = f["properties"]
            geom = shape(f["geometry"])
            prepare(geom)
            match = contains_xy(geom, lon, lat) & land
            if not match.any():
                raise ValueError(f"No land hex in {p['name']}")
            if np.any(owner[match] >= 0):
                raise ValueError(f"Conflicting territories at {p['name']}")
            owner[match] = indices[p["countyId"]]
            county[match] = len(counties)
            counties.append(
                {
                    "geoid": p["id"],
                    "name": p["name"],
                    "country": country,
                    "state": p["countyId"],
                }
            )
    return states, counties


def rivers(water):
    wkb = osmium.geom.WKBFactory()
    lines = defaultdict(list)
    reservoirs = union_all(reservoir_shapes())
    visited = set()
    for filename in ("albania-260101.osm.pbf", "kosovo-260101.osm.pbf"):
        for ob in osmium.FileProcessor(RAW / filename).with_locations():
            if (
                not ob.is_way()
                or ob.tags.get("waterway") != "river"
                or ob.id in visited
            ):
                continue
            try:
                geometry = from_wkb(wkb.create_linestring(ob))
            except (ValueError, RuntimeError):
                continue
            visited.add(ob.id)
            name = ob.tags.get("name:sq") or ob.tags.get("name") or ""
            lines[name].append(geometry)
    result = []
    for name, members in sorted(lines.items()):
        merged = line_merge(MultiLineString(members))
        if reservoirs.intersects(merged):
            merged = merged.difference(reservoirs)
        if merged.is_empty:
            continue
        segments = merged.geoms if merged.geom_type == "MultiLineString" else [merged]
        for segment in segments:
            pts = [project(*p) for p in segment.simplify(0.00065).coords]
            length = (
                sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
                / UNITS_PER_KM
            )
            if length < 3 or (not name and length < 12):
                continue
            rank = (
                2
                if length >= 90
                else 3
                if length >= 50
                else 4
                if length >= 25
                else 6
                if length >= 12
                else 8
            )
            run = []
            for x, y in pts:
                cell = GRID.cell_at(x, y)
                if cell < 0 or water[cell]:
                    if len(run) >= 4:
                        result.append({"name": name, "rank": rank, "pts": run})
                    run = []
                else:
                    run.extend([round(x, 1), round(y, 1)])
            if len(run) >= 4:
                result.append({"name": name, "rank": rank, "pts": run})
    return result


def tables():
    names = {
        0: "Pa klasifikim",
        1: "Pyll gjetherënës",
        2: "Pyll halor",
        3: "Mbulesë pemësh",
        4: "Shkurre",
        5: "Barishte",
        6: "Kullotë",
        7: "Tokë e kultivuar",
        8: "Ligatinë",
        9: "Zonë e ndërtuar",
        10: "Tokë e zhveshur",
        11: "Dëborë dhe akull",
    }
    cover = [{"id": 0, "key": "none", "name": names[0]}]
    for i, key, _name, color, _, _ in COVER:
        rules = {
            1: "Tree species not classified.",
            2: "Tree species not classified.",
            6: "Pasture use not classified.",
            9: "Built-up area at least 30% of land samples.",
        }
        cover.append(
            {
                "id": i,
                "key": key,
                "name": names[i],
                "color": color,
                "rule": rules.get(
                    i, "Largest observed land-cover class (ESA WorldCover 2021)."
                ),
            }
        )
    water = [
        {"id": i, "name": n, "rule": rule}
        for i, n, rule in [
            (0, "Tokë", "WorldCover land samples."),
            (1, "Det", "Marine water offshore, deeper than 200 m."),
            (2, "Bregdet", "Marine water adjoining land or at most 200 m deep."),
            (3, "Liqen", "Inland permanent water, including reservoirs."),
        ]
    ]
    relief = [
        {"id": i, "name": n, "rule": rule}
        for i, n, rule in [
            (0, "Fushë", "5th–95th percentile height difference under 85 m."),
            (
                1,
                "Kodër",
                "Height difference at least 85 m, below the mountain threshold.",
            ),
            (
                2,
                "Mal",
                "Height difference ≥340 m, or median ≥1450 m and difference ≥160 m.",
            ),
            (
                3,
                "Majë alpine",
                "Maximum ≥2050 m, median ≥1500 m and height difference ≥250 m.",
            ),
        ]
    ]
    return {"water": water, "relief": relief, "cover": cover}


def geographic_labels():
    # Cartographic anchors, placed inside each named feature and clear of Albania’s city banners.
    anchors = [
        ("ADRIATIC SEA", "sea", 18.67, 41.45, 27),
        ("IONIAN SEA", "sea", 19.18, 39.72, 15),
        ("ITALY", "country", 16.87, 40.79, 15),
        ("MONTENEGRO", "country", 19.06, 42.59, -12),
        ("SERBIA", "country", 21.85, 43.14, 0),
        ("NORTH MACEDONIA", "country", 21.72, 41.58, 0),
        ("GREECE", "country", 21.32, 40.01, 0),
    ]
    labels = []
    for name, kind, lon, lat, angle in anchors:
        x, y = project(lon, lat)
        labels.append(
            {
                "name": name,
                "kind": kind,
                "x": round(x, 1),
                "y": round(y, 1),
                "angle": angle,
            }
        )
    return labels


def main():
    arrays, pct, lon, lat = terrain()
    states, counties = boundaries(arrays, lon, lat)
    stream = rivers(arrays["water"])
    world = {
        "version": 2,
        "grid": GRID.to_dict(),
        "width": WIDTH,
        "height": HEIGHT,
        "margin": 0,
        "projection": {
            "kind": "equirectangular",
            "west": WEST,
            "north": NORTH,
            "km_lon": KM_LON,
            "km_lat": KM_LAT,
            "units_per_km": UNITS_PER_KM,
            "shareOffsetY": SHARE_OFFSET_Y,
        },
        "geographicLabels": geographic_labels(),
        "reservoirOutlines": projected_reservoirs(),
        "municipalBoundaries": True,
        "countries": [{"id": "AL", "name": "Albania"}, {"id": "XK", "name": "Kosovo"}],
        **{k: v.tolist() for k, v in arrays.items()},
        "pct": {k: v.tolist() for k, v in pct.items()},
        "tables": tables(),
        "states": states,
        "counties": counties,
        "rivers": stream,
    }
    target = OUTPUT / "world.json"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(world, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(target)
    print(
        f"{GRID.size} hexes; {(arrays['owner'] >= 0).sum()} land hexes in Albania and Kosovo; {len(stream)} river segments."
    )
    for name, box in [
        ("Myzeqe", (19.52, 40.77, 19.70, 40.97)),
        ("Alps", (19.70, 42.35, 19.98, 42.51)),
    ]:
        match = (
            (lon >= box[0])
            & (lon <= box[2])
            & (lat >= box[1])
            & (lat <= box[3])
            & (arrays["owner"] >= 0)
        )
        print(
            name,
            int(match.sum()),
            "cells; crop %, elevation, relief medians:",
            np.median(pct["crop"][match]),
            np.median(arrays["elev"][match]),
            np.median(arrays["relief"][match]),
        )


if __name__ == "__main__":
    main()
