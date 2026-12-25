"""Compile Albanian transport, economic sites and cultural heritage for the USciv renderer."""

import json
from pathlib import Path

from pipeline.albania import kosovo_network as xk, plant_generation, route_freight, route_passengers
from pipeline.albania.geo import GRID, project
from pipeline.build.infrastructure import links_of, sample_cells
from pipeline.core.geo import Shape, geojson_rings

from .output import OUTPUT as WEB

BASE = Path(__file__).resolve().parent
INPUT = BASE / "input/network"

OSM = "https://www.openstreetmap.org"
OSM_CREDIT = "© OpenStreetMap contributors · Open Database License 1.0"
PBF = "https://download.geofabrik.de/europe/albania/albania-260101.osm.pbf"
PORT_PDF = "https://www.instat.gov.al/media/fpnh2joj/transporti-2025-final.pdf"
AL_CUSTOMS = "https://www.dogana.gov.al/dokument/7048/buletini-tregtia-me-jashte-janar-dhjetor-2025"
TRAINKOS_REPORT = "https://trainkos.com/publikimet/hap?file=https%3A%2F%2Fwww.trainkos.com%2Fwp-content%2Fuploads%2F2026%2F03%2FRAPORT-VJETOR-2025.pdf"
KESH = "https://www.kesh.al/en/service/drin-cascade/"
WHC = "https://whc.unesco.org/en/list/"
CAPACITY = {"osm-w449926364": 500, "osm-w337011902": 600, "osm-w433413661": 250}
LOCAL_SOURCE = {
    "dpa_ferries": (
        "Durrës Port Authority",
        "Ferry terminal services",
        "https://durresport.al/berths-terminals/",
    ),
    "starlines": ("StarLines", "Brindisi–Vlorë ferry", "https://starlines.it/it/"),
    "finikas": ("Finikas Lines", "Corfu–Sarandë ferry", "https://finikas-lines.com/"),
    "koman_ferry": (
        "Komani Lake Ferry Berisha",
        "Koman–Fierzë timetable",
        "https://komanilakeferry.com/timetables-and-prices/",
    ),
}
LANDMARKS = [
    (
        "butrint",
        "Butrint",
        "570",
        "570ter",
        20 + 1 / 60 + 15.42 / 3600,
        39 + 44 / 60 + 44.635 / 3600,
        1992,
        "Archaeological site",
    ),
    (
        "berat",
        "Berat · Historic Centre",
        "569",
        "569bis-002",
        19 + 56 / 60 + 49 / 3600,
        40 + 42 / 60 + 8 / 3600,
        2008,
        "Historic city quarter",
    ),
    (
        "gjirokaster",
        "Gjirokastër · Museum City",
        "569",
        "569-001",
        20 + 8 / 60 + 27 / 3600,
        40 + 4 / 60 + 27 / 3600,
        2005,
        "Historic city quarter",
    ),
]
TERMINALS = {
    "durres_bari": ("Durrës", 828617203),
    "bari": ("Bari", 3143807000),
    "durres_ancona": ("Durrës", 2619602926),
    "ancona": ("Ancona", 12618285380),
    "vlore": ("Vlorë", 2614985001),
    "brindisi": ("Brindisi", 6631787855),
    "sarande": ("Sarandë", 828717479),
    "corfu": ("Corfu", 828717455),
    "koman": ("Koman", 274294571),
    "fierze": ("Fierzë", 454639191),
}
SERVICES = [
    ("durres_bari", "bari", "dpa_ferries", "Adriatic ferry"),
    ("durres_ancona", "ancona", "dpa_ferries", "Adriatic ferry"),
    ("vlore", "brindisi", "starlines", "Passenger and vehicle ferry"),
    ("sarande", "corfu", "finikas", "Passenger ferry"),
    ("koman", "fierze", "koman_ferry", "Seasonal lake ferry"),
]
RESOURCE_TYPES = [
    (
        "hydro",
        "Hydroelectric plant",
        "energy",
        "r-hydro",
        "#48a9c6",
        "MW",
        "Named mapped hydro plants. KESH publishes installed capacity for three Drin plants.",
    ),
    (
        "quarry",
        "Quarry",
        "mineral",
        "r-coal_mine",
        "#c0aa92",
        "",
        "Mapped quarry footprint. Albanian parcels have a mineral tag or quarry name.",
    ),
    (
        "vineyard",
        "Vineyard",
        "agri",
        "l-farmland",
        "#ba7aac",
        "",
        "Mapped vineyard. Albanian parcels also carry an explicit grape crop tag.",
    ),
    (
        "orchard",
        "Olive grove",
        "agri",
        "l-forest",
        "#a8be69",
        "",
        "Orchard with an explicit olive tree tag.",
    ),
]


