# /// script
# requires-python = ">=3.12"
# dependencies = ["osmium==4.3.1", "shapely==2.2.0"]
# ///
"""Extract public road and railway geometry from the fixed Albania OSM edition.

uv run pipeline/albania/extract_network.py /path/to/albania-260101.osm.pbf
The compact checked-in output is sufficient for offline atlas builds.
"""

import hashlib
import json
import sys
from pathlib import Path

import osmium
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import split, unary_union

PBF_SHA256 = "fc4b49bc43dcfe771f64f67673edfc061a79d6bd13cd59821ca6e2f3466a0697"
OUT = Path(__file__).parent / "input/network/osm_lines.json"


def harbour_shapes(coastline, structures):
    """Water inside the working harbour, bounded by its mapped piers and breakwaters.

    OSM way 10228643 follows the coastline through the quays. Split a local
    rectangular window and keep the side connected to open water south of the
    entrance. Then clip that water to the hull of the mapped port facilities.
    """
    facilities = unary_union([poly for _, poly in structures.values()])
    working_area = facilities.convex_hull
    x0, y0, x1, y1 = working_area.bounds
    window = box(x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02)
    open_water = Point(19.455, 41.294)
    (sea,) = [p for p in split(window, coastline).geoms if p.covers(open_water)]
    assert sea.area < window.area * 0.95
    water = sea.intersection(working_area).difference(facilities)
    shapes = [{"kind": "basin", "id": "durres-basin", "geometry": mapping(water.simplify(0.00004))}]
    for id, (kind, poly) in structures.items():
        if kind == "port":
            continue
        shapes.append({"kind": "quay", "id": f"osm-w{id}", "geometry": mapping(poly.simplify(0.00004))})
    return shapes


def extract(path):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != PBF_SHA256:
            raise ValueError("Expected the Geofabrik extract for 2026-01-01")
    lines, terminals, airfields = [], [], []
    structures = {}
    coastline = None
    processor = (
        osmium.FileProcessor(path)
        .with_locations()
        .with_filter(
            osmium.filter.KeyFilter(
                "highway", "railway", "amenity", "aeroway", "man_made", "natural", "harbour"
            )
        )
    )
    for item in processor:
        tags = item.tags
        if item.is_node():
            if tags.get("amenity") == "ferry_terminal":
                terminals.append([item.id, tags.get("name"), item.lon, item.lat])
            continue
        if not item.is_way() or len(item.nodes) < 2:
            continue
        if item.id == 10228643:
            coastline = LineString([(n.lon, n.lat) for n in item.nodes])
        kind = tags.get("man_made")
        start = item.nodes[0]
        in_port = 19.445 < start.lon < 19.472 and 41.30 < start.lat < 41.325
        if item.id == 256294603 or (in_port and kind in {"breakwater", "pier"} and item.is_closed()):
            geometry = Polygon([(n.lon, n.lat) for n in item.nodes])
            if geometry.is_valid:
                structures[item.id] = ("port" if item.id == 256294603 else kind, geometry)
        highway = (tags.get("highway") or "").removesuffix("_link")
        if tags.get("aeroway") == "aerodrome" and tags.get("iata"):
            polygon = LineString([(n.lon, n.lat) for n in item.nodes]).envelope
            airfields.append([item.id, tags.get("name"), tags.get("iata"), list(polygon.centroid.coords[0])])
        if highway in {"motorway", "trunk", "primary"} and tags.get("access") not in {"private", "no"}:
            kind = "major" if highway == "primary" else "trunk"
        elif tags.get("railway") == "rail" and not tags.get("service"):
            kind = "rail"
        else:
            continue
        # Well below hex resolution. Keep endpoints so adjoining ways still meet.
        pts = LineString([(n.lon, n.lat) for n in item.nodes]).simplify(0.0004).coords
        lines.append([kind, tags.get("ref"), [[round(x, 5), round(y, 5)] for x, y in pts]])
    OUT.write_text(
        json.dumps(
            {
                "lines": lines,
                "terminals": terminals,
                "airports": airfields,
                "harbour": harbour_shapes(coastline, structures),
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )
        + "\n"
    )
    print(
        f"Extracted {len(lines)} ways, {len(terminals)} ferry terminal nodes, {len(airfields)} aerodromes and Durrës harbour."
    )


if __name__ == "__main__":
    extract(Path(sys.argv[1]))
