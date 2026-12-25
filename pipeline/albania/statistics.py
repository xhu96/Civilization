# /// script
# dependencies = ["openpyxl==3.1.5", "xlrd==2.0.2"]
# ///
"""Build Albanian statistics in the original static map contracts from the bundled source tables."""

from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from openpyxl import load_workbook
import xlrd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.albania.extract_reports import DATA, LAW, key
from pipeline.albania.geo import GRID, project
from pipeline.albania import crop_yearbook, household_economy as pay, kosovo_statistics as xk, regional_employment, settlement_history

from pipeline.albania.output import OUTPUT as OUT

INPUT = DATA.parent
BASE_URL = "https://www.instat.gov.al"
CENSUS = BASE_URL + "/media/13652/tab7.xlsx"
POLICY = BASE_URL + "/media/nvfpwhqj/dissemination-policy-guideline.pdf"
CENSUS_PAGE = BASE_URL + "/en/themes/censuses/census-of-population-and-housing/"
GDP = BASE_URL + "/media/ce2fx4da/llogarit%C3%AB_rajonale_n%C3%AB_shqip%C3%ABri_2021-2024_draft.xlsx"
ENTERPRISES = BASE_URL + "/media/11uhxzpy/tab-1.xlsx"
CEREALS = BASE_URL + "/media/ajbmjpur/t2-prodhimi-i-bimeve-te-arave-2025.xlsx"
CULTURE = BASE_URL + "/media/fnmbl1ax/t5.xls"

YIELDS = [
    (
        "food",
        "Food",
        "🌾",
        "#7fbf3f",
        "t",
        crop_yearbook.SOURCE,
        "Tonnes of cereals harvested in 2025. The INSTAT Agriculture Statistical Yearbook reports them by municipality, qark and country.",
    ),
    (
        "production",
        "Production",
        "⚙️",
        "#d9823b",
        "enterprises",
        "instat_enterprises",
        "Active goods-producing enterprises at the end of 2024. INSTAT business register, table 1, excluding farmers. Counts by municipality, qark and nation.",
    ),
    (
        "gold",
        "Gold",
        "💰",
        "#f4cc54",
        "ALL",
        "instat_gdp",
        "Gross domestic product at current prices in Albanian lek (ALL), 2024. INSTAT regional accounts, table B.2. Published for each qark and the country.",
    ),
    (
        "science",
        "Science",
        "🔬",
        "#62b7d8",
        "residents",
        "instat_education",
        "Residents aged 15+ with a short-cycle tertiary, bachelor’s, master’s or doctoral qualification. INSTAT Census 2023, municipal table 2.10. A measure of educational attainment; the qark and national totals sum municipalities.",
    ),
    (
        "culture",
        "Culture",
        "🎭",
        "#b980ce",
        "visits",
        "instat_culture",
        "Recorded visits to museums, archaeological parks, castles and other monuments under the ministry, 2025. INSTAT culture table 5. Nationwide only; repeat visits count.",
    ),
]


def read(name):
    return json.loads(name.read_text())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")


def table(file, sheet=None):
    book = load_workbook(DATA / file, read_only=True, data_only=True)
    try:
        return list((book[sheet] if sheet else book.active).values)
    finally:
        book.close()


def descriptors():
    years = {"food": 2025, "production": 2024, "gold": 2024, "science": 2023, "culture": 2025}
    return [
        dict(key=k, label=n, emoji=e, icon="y-" + k, color=c, unit=u, year=years[k], source=s, description=d, industries=[])
        for k, n, e, c, u, s, d in YIELDS
    ]


def metrics(gdp=None, food=None, prod=None, science=None, culture=None):
    return dict(food=food, production=prod, gold=gdp, science=science, culture=culture)