def load(name):
    return json.loads((INPUT / (name + ".json")).read_text())


def write(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )


def position(coord):
    return tuple(round(d, 2) for d in project(*coord))


def locator(world):
    boundaries = json.loads((BASE / "input/municipalities.geojson").read_text())
    shapes = [
        (feature["properties"]["id"], Shape(geojson_rings(feature["geometry"])))
        for feature in boundaries["features"]
        + json.loads((BASE / "input/kosovo-municipalities.geojson").read_text())[
            "features"
        ]
    ]
    by_county = {}
    for i, county in enumerate(world["county"]):
        if county >= 0 and world["owner"][i] >= 0:
            by_county.setdefault(world["counties"][county]["geoid"], []).append(i)
    land = [i for cells in by_county.values() for i in cells]

    def locate(coord, county=None):
        x, y = position(coord)
        # Statistical membership follows the true point (or reported port municipality),
        # even when the renderer must move its sprite onto a neighbouring land tile.
        if county is None:
            county = next((id for id, shape in shapes if shape.contains(*coord)), None)
        cell = GRID.cell_at(x, y)
        choices = by_county[county] if county else land
        if cell not in choices:

            def distance(i):
                cx, cy = GRID.center(*GRID.col_row(i))
                return (cx - x) ** 2 + (cy - y) ** 2

            cell = min(choices, key=distance)
        county_id = world["counties"][world["county"][cell]]["geoid"]
        return {
            "x": x,
            "y": y,
            "cell": cell,
            "country": "XK" if county_id.startswith("XK-") else "AL",
            "county": county_id,
            "cbsa": county_id,
            "state": world["states"][world["owner"][cell]]["abbr"],
        }

    return locate


def make_network(world, osm, corridors):
    roads, rail = {}, set()
    lines = list(osm["lines"])
    lines.extend(("corridor", e["road"], e["path"]) for e in corridors["edges"])
    # Preserve important classified names when adjacent roads coincide on the grid.
    priority = {"trunk": 0, "major": 1, "corridor": 2}
    for kind, ref, pts in lines:
        for run in sample_cells(GRID, [project(*pt) for pt in pts]):
            for a, b in links_of(GRID, run):
                if min(world["owner"][a], world["owner"][b]) < 0:
                    continue
                if kind == "rail":
                    rail.add((a, b, 0))
                else:
                    record = (priority[kind], ref or "")
                    if (a, b) not in roads or record < roads[a, b]:
                        roads[a, b] = record
    return [
        [a, b, min(1, t), r or None] for (a, b), (t, r) in sorted(roads.items())
    ], sorted(rail)


