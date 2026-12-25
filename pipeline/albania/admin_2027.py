"""Build the legal-annex concordance without reallocating any 2023 observations."""

import json
from pathlib import Path

from .extract_reports import LAW, key
from .output import OUTPUT

INPUT = Path(__file__).parent / "input/administration"
NEW_LAW_SHA = "491983b5a5b7102b5739d8a0a141cbc3b2e3d5004eac9f8ea63d648de1ec4888"
NEW_LAW = f"https://www.qbz.gov.al/pdf/{NEW_LAW_SHA}.pdf"
OLD_LAW_SHA = "a6bedc46ac07f824c771e39b50d9fb083fcb0739890f448766b634731c391a97"

# Match the corresponding settlement lists on the cited annex pages.
UNIT_VARIANTS = {
    ("Skrapar", "Qendër Skrapar"): "Qendër",
    ("Bulqizë", "Martanesh"): "Krastë",
    ("Durrës", "Manëz"): "Manzë",
    ("Prrenjas", "Prrenjas"): "Përrenjas",
    ("Tiranë", "Krrabë"): "Kërrabë",
    ("Kamëz", "Kamëz"): "Kamzë",
}
TRANSFERS = {
    "Krujë": dict(settlement="Rinas", fromUnit="Nikël", toUnit="Rinas", toMunicipality="Tiranë", oldPage=3, newPage=25),
    "Vorë": dict(settlement="Domje", fromUnit="Bërxullë", toUnit="Rinas", toMunicipality="Tiranë", oldPage=10, newPage=25),
}
LIMITS = [
    "The annexes establish the named units and their municipal assignments. Matching names alone do not certify identical perimeters.",
    "The Rinas unit in the Tiranë annex lists two villages. Rinas came from Nikël in Krujë and Domje from Bërxullë in Vorë. Both former units remain listed under their existing municipalities.",
    "The 2014 annex lists Tiranë as one unit with 11 internal boroughs. The new annex lists 14 units within the city; it gives no ward-by-ward equivalence or boundaries.",
    "Article 3 retains the former jurisdiction until the 2027 elected bodies are constituted. Article 4 calls for technical boundary detail. No verified geospatial boundary file for the 46 municipalities is used here.",
]


def sources():
    return [
        dict(
            id="al_admin_2027", title="Albania · Municipal jurisdictions for the 2027 elections",
            publisher="Assembly of Albania / Official Publications Centre (QBZ)", homepage=NEW_LAW,
            vintage="Law 100/2026 and Law 115/2014",
            description="Read the 2014 and 2026 statutory annexes side by side. Article 3 regulates the transition and Article 4 requires technical boundary detail.",
            license="Published legal texts · factual municipal names and annex references; maps linked at source",
            used_for=["Almanac", "Municipal concordance"], files=[
                dict(file="Law 100/2026 · Article 3 and annex", url=NEW_LAW + "#page=3", sha256=NEW_LAW_SHA),
                dict(file="Law 115/2014 · historical annex", url=LAW, sha256=OLD_LAW_SHA),
            ],
        )
    ]


def build():
    historical = json.loads((INPUT / "law-115-2014-units.json").read_text())
    historical = {key(name): rows for name, rows in historical.items()}
    successors = json.loads((INPUT / "law-100-2026-units.json").read_text())
    world = json.loads((OUTPUT / "world.json").read_text())
    current = [m for m in world["counties"] if m["country"] == "AL"]
    assert set(historical) == {key(m["name"]) for m in current} and len(current) == 61
    assert len(successors) == 46 and sum(len(m["units"]) for m in successors) == 387
    result = []
    for qark in (s for s in world["states"] if s["country"] == "AL"):
        after = [m for m in successors if m["region"] == qark["name"]]
        ordinary_units = [(m, u) for m in after for u in m["units"] if not u["name"].startswith("Njësia Administrative nr.")]
        by_name = {key(u["name"]): (m, u) for m, u in ordinary_units}
        assert len(by_name) == len(ordinary_units), qark
        linked = set()
        previous = []
        for row in (m for m in current if m["state"] == qark["fips"]):
            name, units = row["name"], []
            for source in historical[key(name)]:
                unit = source["name"]
                entry = dict(name=unit, page=source["pdfPage"])
                if (name, unit) == ("Tiranë", "Tiranë"):
                    entry["successor"] = dict(municipality="Tiranë", unit="City of Tiranë · units 1–14", page=24)
                    entry["note"] = "Urban grouping. The annex gives no ward-by-ward equivalence."
                else:
                    match = key(UNIT_VARIANTS.get((name, unit), unit))
                    target, destination = by_name[match]
                    assert match not in linked, (qark, name, unit)
                    linked.add(match)
                    entry["successor"] = dict(municipality=target["name"], unit=destination["name"], page=destination["page"])
                units.append(entry)
            previous.append(dict(id=row["geoid"], name=name, units=units,
                                 transfers=[TRANSFERS[name]] if name in TRANSFERS else []))
        left = by_name.keys() - linked
        assert left == ({"rinas"} if qark["name"] == "Tiranë" else set()), (qark, left)
        result.append(dict(name=qark["name"], previous=previous, successors=[
            dict(name=m["name"], seat=m["seat"], page=m["page"],
                 unmatched=[u for u in m["units"] if u["name"].startswith("Njësia Administrative nr.")])
            for m in after
        ]))
    assert sum(len(r["successors"]) for r in result) == 46
    assert sum(len(m["units"]) for r in result for m in r["previous"]) == 373
    data = dict(oldUrl=LAW, newUrl=NEW_LAW, censusYear=2023, electionYear=2027,
                geography="annex-assignments", regions=result, limits=LIMITS)
    (OUTPUT / "admin-2027.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    build()