def socioeconomic():
    atlas = read(INPUT / "municipalities.geojson")
    muni = {f["id"]: f["properties"].copy() for f in atlas["features"]}
    names = {key(r["name"]): r for r in muni.values()}
    reports = read(DATA / "reports.json")
    all_edu = {}
    urban = {}
    for report in reports.values():
        for name, values in report["education"].items():
            r = names[name]
            r["report_url"] = report["url"]
            r["education_url"] = report["url"] + f"#page={report['education_page']}"
            r["housing_url"] = report["url"] + f"#page={report['housing_page']}"
            r["housing"] = dict(
                zip(("dwellings", "occupied_dwellings", "unoccupied_dwellings"), report["housing"][name])
            )
            assert sum(values[1:]) == values[0] == r["age15to64"] + r["age65plus"]
            r["edu_counts"] = dict(
                less_than_hs=sum(values[1:5]) + values[10],
                high_school=values[5] + values[6],
                some_college=values[7],
                bachelors=values[8],
                graduate=values[9],
            )
            r["science"] = sum(values[7:10])
            all_edu[name] = values
        urban.update(
            {
                k: (n, report["url"], report["city_pages"].get(k))
                for k, n in report["urban_population"].items()
            }
        )
    national_housing = table("dwellings.xlsx")
    for category, i in zip(("dwellings", "occupied_dwellings", "unoccupied_dwellings"), (5, 10, 15)):
        assert sum(m["housing"][category] for m in muni.values()) == national_housing[i][2]
    assert len(all_edu) == len(muni) == 61
    census = table("population.xlsx")
    for row in census[7:]:
        if isinstance(row[1], int):
            r = names[key(row[0])]
            assert list(row[1:5]) == [r[k] for k in ("population", "age0to14", "age15to64", "age65plus")]
    prefectures = table("prefectures.xlsx")
    pubpref = dict(zip(prefectures[4][3:], prefectures[5][3:]))
    for name, total in pubpref.items():
        assert sum(r["population"] for r in muni.values() if r["county"] == name) == total
    ent = table("enterprises.xlsx")
    idx = ent[3].index(2024)
    reported_goods = {"albania": ent[5][idx + 1]}
    for row in ent[6:]:
        if isinstance(row[1], str) and row[1].startswith("QARKU "):
            reported_goods[key(row[1][6:])] = row[idx + 1]
        k = key(row[1] or "")
        if k in names:
            names[k]["enterprises"], names[k]["production"], services = row[idx : idx + 3]
            if isinstance(services, int):
                assert names[k]["production"] + services == names[k]["enterprises"]
            else:
                assert services == names[k]["production"] == "c"
                names[k]["production"] = None
    assert sum(v for k, v in reported_goods.items() if k != "albania") == ent[5][idx + 1]
    rgn = {}
    for sheet, prop, unit in (("Table B.2.", "gdp", 1_000_000), ("Table B.8.", "gdp_per_capita", 1_000)):
        rows = table("gdp.xlsx", sheet)
        col = rows[3].index(2024)
        for row in rows:
            if row[1] == "AL" or isinstance(row[1], str) and row[1].startswith("AL") and len(row[1]) == 5:
                k = key(row[4]) if row[4] else "albania"
                # INSTAT's B.2 workbook and the recovered AlbCiv table use million lek as precision.
                rgn.setdefault(k, {})[prop] = (
                    round(row[col]) * unit if prop == "gdp" else round(row[col] * unit)
                )
    grain = table("agriculture.xlsx")
    for row in grain:
        if isinstance(row[0], int):
            rgn[key(row[1])]["cereals"] = round(row[2], 2)
        elif "Total" in str(row[0]):
            rgn["albania"]["cereals"] = round(row[2], 2)
    assert abs(sum(v["cereals"] for k, v in rgn.items() if k != "albania") - rgn["albania"]["cereals"]) < 1
    crops = crop_yearbook.read()["municipalities"]
    assert crops.keys() == names.keys()
    local_cereals = defaultdict(float)
    for name, m in names.items():
        m["agriculture"] = crops[name]
        local_cereals[key(m["county"])] += crops[name]["cereals"]
    assert all(math.isclose(total, rgn[county]["cereals"], abs_tol=0.04) for county, total in local_cereals.items())
    assert math.isclose(math.fsum(local_cereals.values()), rgn["albania"]["cereals"], abs_tol=0.04)
    b = xlrd.open_workbook(DATA / "culture.xls").sheet_by_index(0)
    culture = int(b.cell_value(7, b.row_values(3).index(2025)))
    assert culture == sum(int(b.cell_value(i, 5)) for i in range(4, 7))
    for k, v in reported_goods.items():
        rgn[k]["production"] = v
    return muni, urban, rgn, culture, reports


