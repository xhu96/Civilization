#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["openpyxl==3.1.5", "osmium==4.3.1", "pyproj==3.7.2", "shapely==2.2.0"]
# ///
"""Build the municipality atlas. Re-create the verified boundary input used by the Albanian atlas."""

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from shutil import copyfileobj

import osmium
from openpyxl import load_workbook
from pyproj import Geod
from shapely import coverage_is_valid, coverage_simplify, from_wkb, orient_polygons, set_precision, union_all
from shapely.geometry import Point, mapping

ROOT = Path(__file__).resolve().parents[2]
CENSUS = "https://www.instat.gov.al/media/13652/tab7.xlsx"
COUNTIES = "https://www.instat.gov.al/media/13668/tab6.xlsx"
CLASSIFICATION = "https://www.instat.gov.al/en/documentation/classifications/version/?verId=3488"
OSM = "https://download.geofabrik.de/europe/albania/albania-260101.osm.pbf"
OSM_LICENSE = "https://www.openstreetmap.org/copyright"
INSTAT_POLICY = "https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf"
TABLE7_HASH = "e9fe1c04c5ad227ee58ca609d643c8bc0825608a5bf4a52210835fb1a8fc7c4e"
TABLE6_HASH = "768db6e51f2642f015d9a02b987bccb9c2ba4898a836c0990d88409bb454dd95"
PBF_HASH = "fc4b49bc43dcfe771f64f67673edfc061a79d6bd13cd59821ca6e2f3466a0697"
GEOD = Geod(ellps="WGS84")

# Census, classification and OSM use different spellings for these same municipalities.
NAMES = {"Lushnje": "Lushnjë", "Fushë Arrës": "Fushë-Arrëz", "Vau I Dejës": "Vau i Dejës",
         "Vau-Dejës": "Vau i Dejës", "Ura Vajgurore": "Dimal", "Malësi E Madhe": "Malësi e Madhe"}


def fetch(cache, filename, url, digest=None):
    path = cache / filename
    if not path.exists():
        with NamedTemporaryFile(dir=cache, delete_on_close=False) as temp:
            with urlopen(Request(url, headers={"User-Agent": "AlvaCiv data builder"}), timeout=90) as response:
                copyfileobj(response, temp)
            temp.close()
            if digest and checksum(Path(temp.name)) != digest:
                raise ValueError(f"{filename} differs from the reference edition")
            Path(temp.name).replace(path)
    elif digest and checksum(path) != digest:
        raise ValueError(f"{path} differs from the reference edition")
    return path


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_table(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        return list(book.active.values)
    finally:
        book.close()


def census_data(table7, table6, classification):
    tree = re.search(r"var valuesTreeData = (\[.*?\]);", classification.read_text())
    if not tree:
        raise ValueError("INSTAT classification page lacks the county/municipality tree")
    rows = {NAMES.get(row[0], row[0]): row[1:5] for row in table7[7:] if isinstance(row[1], int)}
    props = {}
    for county in json.loads(tree.group(1)):
        for municipality in county["nodes"]:
            name = NAMES.get(municipality["title"], municipality["title"])
            population, children, working_age, seniors = rows[name]
            if children + working_age + seniors != population:
                raise ValueError(f"Broad age groups do not sum for {name}")
            props[name] = dict(id=municipality["code"], name=name, county=county["title"],
                               countyId=county["code"], population=population, age0to14=children,
                               age15to64=working_age, age65plus=seniors)

    computed = defaultdict(int)
    for item in props.values():
        computed[item["county"]] += item["population"]
    published = dict(zip(table6[4][3:], table6[5][3:]))
    if dict(computed) != published or sum(computed.values()) != table7[6][1] or table7[6][1] != 2402113:
        raise ValueError("Municipality sums disagree with published census totals")
    if len(published) != 12 or set(props) != set(rows) or {x["id"] for x in props.values()} != set(map(str, range(1, 62))):
        raise ValueError("Expected 61 unique municipality codes and 12 counties")
    return props


def admin_name(feature):
    return feature.tags.get("name:sq", feature.tags.get("name", ""))


class Centres(osmium.SimpleHandler):
    """Read explicitly identified administrative seats from OSM relation members."""

    def __init__(self):
        super().__init__()
        self.seats = {}  # relation -> member node
        self.county_seats = set()
        self.places = {}

    def relation(self, r):
        name = admin_name(r)
        if not (name.startswith("Bashkia ") or name.startswith("Qarku ")):
            return
        for member in r.members:
            if member.type == "n" and member.role == "admin_centre":
                self.seats[r.id] = member.ref
                # Two county relations omit the seat member. Both seats are
                # explicitly mapped on the eponymous municipality relation.
                if r.tags.get("admin_level") == "6" or name in {"Bashkia Vlorë", "Bashkia Gjirokastër"}:
                    self.county_seats.add(member.ref)


def spatial_data(path, props):
    centres = Centres()
    centres.apply_file(path)
    reports = json.loads((ROOT / "pipeline/albania/input/statistics/seat-geography.json").read_text())
    reported_seats = {v["municipalityId"]: int(node) for node, v in reports.items()
                      if v["role"] in ("municipal", "provisional")}
    seat_ids = set(centres.seats.values()) | set(reported_seats.values())
    nodes = (osmium.FileProcessor(path).with_filter(osmium.filter.EntityFilter(osmium.osm.NODE))
             .with_filter(osmium.filter.KeyFilter("place")))
    for node in nodes:
        if node.id in seat_ids:
            centres.places[node.id] = (node.tags.get("name") or admin_name(node),
                                       [round(node.location.lon, 5), round(node.location.lat, 5)])
    if len(centres.county_seats) != 12:
        raise ValueError("Expected a mapped seat in each county")
    factory = osmium.geom.WKBFactory()
    processor = (osmium.FileProcessor(path).with_areas()
                 .with_filter(osmium.filter.KeyFilter("admin_level"))
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.AREA)))
    geometries = {}
    for area in processor:
        name = admin_name(area)
        if area.tags.get("admin_level") != "7" or not name.startswith("Bashkia "):
            continue
        name = name.removeprefix("Bashkia ")
        name = NAMES.get(name, name)
        geom = from_wkb(factory.create_multipolygon(area))
        if not geom.is_valid or name in geometries:
            raise ValueError(f"Invalid or duplicate boundary for {name}")
        geometries[name] = geom
        item = props[name]
        item["osmRelation"] = area.orig_id()
        # Compute area on the full boundary. Display generalization must not affect density.
        area_km2 = GEOD.geometry_area_perimeter(orient_polygons(geom))[0] / 1_000_000
        item.update(areaKm2=round(area_km2, 2), density=round(item["population"] / area_km2, 2))
        midpoint = geom.representative_point()
        item["center"] = [round(midpoint.x, 5), round(midpoint.y, 5)]
        seat = reported_seats.get(item["id"], centres.seats.get(area.orig_id()))
        county_centres = [n for n in centres.county_seats if geom.covers(Point(centres.places[n][1]))]
        if county_centres:
            seat, = county_centres
            item["isCountySeat"] = True
        if seat is not None:
            seat_name, coordinates = centres.places[seat]
            if not geom.covers(Point(coordinates)):
                raise ValueError(f"Mapped seat outside {name}")
            item.update(seatName=seat_name, seat=coordinates)
            if seat == reported_seats.get(item["id"]):
                report = reports[str(seat)]
                if report["name"] != seat_name:
                    raise ValueError(f"Seat name disagrees with municipal report for {name}")
                item.update(seatRole=report["role"], seatSource=report["sources"][0]["url"])

    names = sorted(props, key=lambda n: int(props[n]["id"]))
    if set(geometries) != set(names) or sum(bool(i.get("isCountySeat")) for i in props.values()) != 12:
        raise ValueError("Incomplete municipality boundary or county seat coverage")
    polygons = [geometries[n] for n in names]
    if not coverage_is_valid(polygons):
        raise ValueError("Overlapping or unaligned input municipal boundaries")
    simplified = set_precision(coverage_simplify(polygons, 0.0018), 0.00001)
    if not coverage_is_valid(simplified) or any(g.is_empty for g in simplified):
        raise ValueError("Invalid simplified municipal coverage")

    features, county_polygons, county_props = [], defaultdict(list), {}
    for name, polygon in zip(names, simplified):
        item = props[name]
        features.append(feature(item, polygon))
        county_polygons[item["countyId"]].append(polygon)
        county = county_props.setdefault(item["countyId"], dict(id=item["countyId"], name=item["county"], population=0))
        county["population"] += item["population"]
    counties = [feature(county_props[c], union_all(county_polygons[c])) for c in sorted(county_props)]
    return features, counties


