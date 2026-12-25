"""Attach electricity observations to individually identified plants, preserving measurement basis."""
import json
from pathlib import Path

INPUT = Path(__file__).parent / "input/network/plant-generation.json"
ERE = "https://ere.gov.al/images/files/2026/07/14/RAPORTI_VJETOR_2025.pdf"
ERO = "https://www.ero-ks.org/zrre/sites/default/files/Publikimet/Raportet%20Vjetor/Raporti%20vjetor%202025.pdf"
ASK = "https://askapi.rks-gov.net/Custom/aa8b5c80-7e78-4d5e-8db9-cd0649269827.pdf"
URLS = {"ere_generation_2025": ERE, "ero_generation_2025": ERO, "ask_generation_2025": ASK}


def observations():
    return json.loads(INPUT.read_text())


def enrich(items, locate):
    rows = observations()["plants"]
    by_id = {r["id"]: r for r in items}
    for id, obs in rows.items():
        if "location" in obs:
            assert id not in by_id, id
            geo = obs["location"]
            row = dict(**locate(geo["coord"]), id=id, type=geo["type"], name=geo["name"],
                       url=geo["osm"], locationNote=geo["note"], locationEvidence=geo["url"])
            items.append(row)
        else:
            row = by_id[id]
        assert row["name"] == obs["site"], (id, row["name"])
        source = obs["ratingSource"]
        row.update(value=obs["mw"], capacityYear=2025, capacitySource=source, source=source,
                   source_url=URLS[source] + f"#page={obs['ratingPage']}", detail=obs["detail"])
        generation = []
        for raw in obs.get("generation", []):
            source = raw["source"]
            generation.append(dict(**raw, mwh=raw["value"] * (1000 if raw["unit"] == "GWh" else 1),
                                   year=2025, url=URLS[source] + f"#page={raw['page']}"))
        if row.get("generation_mwh") is not None:
            generation.append(dict(value=row["generation_mwh"], unit="MWh", mwh=row["generation_mwh"],
                                   year=row["year"], source="ask_energy_2024", url=row["generation_url"],
                                   basis="ASK annual energy balance", publisher="ASK", table="Table 26"))
        row["generation"] = generation
        row["year"] = 2025
        if generation:
            latest = generation[0]
            row.update(generation_mwh=latest["mwh"], generation_year=latest["year"],
                       generation_url=latest["url"], generation_source=latest["source"])


def sources(src):
    references = observations()["references"]
    records = []
    for key, ref in references.items():
        records.append(src(key, ref["title"], ref["publisher"], URLS[key] + "#page=" + str(ref["page"]),
                           ref["note"], "2025", ref["credit"], ["Energy Advisor", "Mapped power plants", "City View"],
                           ref["files"]))
    return records
