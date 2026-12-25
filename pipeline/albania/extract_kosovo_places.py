# /// script
# dependencies = ["osmium", "shapely"]
# ///
"""Extract georeferenced named settlements and administrative seats from the Kosovo PBF."""

import argparse
import hashlib
import json
from pathlib import Path
import osmium
from shapely import STRtree
from shapely.geometry import Point, shape

INPUT = Path(__file__).resolve().parent / "input"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pbf", type=Path)
    path = parser.parse_args().pbf
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "dfbfb8a7225b0c7c176d13b270cec062326fdf89d28fca98bfa32b527c0710fe"
    ):
        raise ValueError("Use the Geofabrik Kosovo extract dated 2026-01-01")
    polygons = json.loads((INPUT / "kosovo-municipalities.geojson").read_text())["features"]
    tree = STRtree([shape(f["geometry"]) for f in polygons])
    records = {}
    for f in polygons:
        p = f["properties"]
        records[p["osmNode"]] = dict(
            id=p["id"],
            municipality_id=p["id"],
            name=p["seatName"],
            aliases=p["seatAliases"],
            coord=p["seat"],
            osmNode=p["osmNode"],
            placeType=p["placeType"],
            seatSource="OSM municipal relation admin_centre",
        )
    nodes = (
        osmium.FileProcessor(path)
        .with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
        .with_filter(osmium.filter.KeyFilter("place"))
    )
    for node in nodes:
        tags = node.tags
        kind = tags.get("place")
        if kind not in ("town", "city", "village") or node.id in records:
            continue
        names = [
            tags.get(k)
            for k in ("name:sq", "name", "name:sr", "name:sr-Latn", "name:en", "alt_name", "old_name")
        ]
        aliases = list(
            dict.fromkeys(t.strip() for name in names if name for t in name.split(";") if t.strip())
        )
        if not aliases:
            continue
        belonging = tree.query(Point(node.lon, node.lat), predicate="within")
        if len(belonging) != 1:
            continue
        records[node.id] = dict(
            municipality_id=polygons[belonging[0]]["id"],
            name=aliases[0],
            aliases=aliases,
            coord=[round(node.lon, 6), round(node.lat, 6)],
            osmNode=node.id,
            placeType=kind,
        )
    (INPUT / "kosovo-statistics/places.json").write_text(
        json.dumps(list(records.values()), ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(f"{len(records)} Kosovo settlement locations including 38 seats.")


if __name__ == "__main__":
    main()
