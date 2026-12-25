"""Assemble the attribution catalog used by every data-facing panel."""
import json
from pathlib import Path

from . import admin_2027, heritage, population_density, settlement_history
from .output import OUTPUT
INPUT = Path(__file__).parent / "input"


def build():
    sources = {}
    for name in ("statistics-sources.json", "terrain-sources.json", "network/network_sources.json"):
        for record in json.loads((INPUT / name).read_text()):
            if record["id"] in sources and sources[record["id"]] != record:
                raise ValueError(f"Conflicting source ID: {record['id']}")
            sources[record["id"]] = record
    for record in [*heritage.sources(), *admin_2027.sources(), *settlement_history.read()["sources"], population_density.source()]:
        if record["id"] in sources:
            raise ValueError(f"Duplicate source ID: {record['id']}")
        sources[record["id"]] = record
    terms = {
        "esa_worldcover": "https://creativecommons.org/licenses/by/4.0/",
        "cop_dem": "https://registry.opendata.aws/copernicus-dem/",
        "natural_earth": "https://www.naturalearthdata.com/about/terms-of-use/",
        "osm_hydro": "https://opendatacommons.org/licenses/odbl/1-0/",
        "osm_albania": "https://opendatacommons.org/licenses/odbl/1-0/",
    }
    for source_id, url in terms.items():
        sources[source_id]["licenseUrl"] = url
    out = OUTPUT / "sources.json"
    temporary = out.with_suffix(".part")
    temporary.write_text(json.dumps(list(sources.values()), ensure_ascii=False, separators=(",", ":")) + "\n")
    temporary.replace(out)


if __name__ == "__main__":
    build()
