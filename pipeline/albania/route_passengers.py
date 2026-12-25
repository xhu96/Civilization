"""Measured 2024 airport pairs for TIA/PRN, distinct from scheduled services and cargo.

The build uses the checked-in snapshot. Run this module to refresh it from Eurostat and
the pinned OurAirports location file, then review changed observations before publication.
"""

from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

from .geo import GRID, project
from .route_freight import EUROSTAT, LOCAL, REUSE

INPUT = Path(__file__).with_name("input") / "network/eurostat_air_passengers.json"
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
REPORTERS = {
    "at": "Austria", "be": "Belgium", "ch": "Switzerland", "de": "Germany",
    "el": "Greece", "es": "Spain", "fr": "France", "hu": "Hungary", "it": "Italy",
    "nl": "Netherlands", "no": "Norway", "pl": "Poland", "ro": "Romania",
    "rs": "Serbia", "se": "Sweden", "tr": "Türkiye",
}
YEAR = 2024
OA = "https://ourairports.com/data/"
AIRPORTS = ("https://raw.githubusercontent.com/davidmegginson/ourairports-data/"
            "cfd8add57a269660852e1d2e61f198be73f87e64/airports.csv")
TIA = "https://www.tirana-airport.com/media/documents/1769690922697b572a2d637.pdf"
RAIL = "https://www.trainkos.com/wp-content/uploads/2026/03/RAPORT-VJETOR-2025.pdf#page=16"


def snapshot():
    return json.loads(INPUT.read_text(encoding="utf-8"))


def extract():
    def report(cc):
        url = f"{API}avia_par_{cc}?lang=en&freq=A&unit=PAS&tra_meas=PAS_CRD&time={YEAR}"
        raw = urlopen(url, timeout=60).read()
        table = json.loads(raw)
        # With all dimensions except the airport pair fixed, its index is the JSON-stat value offset.
        assert table["id"] == ["freq", "unit", "tra_meas", "airp_pr", "time"]
        assert table["size"] == [1, 1, 1, table["size"][3], 1]
        pairs = table["dimension"]["airp_pr"]["category"]
        observations = {}
        for pair, offset in pairs["index"].items():
            if not pair.endswith(("_AL_LATI", "_XK_BKPR")):
                continue
            count = table["value"].get(str(offset))
            if count is None:
                continue
            assert isinstance(count, int) and count >= 0 and pair.startswith(cc.upper() + "_")
            observations[pair] = {"passengers": count, "label": pairs["label"][pair]}
            flag = table.get("status", {}).get(str(offset))
            if flag:
                observations[pair]["status"] = flag
        return cc, dict(url=url, updated=table["updated"], sha256=hashlib.sha256(raw).hexdigest(),
                        observations=observations)

    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = dict(pool.map(report, REPORTERS))
    partners = {pair.split("_")[1] for table in reports.values() for pair in table["observations"]}
    raw = urlopen(AIRPORTS, timeout=60).read()
    airports = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        code = row["ident"]
        if code in partners:
            airports[code] = dict(name=row["name"], iata=row["iata_code"], country=row["iso_country"],
                                  lon=float(row["longitude_deg"]), lat=float(row["latitude_deg"]))
    assert airports.keys() == partners
    result = dict(year=YEAR, reports=reports, airports=airports, airport_file=AIRPORTS,
                  airport_sha256=hashlib.sha256(raw).hexdigest())
    INPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sources(src):
    data = snapshot()
    rows = [
        src("tia_traffic_2025", "Tirana International Airport · Air Traffic Report 2025",
            "Tirana International Airport", TIA, "Annual total of scheduled, charter and ad hoc passengers at TIA.",
            "2025", "Tirana International Airport · cited statistical observation", ["Commerce", "Airports"]),
        src("trainkos_line_2025", "Trainkos · annual report, section IV.2, table 4.2.1", "Trainkos",
            RAIL, "Counted passengers on the operating Prishtinë–Pejë line, including intermediate journeys. "
            "Passengers exempt from payment are unrecorded.", "2025", "Trainkos · cited statistical observation",
            ["Commerce", "Passenger services"]),
        dict(src("ourairports_locations", "Airport locations and identifiers", "OurAirports contributors", OA,
                 "Foreign passenger-pair airport locations, matched by ICAO code. Existing AIP positions are retained "
                 "where a freight route already uses the same airport.", "1 December 2026", "Public domain",
                 ["Passenger flights"], [dict(file="airports.csv", url=data["airport_file"], sha256=data["airport_sha256"])]),
             licenseUrl=OA),
    ]
    for cc, report in data["reports"].items():
        rows.append(dict(src(f"eurostat_passengers_{cc}", f"Air passengers by airport pair · {REPORTERS[cc]}",
                             "Eurostat", EUROSTAT + "AVIA_PAR_" + cc.upper(),
                             "Annual passengers carried in both directions on flights between the reporting airport and TIA or PRN. "
                             f"The atlas includes {len(data['reports'])} reporting countries. Eurostat is not responsible for this reuse.",
                             f"{YEAR} · source updated {report['updated'][:10]}", "© European Union, Eurostat",
                             ["Commerce", "Passenger flights"],
                             [dict(file="2024 passengers carried, annual JSON-stat", url=report["url"], sha256=report["sha256"])]),
                         licenseUrl=REUSE))
    return rows


def build(existing_zones):
    data = snapshot()
    known = {z["id"]: z for z in existing_zones}
    extra, routes = [], {}
    for cc, report in data["reports"].items():
        for pair, obs in report["observations"].items():
            reporter, partner, country, local = pair.split("_")
            assert known[local]["country"] == country and country in {"AL", "XK"} and reporter.lower() == cc
            site = data["airports"][partner]
            if partner not in known:
                x, y = (round(v, 2) for v in project(site["lon"], site["lat"]))
                cell = GRID.cell_at(x, y)
                short = obs["label"].split(" airport - ")[0].title()
                zone = dict(id=partner, short=short, name=site["name"], iata=site["iata"], kind="airport",
                            country=site["country"], anchor=dict(x=x, y=y, cell=cell if cell >= 0 else None),
                            url=f"https://ourairports.com/airports/{partner}/")
                known[partner] = zone
                extra.append(zone)
            known[partner]["iata"] = site["iata"]
            known[local]["iata"] = LOCAL[local][0]
            source = "eurostat_passengers_" + cc
            source_url = EUROSTAT + "AVIA_PAR_" + cc.upper()
            measurement = dict(scope="airport-pair", series=pair, reporting_country=reporter, year=data["year"],
                               unit="passengers", passengers=obs["passengers"], data_url=report["url"] + "&airp_pr=" + pair,
                               source=source, source_url=source_url)
            if "status" in obs:
                measurement["status"] = obs["status"]
            ends = (local, partner)
            if existing := routes.get(ends):
                first = existing["measurement"]
                if "reports" not in first:
                    existing["measurement"] = dict(scope="airport-pair", year=data["year"], unit="passengers",
                                                   passengers=None, reports=[first])
                existing["measurement"]["reports"].append(measurement)
            else:
                routes[ends] = dict(a=local, b=partner, kind="passengers", country=country, countries=[country],
                                    service_type="Measured air passengers", source=source, source_url=source_url, top_mode="air",
                                    tons_k=None, value_musd=None, tmiles_m=None, rank=None, modes={}, path=[],
                                    top_commodity=None, measurement=measurement)
    return extra, list(routes.values())


if __name__ == "__main__":
    extract()
