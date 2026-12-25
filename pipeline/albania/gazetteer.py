"""Build the search-only settlement index from the two dated OSM extracts."""

from collections import Counter
import json
from pathlib import Path

from . import kosovo_statistics as ask, settlement_history
from .output import OUTPUT

INPUT = Path(__file__).parent / "input"

# Two multilingual nodes refer to the same Lubishtë in Viti. Both points are in
# KCA cadastral zone 70101028, 123 m apart; ASK Census 2024 lists one Lubishtë.
# Other same-name points can be separate places even inside one municipality.
DUPLICATES = {5326272251: 2401263785}


def add_settlement_census(places, cities, reviewed=None):
    manifest = ask.read("sources.json")
    sources = {f"XK-{code:02}": manifest[f"settlements-{code:02}"] for code in range(1, 39)}
    rows = {mid: ask.settlement_table(source)[0] for mid, source in sources.items()}

    reserved = set()
    for city in cities:
        if city.get("populationSource") != "ask_settlements":
            continue
        mid = city["municipality_id"]
        # Use the same first numeric row as the City View, including its curated aliases.
        key = next(name for name in ask.settlement_names(city)
                   if name in rows[mid] and rows[mid][name][1] is not None)
        if (mid, key) in reserved or rows[mid][key][1] != city["population"]:
            raise ValueError(f"ASK row for City View {city['id']} is duplicate or inconsistent")
        reserved.add((mid, key))

    matches = {}
    claims = Counter()
    for place in places:
        mid = place["municipality"]
        if mid not in rows or "city" in place:
            continue
        # The graph includes unpublished values so a missing cell cannot hide an ambiguous identity.
        candidates = [(mid, name) for name in ask.settlement_names(place) if name in rows[mid]]
        matches[place["id"]] = candidates
        claims.update(candidates)

    for place in places:
        candidates = matches.get(place["id"], [])
        if len(candidates) != 1:
            continue
        row = candidates[0]
        if claims[row] != 1 or row in reserved:
            continue
        mid, key = row
        name, value = rows[mid][key]
        if value is not None:
            place["settlementPopulation"] = dict(name=name, residents=value)
            reserved.add(row)

    if reviewed:
        by_id = {place["id"]: place for place in places}
        # Release only the prior rows explicitly identified by the independent review.
        for point_id, record in reviewed.items():
            place = by_id[point_id]
            previous = place.get("settlementPopulation")
            if "city" in place or previous != record.get("replaces"):
                raise ValueError(f"Unexpected previous ASK observation for {point_id}")
            if previous:
                reserved.remove((place["municipality"], ask.normalize(previous["name"])))
        for point_id, record in reviewed.items():
            place = by_id[point_id]
            mid, name, value = (record[field] for field in ("municipality", "name", "residents"))
            row_key = ask.normalize(name)
            if (mid, row_key) in reserved:
                raise ValueError(f"ASK row already used for {point_id} / {mid} / {name}")
            if (place["municipality"] != mid or sources[mid]["url"] != record["statisticalUrl"]
                    or type(value) is not int or rows[mid].get(row_key) != (name, value)):
                raise ValueError(f"Reviewed ASK row disagrees with the pinned source for {point_id}")
            place["settlementPopulation"] = dict(name=name, residents=value, identity=record["identity"])
            label = record.get("displayName", place["name"])
            if label != place["name"]:
                if record.get("keepPreviousLabel", True):
                    place["aliases"] = list(dict.fromkeys([place["name"], *place.get("aliases", [])]))
                place["name"] = label
            reserved.add((mid, row_key))

    return dict(year=2024, source="ask_settlements", tables={mid: src["url"] for mid, src in sources.items()})


def reviewed_places():
    review = INPUT / "kosovo-statistics/settlement-review.json"
    return json.loads(review.read_text())["approved"] if review.is_file() else {}


def build():
    cities = json.loads((OUTPUT / "cities.json").read_text())
    by_node = {int(c["sourceUrl"].rsplit("/", 1)[1]): c for c in cities
               if c["sourceUrl"].startswith("https://www.openstreetmap.org/node/")}
    corrections = json.loads((INPUT / "kosovo-statistics/settlement-aliases.json").read_text())
    redirects = DUPLICATES | {int(node): v["locationNode"] for node, v in corrections.items() if "locationNode" in v}
    places = {}
    for folder in ("statistics", "kosovo-statistics"):
        for p in json.loads((INPUT / folder / "places.json").read_text()):
            node = p["osmNode"]
            if node in redirects:
                continue
            municipality = p["municipality_id"]
            if node in places:
                raise ValueError(f"Duplicate OSM settlement node {node}")
            lon, lat = p["coord"]
            row = {"id": f"osm-{node}", "name": p["name"], "municipality": municipality,
                   "type": p["placeType"], "lon": lon, "lat": lat}
            aliases = [name for name in p.get("aliases", []) if name != p["name"]]
            if aliases:
                row["aliases"] = list(dict.fromkeys(aliases))
            if "formerUnit" in p:
                row["formerUnit"] = p["formerUnit"]
            if city := by_node.get(node):
                if city["municipality_id"] != municipality:
                    raise ValueError(f"OSM node {node} disagrees with the existing city municipality")
                row["city"] = city["id"]
            places[node] = row
    if not set(by_node).issubset(places) or not set(redirects.values()).issubset(places):
        raise ValueError("Existing city or corrected location is missing from the settlement index")
    rows = [places[node] for node in sorted(places)]
    albanian_history = settlement_history.read()["approved"]
    for row in rows:
        if "city" not in row and (history := settlement_history.for_place(albanian_history, row["id"], row["municipality"])):
            row["populationHistory"] = history
    census = add_settlement_census(rows, cities, reviewed_places())
    result = {"version": 2, "date": "2026-01-01", "license": "ODbL-1.0",
              "attribution": "© OpenStreetMap contributors", "licenseUrl": "https://www.openstreetmap.org/copyright",
              "sourceUrls": {cc: f"https://download.geofabrik.de/europe/{country}/{country}-260101.osm.pbf"
                             for cc, country in (("AL", "albania"), ("XK", "kosovo"))},
              "redirects": {f"osm-{old}": f"osm-{new}" for old, new in redirects.items()},
              "settlementCensus": census, "places": rows}
    (OUTPUT / "gazetteer.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
    return result


if __name__ == "__main__":
    index = build()
    observations = [row["settlementPopulation"] for row in index["places"] if "settlementPopulation" in row]
    print(f"{len(index['places']):,} searchable OSM locations; {len(observations):,} additional ASK counts "
          f"({sum(row['residents'] == 0 for row in observations)} published zeros)")
