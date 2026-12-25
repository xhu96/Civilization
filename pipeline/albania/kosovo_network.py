"""Kosovo service listings and measured site indicators used by the offline atlas."""

ENERGY = "https://askapi.rks-gov.net/Custom/a8c318cf-95f1-4d68-98ca-7f00d1daa1d8.pdf"
AIR = "https://caa.rks-gov.net/prishtina-international-airport-adem-jashari-records-over-4-6-million-passengers-in-2025-a-13-increase-compared-to-2024/"
TIMETABLE = "https://www.trainkos.com/orari"
BUS = "https://tiranaparking.al/terminali-i-autobuseve-nderkombetare-dhe-kosoves/"
BUS_RETURN = "https://sap-rks.com/en/tickets/"
WHC_MAP = "https://whc.unesco.org/en/list/724/maps/"
WHC_NOM = "https://whc.unesco.org/uploads/nominations/724bis.pdf"
PBF = "https://download.geofabrik.de/europe/kosovo/kosovo-260101.osm.pbf"

# Gross installed MW and observed 2024 electricity generation in MWh. No
# cascade or company total is assigned to an individual hydroelectric station.
RATINGS = {
    "way/317500085": (610, 2043664, "A3, A4 and A5"),
    "way/317499965": (678, 3600420, "B1 and B2"),
    "relation/10753835": (32.4, 84230, "Air Energy–KITKA"),
    "relation/16413656": (103.41, 260878, "three SOWI units of 34.47 MW"),
    "way/909682824": (4.02, None, "HC Dikanci"),
    "way/638015942": (0.1, None, "PV LedLight Technology"),
    "way/887300644": (0.5, None, "PV ONIX SPA"),
    "way/1039461402": (0.4, None, "PV Eling"),
}
TYPES = [
    (
        "coal_plant",
        "Lignite power plant",
        "energy",
        "r-coal_plant",
        "#ac9480",
        "MW",
        "Coal-fired generating station with published installed capacity.",
    ),
    (
        "solar",
        "Solar plant",
        "energy",
        "r-solar",
        "#dfb847",
        "MW",
        "Named solar facility. Published capacity is shown where the plant could be identified in the ASK energy balance.",
    ),
    (
        "wind",
        "Wind farm",
        "energy",
        "r-wind",
        "#7fbbbc",
        "MW",
        "Mapped wind farm. Installed capacity and annual output refer to the whole installation.",
    ),
]
# The current UNESCO map table rounds to minutes. The nomination gives these
# component coordinates to seconds, and the register gives the serial IDs.
WONDERS = [
    (
        "decani",
        "Dečani Monastery",
        "724",
        "724-001",
        20 + 16 / 60 + 18 / 3600,
        42 + 32 / 60 + 48 / 3600,
        2004,
        "Medieval Monuments in Kosovo · monastery",
    ),
    (
        "pec",
        "Patriarchate of Peć Monastery",
        "724",
        "724-002bis",
        20 + 15 / 60 + 56 / 3600,
        42 + 39 / 60 + 40 / 3600,
        2006,
        "Medieval Monuments in Kosovo · monastery",
    ),
    (
        "ljevisa",
        "Church of the Virgin of Leviša",
        "724",
        "724-003bis",
        20 + 44 / 60 + 9 / 3600,
        42 + 12 / 60 + 41 / 3600,
        2006,
        "Medieval Monuments in Kosovo · church",
    ),
    (
        "gracanica",
        "Gračanica Monastery",
        "724",
        "724-004bis",
        21 + 11 / 60 + 36 / 3600,
        42 + 35 / 60 + 54 / 3600,
        2006,
        "Medieval Monuments in Kosovo · monastery",
    ),
]


