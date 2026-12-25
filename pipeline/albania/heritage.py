"""Add separately sourced World Heritage reference points to the atlas."""

import json

from .networks import locator, write
from .output import OUTPUT


WHC = "https://whc.unesco.org/en/"
TERMS = WHC + "syndication"
REGISTER = "https://data.unesco.org/api/explore/v2.1/catalog/datasets/whc001/records"
PROPERTIES = {
    "99": ("Natural and Cultural Heritage of the Ohrid region", "7366", "43 COM 8B.9", 2019),
    "1133": ("Ancient and Primeval Beech Forests of Europe", "6879", "41 COM 8B.7", 2017),
}

# Site names and reference positions checked against the current component tables.
# UNESCO lists latitude and longitude in that order. `locator` uses longitude first.
POINTS = (
    ("ohrid-albania", "Lake Ohrid · Albanian shore", "99", "99quater-002",
     (40, 58, 2.26), (20, 40, 33.98), "landmark", "Mixed natural and cultural World Heritage"),
    ("lumi-i-gashit", "Lumi i Gashit", "1133", "1133quinquies-012",
     (42, 27, 54), (20, 4, 22.8), "natural", "Ancient beech forest in the Albanian Alps"),
    ("rrajce", "Rrajcë", "1133", "1133quinquies-013",
     (41, 12, 11), (20, 30, 2), "natural", "Primeval beech forest in Shebenik"),
)


def decimal(dms):
    degree, minute, second = dms
    return round(degree + minute / 60 + second / 3600, 7)


def maps(property_id):
    return f"{WHC}list/{property_id}/maps/"


def decision_link(number):
    return f"{WHC}decisions/{number}/"


def sources():
    return [
        dict(
            id=f"unesco_{property_id}", title=title, publisher="UNESCO World Heritage Centre",
            homepage=maps(property_id), vintage=f"{year} inclusion · component registers consulted 1 December 2026",
            description=(f"The register identifies the Albanian component points. Decision {decision} documents inclusion. "
                         "AlvaCiv displays the factual identifiers and reference points. The linked site provides the original maps."),
            license="UNESCO World Heritage Centre · source maps subject to WHC reuse terms",
            licenseUrl=TERMS, used_for=["Wonders", "Culture Advisor", "Almanac"],
            files=[dict(file=f"Decision {decision}", url=decision_link(number)),
                   dict(file="Property-level record · UNESCO DataHub · CC BY-SA 4.0",
                        url=f"{REGISTER}?where=id_no%3D{property_id}&limit=1")],
        )
        for property_id, (title, number, decision, year) in PROPERTIES.items()
    ]


def build():
    path = OUTPUT / "wonders.json"
    data = json.loads(path.read_text())
    locate = locator(json.loads((OUTPUT / "world.json").read_text()))
    additions = []
    for key, name, property_id, reference, lat_dms, lon_dms, kind, description in POINTS:
        lat, lon = decimal(lat_dms), decimal(lon_dms)
        pos = locate([lon, lat])
        assert pos["country"] == "AL", (name, pos)
        _, decision, _, year = PROPERTIES[property_id]
        additions.append(dict(
            **pos, id=key, name=name, short=name.split(" · ")[0], kind=kind,
            rank=None, cells=[pos["cell"]], curated=True, rule="world_heritage",
            source=f"unesco_{property_id}", url=maps(property_id),
            register_url=f"{REGISTER}?where=id_no%3D{property_id}&limit=1",
            decisionUrl=decision_link(decision), representation="reference-point", lat=lat, lon=lon,
            metrics=dict(year=year, unesco=reference),
            detail=f"{description}. UNESCO reference point {lat:.6f}° N, {lon:.6f}° E. See UNESCO for the footprint.",
        ))
    ids = {w["id"] for w in additions}
    data["wonders"] = [w for w in data["wonders"] if w["id"] not in ids] + additions
    data["sources"] = list(dict.fromkeys([*data["sources"], *(w["source"] for w in additions)]))
    data["vintage"]["unesco"] = "2026-12-01"
    for rule in data["rules"]:
        if rule["id"] == "world_heritage" and "natural" not in rule["kinds"]:
            rule["kinds"].append("natural")
    write(path, data)


if __name__ == "__main__":
    build()