def feature(properties, geometry):
    return dict(type="Feature", id=properties["id"], properties=properties, geometry=mapping(orient_polygons(geometry)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/raw/albanian-terrain")
    parser.add_argument("--output", type=Path, default=ROOT / "pipeline/albania/input/municipalities.geojson")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    table7 = read_table(fetch(args.cache, "instat-table7.xlsx", CENSUS, TABLE7_HASH))
    table6 = read_table(fetch(args.cache, "instat-table6.xlsx", COUNTIES, TABLE6_HASH))
    classification = fetch(args.cache, "instat-classification-3488.html", CLASSIFICATION)
    props = census_data(table7, table6, classification)
    features, counties = spatial_data(fetch(args.cache, OSM.split("/")[-1], OSM, PBF_HASH), props)
    metadata = dict(
        censusYear=2023, population=table7[6][1], municipalityCount=len(features), countyCount=len(counties),
        boundarySnapshot="2026-01-01",
        method="Areas use the full WGS84 ellipsoidal OSM polygons, including inland waters within mapped boundaries. Density is 2023 resident population divided by this mapped area. Geometry is generalized for display. Center is a municipality label point. Seat uses an OSM administrative centre where available. Dropull and Finiq use the settlement identified by the municipality; seatSource records its published account.",
        sources=[
            dict(name="INSTAT · Population and Housing Census 2023, table 7", url=CENSUS, note="© INSTAT – Institute of Statistics. Resident population by municipality, sex and broad age group. Figures cover the whole municipality.", licenseUrl=INSTAT_POLICY),
            dict(name="INSTAT · Population and Housing Census 2023, table 6", url=COUNTIES, note="County totals independently reconcile the municipality figures."),
            dict(name="INSTAT · Administrative classifications", url=CLASSIFICATION, note="Version 3488 provides municipality identifiers and county membership. Dimal appears under its former name Ura Vajgurore in this classification."),
            dict(name="© OpenStreetMap contributors", url=OSM_LICENSE, note="Municipality boundaries and mapped administrative centres, Geofabrik Albania extract, 1 January 2026. OSM-derived spatial data are licensed under the Open Data Commons Open Database License (ODbL 1.0).", downloadUrl=OSM, licenseUrl="https://opendatacommons.org/licenses/odbl/1-0/"),
        ])
    bundle = dict(type="FeatureCollection", metadata=metadata, features=features, counties=counties)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(features)} municipalities, {len(counties)} counties, {metadata['population']:,} residents → {args.output}")


if __name__ == "__main__":
    main()
