"""Join ASK census place codes to Kosovo's 38 municipality relations in a dated OSM extract."""

import json
from hashlib import sha256

import osmium
from pyproj import Geod
from shapely import (
    coverage_is_valid,
    coverage_simplify,
    from_wkb,
    orient_polygons,
    set_precision,
    union_all,
)
from shapely.geometry import Point, mapping

from .terrain_inputs import ASK_CODES, INPUT, KOSOVO_PBF, fetch

# Position in this table is the official ASK municipal code (starting at 1).
# The crosswalk resolves inflected OSM relation names and municipalities whose seat has another name.
MUNICIPAL_RELATIONS = (
    1332170,
    1332169,
    1332168,
    1332172,
    1332198,
    1332163,
    1332180,
    1332179,
    1332190,
    1332162,
    1332167,
    1332176,
    1332188,
    1332177,
    1332178,
    1332196,
    1332187,
    1332182,
    1332181,
    1332193,
    1332183,
    1332175,
    1332171,
    1332166,
    1332192,
    1332194,
    1332164,
    1332173,
    1332195,
    1332165,
    1332191,
    1332174,
    1332197,
    6901830,
    6903238,
    6901844,
    6901841,
    7426353,
)
# The 'KSnn' strings are stable atlas keys. Membership is read from district subarea roles.
DISTRICTS = {
    6900417: ("KS01", "Prishtinë", 19),
    6898597: ("KS02", "Mitrovicë", 11),
    6898457: ("KS03", "Pejë", 17),
    6898227: ("KS04", "Prizren", 20),
    6898087: ("KS05", "Ferizaj", 25),
    6898305: ("KS06", "Gjilan", 4),
    6898247: ("KS07", "Gjakovë", 2),
}


def main():
    pbf = fetch(KOSOVO_PBF)
    codebook = INPUT / "kosovo-codebook.json"
    metadata = json.loads(
        fetch(ASK_CODES, "ask-municipality-codebook.json").read_bytes()
    )
    municipalities = metadata["variables"][0]
    names = {
        code: name
        for code, name in zip(municipalities["values"], municipalities["valueTexts"])
        if code != "0"
    }
    if names != json.loads(codebook.read_bytes()):
        raise ValueError(
            "Current ASK municipality codes differ from the reference snapshot"
        )
    if sorted(map(int, names)) != list(range(1, 39)):
        raise ValueError("Expected 38 ASK municipal codes")
    parent, seat_id, nodes, polygons = {}, {}, {}, {}
    processor = osmium.FileProcessor(pbf).with_filter(
        osmium.filter.EntityFilter(osmium.osm.RELATION)
    )
    for rel in processor.with_filter(osmium.filter.KeyFilter("admin_level")):
        if rel.id in DISTRICTS:
            for m in rel.members:
                if m.type == "r" and m.role == "subarea":
                    if m.ref in parent:
                        raise ValueError("Duplicate district membership")
                    parent[m.ref] = rel.id
        elif rel.id in MUNICIPAL_RELATIONS:
            (seat_id[rel.id],) = [
                m.ref for m in rel.members if m.role == "admin_centre" and m.type == "n"
            ]
    if set(parent) != set(MUNICIPAL_RELATIONS):
        raise ValueError(
            "District membership differs from the 38 observed municipalities"
        )
    seat_ids = set(seat_id.values())
    for node in osmium.FileProcessor(pbf).with_filter(
        osmium.filter.EntityFilter(osmium.osm.NODE)
    ):
        if node.id in seat_ids:
            t = dict(node.tags)
            nodes[node.id] = {
                "seat": [node.location.lon, node.location.lat],
                "seatName": t.get("name:sq", t["name"]),
                "seatAliases": sorted(
                    set(
                        t[k]
                        for k in ("name:sq", "name:sr", "name:sr-Latn", "name:en")
                        if k in t
                    )
                ),
                "placeType": t.get("place"),
                "osmNode": node.id,
            }
    wkb = osmium.geom.WKBFactory()
    areas = (
        osmium.FileProcessor(pbf)
        .with_areas()
        .with_filter(osmium.filter.EntityFilter(osmium.osm.AREA))
    )
    for area in areas.with_filter(osmium.filter.KeyFilter("admin_level")):
        rid = area.orig_id()
        if not area.from_way() and rid in parent:
            polygons[rid] = from_wkb(wkb.create_multipolygon(area))
    geod = Geod(ellps="WGS84")
    full = [polygons[r] for r in MUNICIPAL_RELATIONS]
    if not coverage_is_valid(full):
        raise ValueError("Overlapping or unaligned municipal territories")
    simplified = set_precision(coverage_simplify(full, 0.0010), 0.00001)
    if not coverage_is_valid(simplified):
        raise ValueError("Generalization introduced gaps or overlaps")
    features = []
    groups = {k: [] for k in DISTRICTS}
    for i, (rid, geom, display) in enumerate(
        zip(MUNICIPAL_RELATIONS, full, simplified), 1
    ):
        district = parent[rid]
        code, district_name, district_seat = DISTRICTS[district]
        seat = nodes[seat_id[rid]]
        if not geom.covers(Point(seat["seat"])):
            raise ValueError(f"Seat outside municipal boundary: {i}")
        center = display.representative_point()
        props = {
            "id": f"XK-{i:02}",
            "askCode": str(i),
            "name": names[str(i)],
            "country": "XK",
            "countyId": code,
            "county": district_name,
            "osmRelation": rid,
            "isCountySeat": i == district_seat,
            "center": [round(center.x, 5), round(center.y, 5)],
            "areaKm2": round(
                geod.geometry_area_perimeter(orient_polygons(geom))[0] / 1e6, 3
            ),
            **seat,
        }
        groups[district].append(display)
        features.append(
            {
                "type": "Feature",
                "id": props["id"],
                "properties": props,
                "geometry": mapping(orient_polygons(display)),
            }
        )
    counties = []
    for rid, (code, name, _) in DISTRICTS.items():
        p = {"id": code, "name": name, "country": "XK", "osmRelation": rid}
        counties.append(
            {
                "type": "Feature",
                "id": code,
                "properties": p,
                "geometry": mapping(orient_polygons(union_all(groups[rid]))),
            }
        )
    bundle = {
        "type": "FeatureCollection",
        "metadata": {
            "boundarySnapshot": "2026-01-01",
            "municipalityCount": 38,
            "countyCount": 7,
            "sources": [
                {
                    "name": "© OpenStreetMap contributors",
                    "url": KOSOVO_PBF,
                    "licenseUrl": "https://opendatacommons.org/licenses/odbl/1-0/",
                },
                {
                    "name": "Kosovo Agency of Statistics, 2024 Census municipality codes",
                    "url": ASK_CODES,
                },
            ],
        },
        "features": features,
        "counties": counties,
    }
    target = INPUT / "kosovo-municipalities.geojson"
    target.write_text(
        json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(
        f"{len(features)} municipalities, {len(counties)} districts; {sha256(target.read_bytes()).hexdigest()}"
    )


if __name__ == "__main__":
    main()
