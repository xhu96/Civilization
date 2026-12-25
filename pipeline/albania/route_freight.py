"""Map published Eurostat airport-pair observations to trade arcs."""

import json
from pathlib import Path

from pipeline.albania.geo import GRID, project

INPUT = Path(__file__).with_name("input") / "network/eurostat_air_freight.json"
EUROSTAT = "https://ec.europa.eu/eurostat/databrowser/product/page/"
REUSE = "https://ec.europa.eu/eurostat/help/copyright-notice"
REPORTERS = {"at": "Austria", "rs": "Serbia", "si": "Slovenia", "tr": "Türkiye"}
LOCAL = {"LATI": ("TIA", "Tiranë–Rinas"), "BKPR": ("PRN", "Prishtinë")}
# Aerodrome reference points (latitude, longitude) from the linked civil AIPs.
PARTNERS = {
    "LTFJ": ("İstanbul Sabiha Gökçen", (40, 53, 54), (29, 18, 33),
             "https://www.dhmi.gov.tr/AIPDocuments/LT_AD_2_LTFJ_en.pdf"),
    "LTBU": ("Tekirdağ Çorlu", (41, 7, 46), (27, 54, 23),
             "https://www.dhmi.gov.tr/AIPDocuments/LT_AD_2_LTBU_en.pdf"),
    "LYBE": ("Belgrade Nikola Tesla", (44, 49, 10), (20, 18, 25),
             "https://smatsa.rs/upload/vfraip/published/pdf/adr/VFR_LY_AD_2_LYBE_2-1-1_en.pdf"),
    "LOWW": ("Wien-Schwechat", (48, 6, 37), (16, 34, 11),
             "https://eaip.austrocontrol.at/lo/261002/ad_2_loww.htm"),
    "LJLJ": ("Ljubljana Brnik", (46, 13, 28), (14, 27, 22),
             "https://aim.sloveniacontrol.si/aim/AIP/LJ_AD_2_LJLJ_en.pdf"),
}


def snapshot():
    return json.loads(INPUT.read_text(encoding="utf-8"))


def source_rows(src):
    return [
        dict(src(
            f"eurostat_{dataset}",
            f"Freight and mail routes · {REPORTERS[dataset[-2:]]}",
            "Eurostat",
            EUROSTAT + dataset.upper(),
            "Annual tonnes of freight and mail loaded and unloaded for named airport pairs "
            "(B1). Airports are identified by ICAO code. AlvaCiv extracts annual observations "
            "and projects airport locations. Eurostat is not responsible for this reuse.",
            f"Data updated {series['updated'][:10]} · accessed 29 November 2026",
            "© European Union, Eurostat",
            ["Commerce · measured air freight"],
            [{"file": "Filtered annual airport-pair data (JSON)", "url": series["url"]}],
        ), licenseUrl=REUSE)
        for dataset, series in snapshot().items()
    ]


def _degrees(dms):
    degrees, minutes, seconds = dms
    return degrees + minutes / 60 + seconds / 3600


def build(airports):
    by_iata = {airport["id"]: airport for airport in airports}
    zones = {}
    routes = []
    for dataset, series in snapshot().items():
        for pair, obs in series["observations"].items():
            reporter, partner, country, local = pair.split("_")
            iata, short = LOCAL[local]
            airport = by_iata[iata]
            assert reporter.lower() == dataset[-2:] and airport["country"] == country
            if local not in zones:
                zones[local] = dict(
                    id=local, kind="airport", short=short, name=f"{short} ({local})", country=country,
                    anchor={key: airport[key] for key in ("x", "y", "cell")}, url=airport["url"],
                )
            if partner not in zones:
                name, lat, lon, url = PARTNERS[partner]
                x, y = (round(v, 2) for v in project(_degrees(lon), _degrees(lat)))
                cell = GRID.cell_at(x, y)
                zones[partner] = dict(
                    id=partner, kind="airport", short=name, name=f"{name} ({partner})", country=reporter,
                    anchor=dict(x=x, y=y, cell=cell if cell >= 0 else None), url=url,
                )
            total = obs["FRM_LD_NLD"]
            routes.append(dict(
                a=local, b=partner, kind="freight", country=country, countries=[country],
                service_type="Air freight and mail", source=f"eurostat_{dataset}",
                source_url=EUROSTAT + dataset.upper(), top_mode="air", top_commodity=None,
                tons_k=total / 1000, value_musd=None, tmiles_m=None, rank=None, modes={}, path=[],
                measurement=dict(
                    scope="airport-pair", series=pair, year=obs["year"], tonnes=total,
                    # "Unloaded" is inbound to the foreign reporting airport, i.e. from a to b.
                    ab_tonnes=obs["FRM_NLD"], ba_tonnes=obs["FRM_LD"], data_url=series["url"],
                ),
            ))
    return list(zones.values()), routes
