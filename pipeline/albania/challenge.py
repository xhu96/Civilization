"""Build a geographically spread quiz pool from attributed atlas points."""
from collections import Counter, defaultdict
import hashlib
import json
import re
import unicodedata

from .geo import lonlat
from .output import OUTPUT

BANDS = ("landmark", "municipality", "region")


def normalize(name):
    plain = unicodedata.normalize("NFKD", name.casefold().replace("đ", "dj"))
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in plain if not unicodedata.combining(c))))


def order(point):
    return hashlib.sha256(("AlbCiv daily atlas v1/" + point["link"]).encode()).digest()


def spread(points, count):
    """Take one place per municipality per pass; ties are independent of input order."""
    by_municipality = defaultdict(list)
    for point in sorted(points, key=order):
        by_municipality[point["municipalityId"]].append(point)
    groups = list(by_municipality.values())
    result = []
    for offset in range(max(map(len, groups), default=0)):
        for group in groups:
            if offset < len(group):
                result.append(group[offset])
                if len(result) == count:
                    return result
    return result


def build():
    def read(name):
        return json.loads((OUTPUT / (name + ".json")).read_text())

    world = read("world")
    municipalities = {r["geoid"]: r for r in world["counties"]}
    regions = {r["fips"]: r["name"] for r in world["states"]}
    points = []

    def add(name, municipality, kind, link, url, lon, lat, aliases=(), priority=0, population=None):
        region = municipalities[municipality]
        observed = {(municipality, normalize(n)) for n in [name, *aliases] if n}
        if not url or not url.startswith("https://"):
            return
        points.append(dict(name=name, municipalityId=municipality, municipality=region["name"],
                           region=regions[region["state"]], country=region["country"], kind=kind,
                           link=link, url=url, lon=round(lon, 6), lat=round(lat, 6),
                           priority=priority, population=population, names=observed))

    for point in read("wonders")["wonders"]:
        lon, lat = lonlat(point["x"], point["y"])
        add(point["name"], point["county"], "World Heritage site", "site=wonder:" + point["id"],
            point["url"], point.get("lon", lon), point.get("lat", lat), priority=3)
    for city in read("cities"):
        kind = "Municipal seat" if city["isMunicipalSeat"] else "Settlement"
        add(city["name"], city["municipality_id"], kind, "city=" + city["id"], city["sourceUrl"],
            city["lon"], city["lat"], city.get("aliases", []), 3 if city["isMunicipalSeat"] else 2,
            city.get("population"))
    for place in read("gazetteer")["places"]:
        if place.get("city"):
            continue
        add(place["name"], place["municipality"], place["type"].capitalize(),
            "place=" + place["id"], "https://www.openstreetmap.org/node/" + place["id"].removeprefix("osm-"),
            place["lon"], place["lat"], place.get("aliases", []))

    groups = {}
    name_count = Counter((p["country"], normalize(p["name"])) for p in points)
    identities = Counter(alias for point in points for alias in point["names"])
    points = [p for p in points if all(identities[alias] == 1 for alias in p["names"])]
    for country in ("AL", "XK"):
        country_points = [p for p in points if p["country"] == country]
        landmarks = [p for p in country_points if p["priority"] == 3]
        towns = sorted((p for p in country_points if p["priority"] == 2),
                       key=lambda p: (-(p["population"] or 0), order(p)))
        landmarks += towns[:max(0, 60 - len(landmarks))]
        used = {p["link"] for p in landmarks}
        others = [p for p in country_points if p["link"] not in used]
        # Towns with atlas dossiers form the core of this tier; small settlements also get a municipal clue.
        local = spread([p for p in others if p["priority"] == 2], 120)
        if len(local) < 120:
            local += spread([p for p in others if p["priority"] == 0], 120 - len(local))
        used.update(p["link"] for p in local)
        regional = spread([p for p in others if p["link"] not in used], 120)
        groups[country] = {}
        for band, selected, minimum in zip(BANDS, (landmarks, local, regional), (60, 120, 120)):
            if len(selected) < minimum:
                raise ValueError(f"Too few {band} places in {country}")
            pool = []
            for p in sorted(selected, key=order):
                named_twice = name_count[(country, normalize(p["name"]))] > 1
                record = {k: v for k, v in p.items() if k not in ("priority", "population", "municipalityId", "names")}
                record["clue"] = (p["municipality"] + " municipality" if named_twice or band == "municipality"
                                  else p["region"] + (" qark" if country == "AL" else " district"))
                pool.append(record)
            groups[country][band] = pool
    path = OUTPUT / "challenge-places.json"
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(dict(version=1, groups=groups), ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)
    print("Atlas challenge:", {cc: {k: len(v) for k,v in tiers.items()} for cc,tiers in groups.items()})


if __name__ == "__main__":
    build()