def age_counts(r):
    return dict(child=r["age0to14"], midlife=r["age15to64"], elder=r["age65plus"])


def people(members):
    def row(groups):
        counts = {k: sum(group[k] for group in groups) for k in groups[0]}
        n = sum(counts.values())
        shares = {k: round(v / n, 6) for k, v in counts.items()}
        raw = {k: 10 * v / n for k, v in counts.items()}
        figures = {k: math.floor(v) for k, v in raw.items()}
        for k in sorted(raw, key=lambda k: figures[k] - raw[k])[: 10 - sum(figures.values())]:
            figures[k] += 1
        return dict(total=n, counts=counts, shares=shares, figures=figures)

    ages = row([age_counts(m) for m in members])
    edu = row([m["edu_counts"] for m in members])
    return dict(age=ages, education=edu, specialists=[])


def economic_record(population, yields):
    return dict(
        population=population,
        yields=yields,
        gdp=yields["gold"],
        gdp_year=2024 if yields["gold"] is not None else None,
        employed=None,
        jobs={},
        gdp_by_industry=None,
        median_income=None,
        median_rent=None,
        home_value=None,
        unemployment=None,
        rent_burden=None,
        growth=None,
        growth_years=None,
    )


def rankings(records, keys):
    for r in records:
        r["ranks"] = {}
    for k in keys:

        def value(r):
            return r["yields"].get(k, r.get(k))

        ordered = sorted([r for r in records if value(r) is not None], key=lambda r: -value(r))
        for i, r in enumerate(ordered):
            r["ranks"][k] = i + 1
        for r in records:
            r["ranks"].setdefault(k, None)


