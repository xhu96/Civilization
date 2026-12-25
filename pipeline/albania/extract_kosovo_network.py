# /// script
# requires-python = ">=3.12"
# dependencies = ["osmium==4.3.1", "shapely==2.2.0", "pyproj==3.7.2"]
# ///
"""Extract civil transport and economic sites from the Geofabrik snapshot of 1 January 2026."""

import hashlib
import json
import sys
from pathlib import Path

import osmium
from pyproj import Geod
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import unary_union

BASE = Path(__file__).parent
SHA = "dfbfb8a7225b0c7c176d13b270cec062326fdf89d28fca98bfa32b527c0710fe"
GEOD = Geod(ellps="WGS84")
PLANTS = {
    317499965: ("Kosova B", "coal_plant"),
    317500085: ("Kosova A", "coal_plant"),
    638010886: ("Eco Park", "solar"),
    638015942: ("LED Light Technology Kosova", "solar"),
    887300644: ("ONIX Spa", "solar"),
    909682824: ("Dikancë", "hydro"),
    975932475: ("Lumbardhi", "hydro"),
    1039461238: ("Solar Green Energy", "solar"),
    1039461402: ("Eling", "solar"),
}
WIND = {10753835: "Kitka", 16413656: "Bajgora"}


def compact(point):
    return [round(point.x, 7), round(point.y, 7)]


def extract(path, al_path):
    with path.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == SHA
    with al_path.open("rb") as f:
        assert (
            hashlib.file_digest(f, "sha256").hexdigest()
            == "fc4b49bc43dcfe771f64f67673edfc061a79d6bd13cd59821ca6e2f3466a0697"
        )
    polys = [
        (f["properties"], shape(f["geometry"]))
        for f in json.loads((BASE / "input/kosovo-municipalities.geojson").read_text())[
            "features"
        ]
    ]
    sites, parcels, terminals, lines, airports = [], {}, {}, [], []
    memberships, member_shapes = {}, {}
    for r in osmium.FileProcessor(path).with_filter(
        osmium.filter.EntityFilter(osmium.osm.RELATION)
    ):
        if r.id in WIND:
            memberships[r.id] = {(mem.type, mem.ref) for mem in r.members}
    members = set.union(*memberships.values())
    for obj in osmium.FileProcessor(path).with_locations():
        tags = obj.tags
        if obj.is_node():
            if ("n", obj.id) in members:
                member_shapes["n", obj.id] = Point(obj.lon, obj.lat)
            if obj.id in (1613271652, 1569628155):
                key = "prishtina_station" if obj.id == 1613271652 else "peja_station"
                terminals[key] = [
                    tags.get("name:sq") or tags["name"],
                    compact(Point(obj.lon, obj.lat)),
                    f"node/{obj.id}",
                    "XK",
                ]
            continue
        if not obj.is_way() or len(obj.nodes) < 2:
            continue
        road = tags.get("highway", "").removesuffix("_link")
        rail = tags.get("railway") == "rail" and not tags.get("service")
        if rail or (
            road in {"motorway", "trunk", "primary"}
            and tags.get("access") not in {"private", "no"}
        ):
            pts = (
                LineString([(n.lon, n.lat) for n in obj.nodes]).simplify(0.0004).coords
            )
            kind = "rail" if rail else ("major" if road == "primary" else "trunk")
            lines.append(
                [kind, tags.get("ref"), [[round(x, 5), round(y, 5)] for x, y in pts]]
            )
        landuse = tags.get("landuse")
        if not (
            obj.id in PLANTS
            or ("w", obj.id) in members
            or obj.id in (292210152, 133420082)
            or landuse in {"quarry", "vineyard"}
        ):
            continue
        if not obj.is_closed() or len(obj.nodes) < 4:
            continue
        poly = Polygon([(node.lon, node.lat) for node in obj.nodes])
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty:
            continue
        pt = poly.representative_point()
        if ("w", obj.id) in members:
            member_shapes["w", obj.id] = poly
        if obj.id == 292210152:
            assert tags["iata"] == "PRN"
            airports.append(
                [
                    obj.id,
                    tags.get("name:sq") or tags["name"],
                    "PRN",
                    compact(poly.envelope.centroid),
                ]
            )
        if obj.id == 133420082:
            terminals["prishtina_bus"] = [
                "Prishtinë",
                compact(pt),
                f"way/{obj.id}",
                "XK",
            ]
        if obj.id in PLANTS:
            name, kind = PLANTS[obj.id]
            assert tags.get("power") == "plant" or tags.get("power") == "generator"
            sites.append(
                {
                    "ref": f"way/{obj.id}",
                    "name": name,
                    "type": kind,
                    "coord": compact(pt),
                }
            )
        if landuse in {"quarry", "vineyard"}:
            province = next((p for p, geom in polys if geom.covers(pt)), None)
            if not province:
                continue
            key = (province["id"], landuse)
            area = abs(GEOD.geometry_area_perimeter(poly)[0])
            if key not in parcels or parcels[key][0] < area:
                generic = f"{province['name']} · {landuse}"
                parcels[key] = (
                    area,
                    {
                        "ref": f"way/{obj.id}",
                        "name": tags.get("name:sq") or tags.get("name") or generic,
                        "type": landuse,
                        "coord": compact(pt),
                    },
                )
    for rid, name in WIND.items():
        parts = [member_shapes[key] for key in sorted(memberships[rid])]
        mid = unary_union(parts).centroid
        pt = min(parts, key=lambda p: p.distance(mid)).representative_point()
        sites.append(
            {
                "ref": f"relation/{rid}",
                "name": name,
                "type": "wind",
                "coord": compact(pt),
            }
        )
    sites.extend(row for _, row in sorted(parcels.values(), key=lambda x: x[1]["ref"]))
    for node in osmium.FileProcessor(al_path).with_filter(
        osmium.filter.EntityFilter(osmium.osm.NODE)
    ):
        if node.id == 10887633187:
            terminals["tirana_east"] = [
                "Tiranë",
                compact(Point(node.lon, node.lat)),
                f"node/{node.id}",
                "AL",
            ]
            break
    assert (
        len(terminals) == 4
        and len(airports) == 1
        and len(sites) == len(parcels) + len(PLANTS) + len(WIND)
    )
    terminals["prishtina_station"][0] = "Prishtinë"
    terminals["peja_station"][0] = "Pejë"
    data = {
        "lines": lines,
        "terminals": terminals,
        "sites": sites,
        "airports": airports,
    }
    (BASE / "input/network/kosovo_osm.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(
        len(lines),
        "road/rail ways,",
        len(sites),
        "economic sites,",
        len(terminals),
        "terminals,",
        len(airports),
        "civil airport",
    )


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