def sources():
    def src(id, title, publisher, homepage, desc, vintage, license, used, files=()):
        return {
            "id": id,
            "title": title,
            "publisher": publisher,
            "homepage": homepage,
            "description": desc,
            "vintage": vintage,
            "license": license,
            "used_for": used,
            "files": list(files),
        }

    data = [
        src(
            "osm_albania",
            "Albania OSM extract",
            "OpenStreetMap contributors / Geofabrik",
            OSM + "/copyright",
            "Municipal corridors, major roads, railway tracks, ferry terminals, airport footprints and economic sites. Geographic names and locations reflect the mapped snapshot.",
            "1 January 2026",
            OSM_CREDIT,
            ["Infrastructure", "Resources", "Trade", "City View"],
            [
                {
                    "file": "albania-260101.osm.pbf",
                    "url": PBF,
                    "sha256": "fc4b49bc43dcfe771f64f67673edfc061a79d6bd13cd59821ca6e2f3466a0697",
                    "bytes": 51455502,
                    "retrieved": "2026-11-28",
                }
            ],
        ),
        src(
            "al_customs_exports",
            "Albania’s foreign trade bulletin · Table 17",
            "Albanian Customs",
            AL_CUSTOMS,
            "Annual tonnage of Albanian exports by destination country. Kosovo is the destination country. The table does not identify the route, terminal or mode for this observation.",
            "January–December 2025",
            "Albanian Customs · cited statistical observation",
            ["Commerce"],
            [dict(url=AL_CUSTOMS, sha256="8779e9efe094228225225e54660dd6e84d0937e15bc835b0d813550bd5800a07")],
        ),
        src(
            "trainkos_freight",
            "Trainkos annual report · Table 4.1.1",
            "Trainkos",
            TRAINKOS_REPORT,
            "Net freight tonnes across the operator, with 2024 as the comparator. The reported 2025 zero concerns Trainkos freight operations.",
            "2024–2025",
            "Trainkos · cited statistical observations",
            ["Commerce"],
        ),
        src(
            "instat_ports",
            "Transporti në shifra 2025 · Table 7",
            "INSTAT / Ministry of Infrastructure and Energy",
            PORT_PDF + "#page=21",
            "Annual goods loaded and unloaded by port, in thousands of metric tonnes. Durrës includes MBM at Porto Romano. Rounded to 100 tonnes.",
            "2025",
            "Copyright © Instituti i Statistikave – Tiranë. All rights reserved. Source attribution required.",
            ["Commerce", "Ports"],
            [
                {
                    "file": "transporti-2025-final.pdf",
                    "url": PORT_PDF,
                    "sha256": "ca7587a2821706428678188c18eac6d645cdb4fb32dae9285cb8e4cdf18adfc6",
                    "bytes": 7371636,
                    "retrieved": "2026-11-28",
                }
            ],
        ),
        src(
            "kesh_drin",
            "Hydropower plants of the Drin cascade",
            "KESH",
            KESH,
            "Installed nameplate capacity for Fierzë, Koman and Vau i Dejës.",
            "Accessed 28 November 2026",
            "KESH · cited facts only",
            ["Resources", "Energy"],
        ),
        src(
            "unesco_570",
            "Butrint · maps and coordinates",
            "UNESCO World Heritage Centre",
            WHC + "570/maps/",
            "Coordinates of the inscribed property. Inscribed in 1992.",
            "World Heritage List · accessed 28 November 2026",
            "© UNESCO · factual coordinates and designation",
            ["Wonders"],
        ),
        src(
            "unesco_569",
            "Historic Centres of Berat and Gjirokastra · component map",
            "UNESCO World Heritage Centre",
            WHC + "569/maps/",
            "Two component locations. Inscribed in 2005 and extended in 2008.",
            "World Heritage List · accessed 28 November 2026",
            "© UNESCO · factual coordinates and designation",
            ["Wonders"],
        ),
        src(
            "limion_port",
            "Port location",
            "Marina Limion",
            "https://marinalimion.com/practical-info/location.html",
            "Operator coordinates for the freight port near Sarandë. The passenger ferry uses another terminal.",
            "Accessed 28 November 2026",
            "Marina Limion · cited coordinates",
            ["Ports"],
        ),
    ]
    for key, (publisher, title, url) in LOCAL_SOURCE.items():
        data.append(
            src(
                key,
                title,
                publisher,
                url,
                "Documented passenger or vehicle service between two named terminals. The service listing supplies no pair-specific freight observation.",
                "Accessed 28 November 2026",
                publisher + " · cited service facts",
                ["Commercial services"],
            )
        )
    return data + xk.source_rows(src) + route_freight.source_rows(src) + route_passengers.sources(src) + plant_generation.sources(src)