def compose():
    w = read(OUT / "world.json")
    muni, urban, rgn, culture, reports = socioeconomic()
    al = list(muni.values())
    for m in al:
        m.update(country="AL", educationDenominator=m["age15to64"] + m["age65plus"], estimated=False)
    kosovo, xk_nation = xk.load()
    muni.update(kosovo)
    employment = regional_employment.read()["employment"]["rows"]
    connections = read(DATA / "household-internet.json")["municipalities"]
    assert connections.keys() == muni.keys()
    for mid, connection in connections.items():
        assert 0 <= connection["connected"] <= connection["households"] and connection["households"] > 0
        muni[mid]["householdInternet"] = connection
    paid = pay.read()
    assert set(paid["municipal"]) | set(paid["declared"]) == muni.keys()
    for mid, wage in paid["municipal"].items():
        muni[mid]["gross_wage"] = wage["value"]
    for mid, wage in paid["declared"].items():
        muni[mid]["declared_wage"] = wage["value"]
    xk_rows = list(kosovo.values())
    assert len(w["states"]) == 19 and len(w["counties"]) == 99
    members = defaultdict(list)
    for i, county in enumerate(w["county"]):
        if county >= 0 and w["owner"][i] >= 0:
            members[w["counties"][county]["geoid"]].append(i)
    seats = read(DATA / "seats.json")
    extras = read(DATA / "places.json")
    seat_geography = read(DATA / "seat-geography.json")
    preserved = read(DATA / "preserved-villages.json")
    xk_points = xk.read("places.json")
    settlement_aliases = xk.read("settlement-aliases.json")
    historical_populations = xk.read("historical-population.json")
    albanian_history = settlement_history.read()["approved"]
    missing_population_notes = xk.read("missing-population-notes.json")
    xk_by_osm = {p["osmNode"]: p for p in xk_points}
    replacement_nodes = {alias["locationNode"] for alias in settlement_aliases.values() if "locationNode" in alias}
    seats.extend(p for p in xk_points if "id" in p)
    extras.extend(p for p in xk_points if "id" not in p and p["osmNode"] not in replacement_nodes)
    used = set()
    vertices = []
    places = []
    by_osm = {p["osmNode"]: p for p in extras}
    national_production = rgn["albania"]["production"]
    national_firms = sum(r["enterprises"] for r in al)
    national_tertiary = {
        cc: sum(r["science"] for r in rows) / sum(r["educationDenominator"] for r in rows)
        for cc, rows in [("AL", al), ("XK", xk_rows)]
    }
    for p in seats:
        p.update(
            isMunicipalSeat=True,
            municipality_id=p["id"],
            placeType=p.get("placeType") or by_osm.get(p.get("osmNode"), {}).get("placeType", "town"),
        )
    seat_ids = {p["osmNode"] for p in seats if "osmNode" in p}
    # Keep documented administrative centres searchable alongside towns and the spaced village sample.
    named_centres = {int(node) for node in seat_geography}
    more = [p for p in extras if p["osmNode"] not in seat_ids
            and (p["placeType"] in ("town", "city") or p["osmNode"] in named_centres)]
    included = seat_ids | named_centres
    villages = [p for p in extras if p["placeType"] == "village" and p["osmNode"] not in included]
    for point in seats + more:
        vertices.append(project(*point["coord"]))
    for mid in muni:
        if mid in preserved:
            # Moving a seat changes the spacing algorithm. Keep the villages with existing public links.
            for node in preserved[mid]:
                point = by_osm[node]
                if point["municipality_id"] != mid or point["placeType"] != "village" or node in included:
                    raise ValueError(f"Invalid village sample for municipality {mid}")
                more.append(point)
                vertices.append(project(*point["coord"]))
            continue
        pool = [p for p in villages if p["municipality_id"] == mid]
        for _ in range(3):
            if not pool:
                break

            def dist(p):
                x, y = project(*p["coord"])
                return min((x - a) ** 2 + (y - b) ** 2 for a, b in vertices)

            choice = max(pool, key=dist)
            if dist(choice) < (16 * 4) ** 2:
                break
            vertices.append(project(*choice["coord"]))
            more.append(choice)
            pool.remove(choice)
    for p in seats + more:
        m = muni[p["municipality_id"]]
        country = m["country"]
        kosovar = country == "XK"
        census_alias = settlement_aliases.get(str(p.get("osmNode"))) if kosovar else None
        if census_alias and "locationNode" in census_alias:
            # Retain the established City View ID while using the point inside the verified cadastral zone.
            location = xk_by_osm[census_alias["locationNode"]]
            assert location["municipality_id"] == m["id"]
            assert xk.normalize(location["name"]) == xk.normalize(census_alias["name"])
            p = {**p, "coord": location["coord"],
                 "sourceUrl": f"https://www.openstreetmap.org/node/{location['osmNode']}",
                 "pointSource": f"OSM named settlement verified in Kosovo CadastreZone {census_alias['cadastreZone']}"}
        x, y = project(*p["coord"])
        anchor = GRID.cell_at(x, y)
        primary = bool(p.get("isMunicipalSeat"))
        if not primary and (anchor in used or anchor not in members[m["id"]]):
            continue
        if primary:
            anchor = min(
                (i for i in members[m["id"]] if i not in used),
                key=lambda i: math.dist((x, y), GRID.center(*GRID.col_row(i))),
            )
        used.add(anchor)
        aliases = p.get("aliases", [])
        if kosovar:
            if census_alias:
                assert census_alias["municipality"] == m["id"]
                assert xk.normalize(census_alias["name"]) in m["settlements"]
                aliases = [*aliases, census_alias["name"]]
                p = {**p, "aliases": aliases}
            matched = xk.locate(p, m)
            observed = (matched, m["settlement_url"], None) if matched is not None else None
        else:
            observed = urban.get(key(p["name"]))
            if observed and observed[1] != m["report_url"]:
                observed = None
        city = economic_record(
            observed[0] if observed else None,
            metrics(
                food=m["agriculture"]["cereals"] if primary and not kosovar else None,
                prod=m["production"] if primary else None,
                science=m["science"] if primary else None,
            ),
        )
        special = []
        fraction = m["production"] / m["enterprises"] if m["production"] is not None else None
        lq = fraction / (national_production / national_firms) if fraction is not None else 0
        if primary and lq >= 1.25:
            special = [
                dict(
                    district="industrial_zone",
                    label="Goods-producing enterprises",
                    ratio=round(lq, 3),
                    description=f"{fraction:.1%} of registered enterprises in {m['name']} municipality produce goods ({lq:.2f}× the national share). Register at end-2024, excluding farmers.",
                    source="instat_enterprises",
                    url=ENTERPRISES,
                )
            ]
        tertiary = m["science"] / m["educationDenominator"]
        tertiary_reference = national_tertiary[country]
        if primary and tertiary / tertiary_reference >= 1.25:
            special.append(
                dict(
                    district="campus",
                    label="Tertiary attainment",
                    ratio=round(tertiary / tertiary_reference, 3),
                    description=f"{tertiary:.1%} of residents aged 15+ in {m['name']} municipality completed tertiary education ({tertiary / tertiary_reference:.2f}× the national share). "
                    + (
                        "ASK Census 2024, enumerated residents."
                        if kosovar
                        else "INSTAT Census 2023, table 2.10."
                    ),
                    source="ask_education" if kosovar else "instat_education",
                    url=m["education_url"],
                )
            )
        city.update(
            id=m["id"] if primary else "osm-" + str(p["osmNode"]),
            name=p["name"],
            full=f"{m['name']} municipality · {m['county']} "
            + ("district · Kosovo" if kosovar else "qark · Albania"),
            country=country,
            countryName="Kosovo" if kosovar else "Albania",
            censusYear=2024 if kosovar else 2023,
            aliases=aliases,
            estimated=m["estimated"],
            populationSource=("ask_settlements" if kosovar else "instat_education") if observed else None,
            ageSource="ask_census" if kosovar else "instat_census",
            educationSource="ask_education" if kosovar else "instat_education",
            housingSource="ask_housing" if kosovar else "instat_housing",
            populationNote=("Municipal population and age include ASK estimates. " + xk.ENUM_NOTE)
            if m["estimated"]
            else None,
            municipality=m["name"],
            municipality_id=m["id"],
            states=[m["countyId"]],
            isQarkSeat=bool(primary and m.get("isCountySeat")),
            isMunicipalSeat=primary,
            capital=primary and m["name"] in ("Tiranë", "Prishtinë"),
            metro=primary,
            placeType=p["placeType"],
            x=round(x, 2),
            y=round(y, 2),
            cell=anchor,
            lon=p["coord"][0],
            lat=p["coord"][1],
            sourceUrl=p.get("sourceUrl") or f"https://www.openstreetmap.org/node/{p['osmNode']}",
            pointSource=p.get("pointSource") or p.get("seatSource", "OSM named settlement"),
            populationSourceUrl=(observed[1] + (f"#page={observed[2]}" if observed[2] else ""))
            if observed
            else None,
            censusSourceUrl=m.get("census_url", CENSUS),
            educationSourceUrl=m["education_url"],
            housing=m["housing"] if primary else None,
            housingSourceUrl=m["housing_url"] if primary else None,
            householdInternet=m["householdInternet"] if primary else None,
            municipal_population=m["population"] if primary else None,
            age=age_counts(m) if primary else None,
            education=m["science"] if primary else None,
            enterprises=m["enterprises"] if primary else None,
            specializations=special,
            footprint=members[m["id"]] if primary else [anchor],
            counties=[m["id"]],
            pop_series=None,
            peers=[],
        )
        if kosovar and observed:
            census_name = next(n for n in xk.settlement_names(p) if m["settlements"].get(n) is not None)
            if review := xk.population_review(m["id"], census_name):
                city["populationReview"] = review
                if review["kind"] == "aligned":
                    city["populationSourceUrl"] = review["householdsUrl"]
        if role := seat_geography.get(str(p.get("osmNode"))):
            if (role["name"], role["municipalityId"]) != (city["name"], m["id"]):
                raise ValueError(f"Administrative-seat evidence disagrees with {city['name']}")
            city["seatGeography"] = {k: v for k, v in role.items() if k not in ("name", "municipalityId")}
        if census_alias:
            city.update(populationCensusName=census_alias["name"], populationMatchUrl=census_alias["source"])
        historical = historical_populations.get(str(p.get("osmNode"))) if kosovar else None
        if historical:
            assert historical["municipality"] == m["id"] and historical["year"] < city["censusYear"]
            city["historicalPopulation"] = {k: historical[k] for k in ("year", "residents", "source", "url")}
        if not kosovar and (history := settlement_history.for_place(albanian_history, city["id"], m["id"])):
            city["populationHistory"] = history
        if primary and kosovar:
            city["municipalLabour"] = m["labour"]
        if primary:
            city["municipalAgriculture"] = m["agriculture"]
            if kosovar:
                city["municipalWage"] = paid["declared"][m["id"]] | dict(
                    currency="EUR", year=2025, source="atk_declared_wage", url=pay.ATK,
                )
            else:
                wage = paid["municipal"][m["id"]]
                city["municipalWage"] = wage | dict(
                    currency="ALL", year=2024, source="instat_municipal_wage", url=pay.REGIONAL + f"#page={wage['page']}",
                )
            if m["id"] in paid["rent"]:
                city["referenceRent"] = paid["rent"][m["id"]] | dict(
                    year=2025, source="eurostat_reference_rent", url=pay.RENT + "#page=6",
                )
        note = missing_population_notes.get(str(p.get("osmNode"))) if kosovar and not observed else None
        if note:
            city["missingPopulationNote"] = note
        places.append(city)
    places.sort(
        key=lambda c: (
            not c["capital"],
            not c["isQarkSeat"],
            not c["isMunicipalSeat"],
            -(c["population"] or 0),
            -(c["municipal_population"] or 0),
            c["placeType"] == "village",
            c["name"],
        )
    )
    for i, c in enumerate(places):
        c["displayRank"] = i + 1
    primary_places = [p for p in places if p["isMunicipalSeat"]]
    for p in primary_places:
        nearby_size = sorted(
            (other for other in primary_places if other != p and other["country"] == p["country"]),
            key=lambda other: abs(math.log(other["municipal_population"] / p["municipal_population"])),
        )
        p["peers"] = [other["id"] for other in nearby_size[:5]]
    districts = dict(
        version=1,
        vintage="INSTAT Census 2023 · Albania business register 2024 · ASK Census 2024",
        year=None,
        sources=["instat_enterprises", "instat_education", "ask_education"],
        rule={
            "text": "A municipal specialisation is shown when the local share divided by the national share is at least 1.25. The two comparisons use their own denominators: active enterprises excluding farmers, or residents aged 15+. A plaque is schematic and represents the whole municipality."
        },
        catalog=[
            dict(
                id="industrial_zone",
                name="Goods-producing enterprises",
                color="#aa7142",
                icon="i-manufacturing",
                short="Goods producers",
            ),
            dict(
                id="campus",
                name="Tertiary attainment",
                color="#648dc1",
                icon="y-science",
                short="Tertiary education",
            ),
        ],
        cities={
            p["id"]: {
                "districts": [dict(id=s["district"], lq=s["ratio"]) for s in p["specializations"]],
                "badge": dict(
                    label=p["specializations"][0]["label"],
                    district=p["specializations"][0]["district"],
                    text=p["specializations"][0]["description"],
                )
                if p["specializations"]
                else None,
            }
            for p in primary_places
        },
    )
    save(OUT / "districts.json", districts)
    for code in ("AL", "XK"):
        rankings(
            [c for c in places if c["country"] == code],
            ["population", "gdp", "gdp_per_capita", "growth"] + list(metrics()),
        )
    states = []

    def summary(pop, region, all_places):
        y = metrics(
            region["gdp"],
            region["cereals"],
            region["production"],
            sum(m["science"] for m in all_places),
            culture if len(all_places) == 61 else None,
        )
        housing = {
            k: sum(r["housing"][k] for r in all_places)
            for k in ("dwellings", "occupied_dwellings", "unoccupied_dwellings")
        }
        return economic_record(pop, y) | dict(gdp_per_capita=region["gdp_per_capita"], housing=housing)

    def country_meta(code, rows):
        ks = code == "XK"
        return dict(
            country=code,
            countryName="Kosovo" if ks else "Albania",
            censusYear=2024 if ks else 2023,
            populationSource="ask_census" if ks else "instat_census",
            ageSource="ask_census" if ks else "instat_census",
            housingSource="ask_housing" if ks else "instat_housing",
            educationSource="ask_education" if ks else "instat_education",
            age={k: sum(age_counts(m)[k] for m in rows) for k in ("child", "midlife", "elder")},
            estimated=any(m["estimated"] for m in rows),
            populationNote=xk.NORTH_NOTE if any(m["estimated"] for m in rows) else None,
            gdpUnit="EUR" if ks else "ALL",
        )

    def kosovo_summary(rows, countrywide=False):
        y = metrics(
            gdp=xk_nation["gdp"] if countrywide else None,
            food=xk_nation["cereals"] if countrywide else None,
            prod=xk_nation["production"] if countrywide else None,
            science=sum(m["science"] for m in rows),
            culture=xk_nation["culture"] if countrywide else None,
        )
        return economic_record(sum(m["population"] for m in rows), y) | dict(
            gdp_per_capita=None, housing={k: sum(m["housing"][k] for m in rows) for k in rows[0]["housing"]}
        )

    for state in w["states"]:
        ms = [m for m in muni.values() if m["countyId"] == state["fips"]]
        arr = [i for m in ms for i in members[m["id"]]]
        pts = [GRID.center(*GRID.col_row(i)) for i in arr]
        center = tuple(sum(p[d] for p in pts) / len(pts) for d in (0, 1))
        label = min(pts, key=lambda p: math.dist(p, center))
        s = (
            kosovo_summary(ms)
            if state["country"] == "XK"
            else summary(sum(m["population"] for m in ms), rgn[key(state["name"])], ms)
        )
        s.update(country_meta(state["country"], ms))
        s.update(
            state,
            label=dict(x=round(label[0]), y=round(label[1]), size=48, angle=0),
            land={
                k: round(sum(a[i] for i in arr) / (100 * len(arr)), 4)
                for k, a in w["pct"].items()
                if k != "pasture"
            },
            energy=None,
        )
        if state["country"] == "AL":
            s["employmentBySector"] = employment[state["name"]]
            wage = paid["qarks"][key(state["name"])]
            s["gross_wage"] = wage["value"]
            s["wageSourceUrl"] = pay.REGIONAL + f"#page={wage['page']}"
        states.append(s)
    for code in ("AL", "XK"):
        rankings(
            [s for s in states if s["country"] == code],
            list(metrics()) + ["population", "gdp", "gdp_per_capita"],
        )
    national = summary(sum(m["population"] for m in al), rgn["albania"], al) | country_meta("AL", al)
    national_xk = kosovo_summary(xk_rows, countrywide=True) | country_meta("XK", xk_rows)
    national["employmentBySector"] = employment["Total"]
    national_xk["enterprisesBySection"] = regional_employment.read()["enterprises"]["counts"]
    national_xk["labour"] = xk_nation["labour"]
    national_xk["agriculture"] = xk_nation["agriculture"]
    national["incomeAndPay"] = [
        dict(label="Mean gross monthly wage", value=paid["national"]["AL"]["wage"], currency="ALL",
             period="National · 2024", source="instat_municipal_wage", url=pay.REGIONAL + "#page=49"),
        dict(label="Mean monthly equivalised disposable income", value=paid["national"]["AL"]["income"], currency="ALL",
             period="National · income year 2024, SILC 2025", source="instat_disposable_income", url=pay.SILC),
    ]
    national_xk["incomeAndPay"] = [
        dict(label="Mean gross monthly wage", value=paid["national"]["XK"]["wage"], currency="EUR",
             period="National · 2025", source="ask_national_wage", url=pay.ASK),
        dict(label="Median annual equivalised disposable income", value=paid["national"]["XK"]["income"], currency="EUR",
             period="National · 2018 survey observation", source="eurostat_xk_income", url=pay.INCOME_XK_QUERY),
    ]
    save(OUT / "cities.json", places)
    save(OUT / "states.json", states)
    save(
        OUT / "nation.json",
        dict(
            vintage="INSTAT Census 2023",
            year=2023,
            gdp_vintage="INSTAT Regional accounts 2024 · ALL",
            nation=national,
            countries={"AL": national, "XK": national_xk},
            countryYields={"AL": descriptors(), "XK": xk.descriptors(descriptors())},
            yields=descriptors(),
            industries={},
            gdp_industries={},
        ),
    )
    cit = dict(
        version=1,
        vintage="INSTAT Census 2023",
        year=2023,
        sources=["instat_census", "instat_education", "ask_census", "ask_education"],
        figures=dict(age=10, education=10),
        rows=dict(
            age="Municipal residents by age",
            education="Municipal residents aged 15+ by educational attainment",
        ),
        groups={
            r: [dict(key=k, label=v) for k, v in g]
            for r, g in {
                "age": [("child", "0–14"), ("midlife", "15–64"), ("elder", "65+")],
                "education": [
                    ("less_than_hs", "Lower secondary or below, or never attended"),
                    ("high_school", "Upper secondary / post-secondary non-tertiary"),
                    ("some_college", "Short-cycle tertiary"),
                    ("bachelors", "Bachelor’s"),
                    ("graduate", "Master’s or doctorate"),
                ],
            }.items()
        },
        rule=dict(text="Ten figures per row; counts rounded by largest remainder."),
        national=people(al),
        countries={"AL": people(al), "XK": people(xk_rows)},
        cities={mid: people([m]) for mid, m in muni.items()},
    )
    xk_education = [
        dict(key=k, label=v)
        for k, v in [
            ("less_than_hs", "Lower secondary or below, or no completed level"),
            ("high_school", "Upper secondary"),
            ("some_college", "Higher school"),
            ("bachelors", "College or bachelor’s degree"),
            ("graduate", "Postgraduate or doctorate"),
            ("unknown", "Unknown attainment"),
        ]
    ]
    cit["countryGroups"] = {"AL": cit["groups"], "XK": dict(cit["groups"], education=xk_education)}
    save(OUT / "citizens.json", cit)
    from pipeline.albania.stat_layers import make_layers, make_sources

    make_layers(w, muni, places, states, members)
    make_sources(reports)
    print(
        len(places),
        "settlements,",
        sum(c["population"] is not None for c in places),
        "settlement census populations;",
        len(states),
        "regions,",
        len(muni),
        "municipalities",
    )


if __name__ == "__main__":
    compose()