def resources(records, locate):
    result = []
    for row in records:
        ref = row["ref"]
        pos = locate(row["coord"])
        assert pos["country"] == "XK", row
        mw, generation, match = RATINGS.get(ref, (None, None, None))
        detail = "Mapped facility. Annual output and capacity are unknown."
        if row["type"] in {"vineyard", "quarry"}:
            detail = "Largest mapped parcel of this type in the municipality, among closed OSM ways. Annual output is unknown."
        if mw is not None:
            detail = f"Installed capacity in the 2024 ASK energy balance ({match})."
        url = "https://www.openstreetmap.org/" + ref
        kind, fid = ref.split("/")
        result.append(
            dict(
                **pos,
                id=f"osm-{kind[0]}{fid}",
                name=row["name"],
                type=row["type"],
                value=mw,
                generation_mwh=generation,
                year=2024 if mw is not None else None,
                detail=detail,
                url=url,
                source_url=ENERGY + "#page=35" if mw is not None else url,
                generation_url=ENERGY + "#page=31" if generation is not None else None,
                source="ask_energy_2024" if mw is not None else "osm_kosovo",
            )
        )
    return result


def source_rows(src):
    return [
        src(
            "osm_kosovo",
            "Kosovo OpenStreetMap extract",
            "OpenStreetMap contributors / Geofabrik",
            "https://www.openstreetmap.org/copyright",
            "Municipal boundaries, administrative centres, public roads, railway tracks, terminal locations and selected economic sites.",
            "1 January 2026",
            "© OpenStreetMap contributors · ODbL 1.0",
            ["Map", "Infrastructure", "Resources", "Trade"],
            [
                {
                    "file": "kosovo-260101.osm.pbf",
                    "url": PBF,
                    "sha256": "dfbfb8a7225b0c7c176d13b270cec062326fdf89d28fca98bfa32b527c0710fe",
                    "bytes": 30292194,
                    "retrieved": "2026-11-28",
                }
            ],
        ),
        src(
            "ask_energy_2024",
            "Bilanci vjetor i energjisë 2024 · pp. 31, 35",
            "Kosovo Agency of Statistics",
            ENERGY + "#page=35",
            "Installed electrical capacity (MW) of individually identified plants. Annual generation in MWh from Table 26 for matched plants or wind farm totals.",
            "2024 · published June 2025 (preliminary)",
            "© Kosovo Agency of Statistics. Reproduction authorized with attribution.",
            ["Energy", "Resources"],
        ),
        src(
            "caa_prn_2025",
            "Prishtina International Airport · passengers in 2025",
            "Kosovo Civil Aviation Authority / LKIA",
            AIR,
            "Annual passengers served, as reported by the operator. Both directions combined, at one airport.",
            "2025 · published 20 January 2026",
            "© Kosovo Civil Aviation Authority · cited figures",
            ["Commerce", "Airports"],
        ),
        src(
            "unesco_724",
            "Medieval Monuments in Kosovo · serial property 724",
            "UNESCO World Heritage Centre",
            WHC_MAP,
            "Four components inscribed in 2004 and 2006. Site coordinates to seconds follow the official nomination file. The UNESCO register lists Serbia as State Party.",
            "World Heritage List · accessed 28 November 2026",
            "© UNESCO · factual coordinates and designations",
            ["Wonders", "Culture"],
            [
                {
                    "file": "724bis.pdf",
                    "url": WHC_NOM,
                    "sha256": "1cdb6ccbfd204ef4ec89ecab88621c9a8e7d658689ff1db452463bb881125a6f",
                    "bytes": 23568679,
                    "retrieved": "2026-11-28",
                }
            ],
        ),
        src(
            "trainkos_peja",
            "Prishtinë–Pejë regular train timetable",
            "Trainkos Sh.A.",
            TIMETABLE,
            "Passenger services in both directions.",
            "Consulted 28 November 2026",
            "Trainkos · factual service listing",
            ["Commercial services"],
        ),
        src(
            "tirana_prishtina",
            "Tiranë East terminal · Kosovo coach services",
            "Tirana Parking",
            BUS,
            "Published departures from Tiranë to Prishtinë. The Prishtinë bus station also lists the return service.",
            "Consulted 28 November 2026",
            "© Tirana Parking · factual service listing",
            ["Commercial services"],
        ),
        src(
            "prishtina_bus",
            "Prishtinë bus station · ticketed destinations",
            "Stacioni i Autobusëve Prishtinë",
            BUS_RETURN,
            "Published passenger coach services from Prishtinë to Tiranë.",
            "Consulted 28 November 2026",
            "Stacioni i Autobusëve Prishtinë · factual service listing",
            ["Commercial services"],
        ),
    ]
