# /// script
# dependencies = ["osmium", "shapely"]
# ///
"""Extract named inhabited OSM places within the municipal polygons from Geofabrik's dated PBF."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import osmium
from shapely import STRtree
from shapely.geometry import shape, Point


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pbf", type=Path)
    path = parser.parse_args().pbf
    if (
        sha256(path.read_bytes()).hexdigest()
        != "fc4b49bc43dcfe771f64f67673edfc061a79d6bd13cd59821ca6e2f3466a0697"
    ):
        raise ValueError("Use the Geofabrik Albania extract of 2026-01-01")
    inputs = Path(__file__).resolve().parent / "input"
    polys = json.loads((inputs / "municipalities.geojson").read_text())["features"]
    tree = STRtree([shape(f["geometry"]) for f in polys])
    places = []
    former_units = {}
    for n in (
        osmium.FileProcessor(path)
        .with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
        .with_filter(osmium.filter.KeyFilter("place"))
    ):
        t = n.tags
        name = t.get("name:sq") or t.get("name")
        if not name or t.get("place") not in ("town", "village", "city"):
            continue
        loc = Point(n.lon, n.lat)
        ids = tree.query(loc, predicate="within")
        if len(ids) != 1:
            continue
        places.append(
            dict(
                name=name,
                osmNode=n.id,
                placeType=t["place"],
                municipality_id=str(polys[ids[0]]["id"]),
                coord=[round(n.lon, 6), round(n.lat, 6)],
                wikidata=t.get("wikidata"),
            )
        )
        names = [t.get(tag, "") for tag in ("name", "name:sq", "name:el", "name:sr", "name:sr-Latn",
                                            "name:en", "name:it", "alt_name", "loc_name", "old_name")]
        aliases = list(dict.fromkeys(part.strip() for value in names for part in value.split(";")
                                    if part.strip() and part.strip() != name))
        if aliases:
            places[-1]["aliases"] = aliases
        if unit := t.get("COMMUN_NAM"):
            former_units[n.id] = unit
    name_counts = Counter((p["municipality_id"], p["name"].casefold()) for p in places)
    for p in places:
        if name_counts[p["municipality_id"], p["name"].casefold()] > 1 and p["osmNode"] in former_units:
            p["formerUnit"] = former_units[p["osmNode"]]
    (inputs / "statistics" / "places.json").write_text(
        json.dumps(places, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(len(places), "named settlement nodes")


if __name__ == "__main__":
    main()