def build():
    world = json.loads((WEB / "world.json").read_text())
    if world["grid"] != GRID.to_dict() or len(world["states"]) != 19:
        raise ValueError("Build the Albanian world before infrastructure")
    locate = locator(world)
    osm, corridors, gaz = load("osm_lines"), load("network"), load("resources")
    hydro_capacity = {
        r["siteId"]: r["capacityMW"]
        for r in load("landmarks")["items"]
        if r["kind"] == "hydro"
    }
    assert hydro_capacity == CAPACITY and len(corridors["nodes"]) == 61
    items, ports = [], []
    for s in gaz["sites"]:
        pos = locate(s["coord"], s["municipality"])
        if s["kind"] == "port":
            obs = s["freightObservation"]
            ports.append(
                dict(
                    **pos,
                    id=s["id"],
                    name=s["name"],
                    url=s["url"],
                    type="coastal",
                    year=int(obs["period"]),
                    metric_tonnes=obs["tonnes"],
                    tons=None,
                    source_url=PORT_PDF + "#page=21",
                    note=obs.get("note"),
                    domestic=None,
                    foreign=None,
                    imports=None,
                    exports=None,
                )
            )
        else:
            mw = CAPACITY.get(s["id"])
            detail = (
                "KESH installed generating capacity."
                if mw is not None
                else "Mapped site. Output and capacity unpublished in this inventory."
            )
            if s.get("mappedResource"):
                detail = f"Mapped resource: {s['mappedResource']}. Annual output unavailable."
            items.append(
                dict(
                    **pos,
                    id=s["id"],
                    name=s["name"],
                    type=s["kind"],
                    value=mw,
                    detail=detail,
                    url=s["url"],
                    source_url=KESH if mw is not None else s["url"],
                )
            )
    kosovo = load("kosovo_osm")
    items.extend(xk.resources(kosovo["sites"], locate))
    plant_generation.enrich(items, locate)
    xk_corridors = load("kosovo_corridors")
    assert len(xk_corridors["nodes"]) == 38
    for key in ("nodes", "edges"):
        corridors[key].extend(xk_corridors[key])
    osm["lines"].extend(kosovo["lines"])
    ports.sort(key=lambda p: -p["metric_tonnes"])
    assert [p["metric_tonnes"] for p in ports] == [7750100, 227300, 215700, 38700]
    for rank, p in enumerate(ports, 1):
        p["rank"] = rank
    airports = []
    for way, name, iata, coord in osm["airports"] + kosovo["airports"]:
        airports.append(
            dict(
                **locate(coord),
                id=iata,
                name=name,
                city={"TIA": "Tiranë", "KFZ": "Kukës", "PRN": "Prishtinë"}[iata],
                hub=None,
                enplanements=None,
                enplanements_prev=None,
                cargo_lbs=None,
                year=2025 if iata in ("TIA", "PRN") else None,
                passengers_total={"TIA": 11640044, "PRN": 4600484}.get(iata),
                source={"TIA": "tia_traffic_2025", "PRN": "caa_prn_2025"}.get(iata),
                source_url={"TIA": route_passengers.TIA, "PRN": xk.AIR}.get(iata),
                url=f"{OSM}/way/{way}",
                art_tier=0 if iata in ("TIA", "PRN") else 2,
            )
        )
    roads, rail = make_network(world, osm, corridors)
    outlines = []
    harbour_records = [dict(**r, name="Porti i Durrësit") for r in osm["harbour"]]
    for row in load("landmarks")["items"] + harbour_records:
        if "geometry" not in row:
            continue
        geom = row["geometry"]
        polys = (
            geom["coordinates"]
            if geom["type"] == "MultiPolygon"
            else [geom["coordinates"]]
        )
        rings = [
            [v for point in ring for v in position(point)]
            for poly in polys
            for ring in poly
        ]
        outlines.append(
            {
                "id": row["id"],
                "country": "AL",
                "kind": row["kind"],
                "name": row["name"],
                "rings": rings,
            }
        )
    rules = {
        "roads": "OSM motorways, trunk and primary roads, with traced public road connections between municipal centres. Lines follow neighbouring hex centres.",
        "rail": "OSM main tracks tagged railway=rail, excluding service tracks. This layer records mapped infrastructure only.",
        "ports": "Four seaports in INSTAT Transporti në shifra 2025, table 7. Annual cargo volume in metric tonnes.",
        "airports": "Mapped IATA-coded aerodrome footprints in the 1 January 2026 OSM extract.",
    }
    hub_names = {hub["id"]: hub["name"] for hub in corridors["nodes"]}
    connections = []
    for e in corridors["edges"]:
        points = [project(*p) for p in e["path"]]
        cells = list(
            dict.fromkeys(
                c for run in sample_cells(GRID, points) for c in run if c >= 0
            )
        )
        connections.append(
            {
                "id": e["id"],
                "country": "XK" if e["from"].startswith("XK-") else "AL",
                "name": hub_names[e["from"]] + " – " + hub_names[e["to"]],
                "km": e["km"],
                "road": e["road"],
                "cells": cells,
            }
        )
    infra = {
        "version": 1,
        "vintage": {"osm": "2026-01-01", "ports": 2025},
        "sources": [
            "osm_albania",
            "instat_ports",
            "limion_port",
            "osm_kosovo",
            "caa_prn_2025",
            "tia_traffic_2025",
        ],
        "rules": rules,
        "road_classes": [
            {"id": "trunk", "name": "Motorway or trunk road"},
            {"id": "major", "name": "Primary road or municipal connection"},
        ],
        "rail_tiers": [{"id": "main", "name": "Railway track"}],
        "hubs": {},
        "roads": roads,
        "rail": rail,
        "ports": ports,
        "airports": airports,
        "outlines": outlines,
        "corridors": connections,
    }
    write(WEB / "infrastructure.json", infra)
    types = [
        {
            "id": id,
            "name": name,
            "category": cat,
            "emoji": "",
            "icon": icon,
            "color": color,
            "unit": unit,
            "description": desc,
            "source": "osm_kosovo"
            if id in {"wind", "solar", "coal_plant"}
            else "osm_albania",
        }
        for id, name, cat, icon, color, unit, desc in RESOURCE_TYPES + xk.TYPES
    ]
    for typ in types:
        id = typ["id"]
        if id == "hydro":
            typ["sources"] = ["osm_albania", "kesh_drin", "osm_kosovo", "ask_energy_2024"]
        elif id in {"vineyard", "quarry"}:
            typ["sources"] = ["osm_albania", "osm_kosovo"]
        elif id in {"solar", "wind", "coal_plant"}:
            typ["sources"] = ["osm_kosovo", "ask_energy_2024"]
        else:
            typ["sources"] = [typ["source"]]
        if typ["category"] == "energy":
            typ["sources"] += ["ero_generation_2025", "ask_generation_2025"]
            if id in {"hydro", "solar"}:
                typ["sources"].append("ere_generation_2025")
            if id == "solar":
                typ["sources"].append("osm_albania")
    write(WEB / "resources.json", {"types": types, "items": items})
    wonders = []
    for key, name, prop, ref, lon, lat, year, detail in LANDMARKS + xk.WONDERS:
        pos = locate([lon, lat])
        wonders.append(
            dict(
                **pos,
                id=key,
                name=name,
                short=name.split(" ·")[0],
                kind="landmark",
                rank=None,
                cells=[pos["cell"]],
                curated=True,
                rule="world_heritage",
                source="unesco_" + prop,
                url=WHC + prop + "/maps/",
                coordinates_url=xk.WHC_NOM if prop == "724" else None,
                register_url="https://data.unesco.org/api/explore/v2.1/catalog/datasets/whc001/records"
                f"?where=id_no%3D{prop}&select=name_en,id_no,date_inscribed,secondary_dates,category&limit=1",
                metrics={"year": year, "unesco": ref},
                detail=detail,
            )
        )
    write(
        WEB / "wonders.json",
        {
            "version": 1,
            "vintage": {"unesco": "2026-11-28"},
            "sources": ["unesco_569", "unesco_570", "unesco_724"],
            "rules": [
                {
                    "id": "world_heritage",
                    "kind": "landmark",
                    "kinds": ["landmark"],
                    "text": "Selected UNESCO World Heritage components at their published geographic coordinates.",
                }
            ],
            "national": {},
            "wonders": wonders,
        },
    )
    nodes = {node: (lon, lat) for node, _, lon, lat in osm["terminals"]}
    terminals = {}
    for key, (name, node) in TERMINALS.items():
        country = (
            "IT"
            if key in {"ancona", "bari", "brindisi"}
            else ("GR" if key == "corfu" else "AL")
        )
        terminals[key] = [name, nodes[node], f"node/{node}", country]
    terminals.update(kosovo["terminals"])
    zones = []
    for key, (name, coord, ref, country) in terminals.items():
        x, y = position(coord)
        cell = GRID.cell_at(x, y)
        municipality = locate(coord)["county"] if country in {"AL", "XK"} else None
        zones.append(
            {
                "id": key,
                "short": name,
                "name": name,
                "kind": "terminal",
                "country": country,
                "states": [],
                "counties": 0,
                "cities": [municipality] if municipality else [],
                "anchor": {
                    "x": x,
                    "y": y,
                    "cell": cell if cell >= 0 else None,
                    "city": municipality,
                },
                "url": OSM + "/" + ref,
                "partners": [],
                "totals_musd": {},
            }
        )
    services = [
        (a, b, src, typ, "water", ["AL"], LOCAL_SOURCE[src][2])
        for a, b, src, typ in SERVICES
    ]
    services.extend(
        [
            (
                "prishtina_station",
                "peja_station",
                "trainkos_peja",
                "Scheduled passenger train",
                "rail",
                ["XK"],
                xk.TIMETABLE,
            ),
            (
                "tirana_east",
                "prishtina_bus",
                "tirana_prishtina",
                "Cross-border passenger coach",
                "coach",
                ["AL", "XK"],
                xk.BUS,
            ),
        ]
    )
    routes = [
        {
            "a": a,
            "b": b,
            "kind": "service",
            "country": countries[0],
            "countries": countries,
            "service_type": typ,
            "source": src,
            "source_url": url,
            "return_url": xk.BUS_RETURN if mode == "coach" else None,
            "top_mode": mode,
            "top_commodity": None,
            "value_musd": None,
            "tons_k": None,
            "tmiles_m": None,
            "rank": None,
            "modes": {},
            "path": [],
        }
        for a, b, src, typ, mode, countries, url in services
    ]
    freight_zones, freight_routes = route_freight.build(airports)
    passenger_zones, passenger_routes = route_passengers.build(freight_zones)
    write(
        WEB / "trade.json",
        {
            "version": 1,
            "vintage": "Service listings consulted 28 November 2026 · Eurostat passenger pairs 2024 · freight observations 2019–2024",
            "year": None,
            "sources": [
                "osm_albania",
                *LOCAL_SOURCE,
                "osm_kosovo",
                "tirana_prishtina",
                "prishtina_bus",
                "trainkos_peja",
                "al_customs_exports",
                "trainkos_freight",
                "trainkos_line_2025",
                "ourairports_locations",
                *dict.fromkeys(r["source"] for r in freight_routes),
                *dict.fromkeys(r["source"] for r in passenger_routes),
            ],
            "rule": "Arcs link documented services or exact airport pairs with measured passengers or freight. The line total includes intermediate journeys.",
            "path_note": "Arcs are schematic connections between the named endpoints.",
            "units": {"tons_k": "thousand metric tonnes"},
            "modes": [
                {"id": "water", "name": "Ferry"},
                {"id": "rail", "name": "Passenger train"},
                {"id": "coach", "name": "Passenger coach"},
                {"id": "air", "name": "Air transport"},
            ],
            "commodities": {},
            "national_musd": {},
            "zones": zones + freight_zones + passenger_zones,
            "routes": routes + freight_routes + passenger_routes,
            "line_passengers": [
                dict(scope="rail-line", countries=["XK"], service_a="prishtina_station", service_b="peja_station",
                     operator="Trainkos", year=2025, passengers=88036, unit="passengers",
                     source="trainkos_line_2025", source_url=route_passengers.RAIL),
            ],
            "freight": [
                dict(scope="country-pair", countries=["AL", "XK"], origin="AL", destination="XK",
                     year=2025, tonnes=1021084, source="al_customs_exports"),
                dict(scope="operator", countries=["XK"], operator="Trainkos", mode="rail",
                     year=2024, tonnes=1984.66, source="trainkos_freight"),
                dict(scope="operator", countries=["XK"], operator="Trainkos", mode="rail",
                     year=2025, tonnes=0, source="trainkos_freight"),
            ],
        },
    )
    write(INPUT / "network_sources.json", sources())
    print(
        f"{len(roads)} road links, {len(rail)} rail links, {len(ports)} ports, {len(airports)} airports; "
        f"{len(items)} resource sites, {len(wonders)} UNESCO components, "
        f"{len(routes)} commercial services, {len(freight_routes)} measured freight pairs, {len(passenger_routes)} measured passenger pairs."
    )


if __name__ == "__main__":
    build()
