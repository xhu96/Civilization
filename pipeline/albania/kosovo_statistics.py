"""Normalize the narrow, checked-in ASK queries. The municipal age table includes northern estimates."""

import hashlib
import json
import math
import unicodedata
from pathlib import Path
from functools import cache

from . import regional_employment, settlement_checks

DATA = Path(__file__).parent / "input/kosovo-statistics"
NORTH = {"XK-12", "XK-28", "XK-29", "XK-38"}
NORTH_NOTE = "ASK includes estimates for Leposaviq, Zubin Potok, Zveçan and North Mitrovica in the national population and age series."
ENUM_NOTE = "Settlement and education figures refer to people enumerated in the regular 2024 census. They exclude ASK’s northern population estimates."
LABOUR_NOTE = "ReKos 2024 · enumerated residents aged 15–64. Northern population estimates are outside the labour tables."
SOURCE = {
    "census": (
        "Population by municipality and age, with northern estimates",
        "2024 census",
        "ReKos2024 population and age. The national sum includes ASK estimates in four northern municipalities.",
        ["Residents", "Age", "Density"],
    ),
    "education": (
        "Educational attainment by municipality",
        "2024 census",
        "Residents aged 15+ enumerated in the regular census by highest completed level. Tertiary counts include higher school, college or bachelor’s degree, postgraduate degree and doctorate. Shares use the education table’s enumerated 15+ denominator, including unknown attainment.",
        ["Science", "City View citizens", "Education lens"],
    ),
    "housing": (
        "Ordinary dwellings by occupancy status",
        "2024 census",
        "Each municipality reports ordinary dwellings used by one or more resident people, used by residents outside census coverage, in occasional or secondary use, and unoccupied. The occupied share uses the first group divided by all four groups. Results cover dwellings recorded in the regular census.",
        ["Housing", "Municipal dossiers"],
    ),
    "labour_activity": (
        "Labour force participation by municipality",
        "2024 census",
        LABOUR_NOTE + " Table lc02 counts working-age residents in and outside the labour force.",
        ["City View workforce", "Economy Advisor", "Explorer"],
    ),
    "labour_status": (
        "Employment and unemployment by municipality",
        "2024 census",
        LABOUR_NOTE + " Table lc03 counts employed and unemployed residents. The unemployment rate divides unemployed residents by the labour force. Employment and participation rates also use the working-age denominator from lc02.",
        ["City View workforce", "Economy Advisor", "Explorer", "Labour lenses"],
    ),
    "labour_industries": (
        "Employed residents by economic activity and municipality",
        "2024 census",
        LABOUR_NOTE + " Table lc13 counts employed residents by NACE Rev. 2 economic section, including unknown activity. These are counts of people by residence.",
        ["City View workforce"],
    ),
    "gdp": (
        "Gross domestic product at current prices",
        "2024",
        "Annual national accounts, GDP by production approach in thousands of euro. The atlas converts the 2024 national total to euro. The historical series for ASK statistical regions is in the Economy Advisor.",
        ["Gold"],
    ),
    "cereals": (
        "National cereal harvest",
        "2025",
        "Tonnes of wheat, maize, barley, rye, oats and other grain cereals. The published production column has six crop-specific quantities and no value for the combined cereal line. The atlas sums the six published components.",
        ["Food"],
    ),
    "agricultural_land": (
        "Agricultural land available to households",
        "2024 census · table agri02",
        "Hectares of agricultural land available to households through ownership or lease, grouped by municipality. "
        "Includes only households in the regular census. Estimates for the four northern municipalities are excluded. "
        "The share of households with land uses all counted households as its denominator.",
        ["Land Advisor", "Agricultural land lens", "Explorer", "Municipal City View"],
    ),
    "production": (
        "Active enterprises by economic section",
        "2024",
        regional_employment.B_F_NOTE,
        ["Production"],
    ),
    "culture": (
        "Gallery visits · ASK 2024 table",
        "2024",
        "The yield uses the national total in the original 2024 gallery table.",
        ["Culture"],
    ),
    "settlements": (
        "Census residents by named settlement",
        "2024 census",
        "Settlement counts refer to people enumerated in 2024. Northern estimates are excluded. Five Graçanicë counts use the household table, age groups and report matched by name. In the north, a zero in both the sex and household tables does not establish that a settlement was empty when the report marks data unavailable.",
        ["Settlement populations"],
    ),
}


def read(file):
    return json.loads((DATA / file).read_text())


def normalize(s):
    return "".join(ch for ch in unicodedata.normalize("NFKD", s.casefold()) if ch.isalnum())


def settlement_names(p):
    candidates = [p["name"], *p.get("aliases", [])]
    if p.get("id") == "XK-03":
        candidates.append("Gllogoc")  # Census spelling of Drenas / Glogovac.
    return tuple(dict.fromkeys(map(normalize, candidates)))


def locate(p, m):
    for name in settlement_names(p):
        observation = m["settlements"].get(name)
        if observation is not None:
            return observation
    return None


@cache
def comparisons():
    return settlement_checks.reconcile(read("sources.json"), normalize)


def population_review(mid, name):
    entry = comparisons().get((mid, normalize(name)))
    return entry[1] if entry else None


def settlement_table(source):
    table = read(source["file"])
    sizes = dict(zip(table["id"], table["size"], strict=True))
    measure = "Gjinia" if "Gjinia" in sizes else "Variabla"
    assert set(sizes) == {"Vendbanimi", "Viti", measure}
    assert sizes["Viti"] == sizes[measure] == 1
    dims = table["dimension"]
    assert set(dims["Viti"]["category"]["label"].values()) == {"2024"}
    assert set(dims[measure]["category"]["label"].values()) in ({"Total"}, {"Ukupno"}, {"Population"})
    categories = dims["Vendbanimi"]["category"]
    assert len(table["value"]) == len(categories["index"]) == sizes["Vendbanimi"]
    rows = {}
    total = None
    for code, index in categories["index"].items():
        name = categories["label"][code].strip()
        value = table["value"][index]
        assert value is None or type(value) is int and value >= 0
        if name.isupper():
            assert total is None and value is not None
            total = value
        else:
            key = normalize(name)
            assert key and key not in rows
            rows[key] = (name, value)
    if source["file"] == "settlements-34.json":
        for key, (name, count) in rows.items():
            decision = comparisons().get(("XK-34", key))
            if decision:
                value, review = decision
                assert review["sexTotal"] == count and review["kind"] == "aligned"
                rows[key] = (name, value)
    assert total == sum(value for _, value in rows.values() if value is not None)
    return rows, total


def gallery_visits():
    """Read each published row and preserve the ASK status of non-numeric cells."""
    table = read("culture.json")
    institutions, year, measure = (table["dimension"][key] for key in table["id"])
    categories = institutions["category"]
    assert institutions["label"] == "Visual Arts Institutions"
    assert list(year["category"]["label"].values()) == ["2024"]
    assert list(measure["category"]["label"].values()) == ["Visitors"]
    assert table["size"] == [len(categories["index"]), 1, 1]
    numeric = {}
    no_events = []
    for code, index in categories["index"].items():
        name = categories["label"][code]
        value = table["value"][index]
        if value is None:
            assert table["status"][str(index)] == "-", f"Check ASK's gallery status for {name}"
            no_events.append(name)
        else:
            numeric[name] = value

    total = numeric.pop("Total")
    assert numeric and total == sum(numeric.values())
    coverage = f"{len(numeric)} of {len(numeric) + len(no_events)} galleries with counts"
    known = " and ".join(f"{name} ({count:,})" for name, count in numeric.items())
    details = f"ASK publishes {total:,} visits from {known}."
    if no_events:
        names = " and ".join(no_events)
        details += f" ASK marks {names} with a dash (no event) and publishes no numeric count for those rows."

    revision = read("culture-publications.json")["revised2024"]
    additions = {name: count for name, count in revision.items() if name != "total"}
    assert total + sum(additions.values()) == revision["total"]
    expanded = " and ".join(f"{name} ({count:,})" for name, count in additions.items())
    details += (
        f" Culture Statistics 2025, table 2, includes {expanded} in its wider 2024 coverage"
        f" and gives {revision['total']:,} for that year."
    )
    return total, coverage, details


def sources():
    manifest = read("sources.json")
    records = []
    for id, (title, vintage, description, uses) in SOURCE.items():
        files = [v for k, v in manifest.items() if k == id or k.startswith(id + "-")]
        notices = ", ".join(sorted({f["copyright"] for f in files}))
        terms = f"Kosovo Agency of Statistics (ASK). The published PxWeb copyright field is “{notices}”. See the linked original table for attribution and metadata."
        if id == "settlements":
            checks = read("settlement-checks/comparison.json")
            files.extend([*checks["extracts"].values(), checks["report"]])
        if id == "production":
            series = regional_employment.read()["enterprises"]
            files = [dict(file="Structural Business Survey 2024 · table 1", url=series["url"],
                          sha256=series["sha256"], bytes=series["bytes"], retrieved="2026-12-01")]
            terms = "© Kosovo Agency of Statistics. The report authorises reproduction with source attribution. AlvaCiv sums five published observations."
        if id == "culture":
            _, _, coverage_note = gallery_visits()
            description += " " + coverage_note
            files += read("culture-publications.json")["reports"]
        records.append(
            dict(
                id="ask_" + id,
                title=title,
                vintage=vintage,
                publisher="Kosovo Agency of Statistics (ASK)",
                homepage=files[0]["url"]
                if id != "settlements"
                else "https://ask.rks-gov.net/Releases/Details/8471",
                description=description,
                used_for=uses,
                files=files,
                license=terms,
            )
        )
    regional = read("regional-gdp.json")
    records.append(dict(
        id="ask_regional_gdp",
        title="Gross Domestic Product by Statistical Regions",
        vintage="2018–2021 · experimental estimates, published 2023",
        publisher="Kosovo Agency of Statistics (ASK)",
        homepage=regional["source"] + "#page=13",
        description="GDP at current prices in thousands of euro, table 5. Statistical-region membership follows tables 1–2. The atlas groups its mapped municipal boundaries by that membership.",
        used_for=["Economy Advisor", "Kosovo regional GDP lens"],
        files=[dict(url=regional["source"], sha256=regional["sha256"])],
        license="© Kosovo Agency of Statistics. Published numerical observations and attribution.",
    ))
    report = read("labour_report.json")
    records.append(dict(
        id="ask_labour_report",
        title="ReKos 2024 · Municipal labour market report",
        vintage="2024 census · published 2026",
        publisher="Kosovo Agency of Statistics (ASK)",
        homepage=report["url"] + "#page=183",
        description=LABOUR_NOTE + " Table 13 supplies aggregate counts by ISCO-08 occupation. Deçan managers come from table 12. Table 14 records types of workplace.",
        used_for=["City View occupations and workplaces"],
        files=[dict(url=report["url"], sha256=report["sha256"], file="Municipal labour market report.pdf")],
        license="© Kosovo Agency of Statistics. Published numerical observations and attribution.",
    ))
    records.append(dict(
        id="yug_census_1981",
        title="1981 Census · Population by settlement",
        vintage="1981 census",
        publisher="Yugoslav Federal Statistical Office",
        homepage="https://publikacije.stat.gov.rs/G1981/Pdf/G19814001.pdf#page=406",
        description="The settlement table lists 53 people in Vukosavljeviće. The Serbian Statistical Office hosts the original publication. This historical count does not supply a 2024 observation.",
        used_for=["City View"],
        files=[dict(url="https://publikacije.stat.gov.rs/G1981/Pdf/G19814001.pdf", file="G19814001.pdf",
                    sha256="aab8bb9c2d2514d3f532efddb87c5be14989043b9e8d5477bc0066488d11de23")],
        license="Yugoslav Federal Statistical Office · cited numerical observation",
    ))
    return records


def labour_tables():
    """Reconcile all 38 municipalities against the national rows and the sector totals."""
    tables = [read(f"labour_{name}.json") for name in ("activity", "status", "industries")]
    assert [t["size"] for t in tables] == [[39, 1, 3, 1], [39, 1, 3, 1], [39, 22, 1, 1]]
    for t, width in zip(tables, (3, 3, 22)):
        assert t["dimension"]["Komuna"]["category"]["index"] == {str(i): i for i in range(39)}
        assert len(t["value"]) == 39 * width
        assert all(type(v) is int and v >= 0 for v in t["value"])
        assert t["value"][:width] == [sum(t["value"][width+i::width]) for i in range(width)]
    activity, status, industries = tables
    assert list(activity["dimension"]["Kategoria"]["category"]["label"].values()) == [
        "Total", "Economically active", "(Labor Force)Inactive",
    ]
    assert list(status["dimension"]["Kategoria"]["category"]["label"].values()) == [
        "Economically active (Labor Force)", "Employed", "Unemployed",
    ]
    sectors = industries["dimension"][industries["id"][1]]["category"]["label"]
    labels = [" ".join(sectors[str(i)].replace("\u200b", "").split()) for i in range(22)]
    report = read("labour_report.json")
    report_rows = report["rows"]
    assert set(report_rows) == {str(i) for i in range(39)}
    for key in ("occupations", "workplaces"):
        national = report_rows["0"][key]
        assert len(report[key]) == len(national)
        assert national == [sum(report_rows[str(i)][key][k] for i in range(1, 39)) for k in range(len(national))]
    rows = {}
    for i in range(39):
        working_age, active, inactive = activity["value"][3*i:3*i+3]
        labour_force, employed, unemployed = status["value"][3*i:3*i+3]
        by_industry = industries["value"][22*i:22*i+22]
        detailed = report_rows[str(i)]
        assert working_age == active + inactive and active == labour_force == employed + unemployed
        assert sum(by_industry) == sum(detailed["occupations"]) == sum(detailed["workplaces"]) == employed
        rows[i] = dict(
            working_age=working_age,
            labour_force=labour_force,
            employed=employed,
            unemployed=unemployed,
            inactive=inactive,
            employment_rate=employed / working_age if working_age else None,
            unemployment=unemployed / labour_force if labour_force else None,
            participation=labour_force / working_age if working_age else None,
            by_industry=dict(zip(labels, by_industry)),
            by_occupation=dict(zip(report["occupations"], detailed["occupations"])),
            by_workplace=dict(zip(report["workplaces"], detailed["workplaces"])),
            occupationPage=detailed["occupationPage"],
        )
    return rows


def agricultural_land():
    t = read("agricultural_land.json")
    assert t["id"] == ["Viti", "Komuna", "Kategoria"] and t["size"] == [1, 39, 6]
    assert t["dimension"]["Viti"]["category"]["index"] == {"2024": 0}
    assert t["dimension"]["Komuna"]["category"]["index"] == {str(i): i for i in range(39)}
    assert t["dimension"]["Kategoria"]["category"]["label"]["3"] == "Agricultural land area"
    values = t["value"]
    assert len(values) == 39 * 6 and not t.get("status")
    assert all(type(v) in (int, float) and v >= 0 and math.isfinite(v) for v in values)
    assert all(math.isclose(values[k], math.fsum(values[6+k::6]), abs_tol=0.01) for k in range(6))
    observations = {}
    for i in range(39):
        households, with_land, total, agricultural, forest, other = values[6*i:6*i+6]
        assert type(households) is type(with_land) is int and 0 <= with_land <= households
        assert math.isclose(total, agricultural + forest + other, abs_tol=0.011)
        observations[i] = dict(
            agricultural_land=agricultural, households=households, households_with_land=with_land,
            households_with_land_share=with_land / households if households else None,
        )
    return observations


def load():
    manifest = read("sources.json")
    for item in manifest.values():
        assert hashlib.sha256((DATA / item["file"]).read_bytes()).hexdigest() == item["sha256"]

    def raw(name):
        return read(manifest[name]["file"])["value"]

    age, education, housing = map(raw, ("census", "education", "housing"))
    labour = labour_tables()
    agriculture = agricultural_land()
    features = json.loads((DATA.parent / "kosovo-municipalities.geojson").read_text())["features"]
    muni = {}
    for feature in features:
        m = dict(feature["properties"])
        mid, n = m["id"], int(m["askCode"])
        ages = age[n * 19 : n * 19 + 19]
        e = education[n * 10 : n * 10 + 10]
        h = housing[n * 5 : n * 5 + 5]
        assert ages[0] == sum(ages[1:]) and e[0] == sum(e[1:]) and h[0] == sum(h[1:])
        series = f"settlements-{n:02}"
        settlement_rows, total = settlement_table(manifest[series])
        all_places = {key: value for key, (_, value) in settlement_rows.items()}
        if mid not in NORTH:
            assert ages[0] == total, (mid, ages[0], total)
            assert sum(ages[4:14]) == labour[n]["working_age"], mid
        m.update(
            population=ages[0],
            age0to14=sum(ages[1:4]),
            age15to64=sum(ages[4:14]),
            age65plus=sum(ages[14:]),
            density=ages[0] / m["areaKm2"],
            edu_counts=dict(
                less_than_hs=sum(e[1:4]),
                high_school=e[4],
                some_college=e[5],
                bachelors=e[6],
                graduate=e[7] + e[8],
                unknown=e[9],
            ),
            science=sum(e[5:9]),
            educationDenominator=e[0],
            enterprises=None,
            production=None,
            housing=dict(
                dwellings=h[0],
                occupied_dwellings=h[1],
                other_resident_dwellings=h[2],
                secondary_dwellings=h[3],
                unoccupied_dwellings=h[4],
            ),
            education_url=manifest["education"]["url"],
            housing_url=manifest["housing"]["url"],
            census_url=manifest["census"]["url"],
            settlement_url=manifest[series]["url"],
            settlements=all_places,
            estimated=mid in NORTH,
            labour=labour[n],
            agriculture=agriculture[n],
        )
        muni[mid] = m
    for prop, expected in [
        ("population", age[0]),
        ("science", sum(education[5:9])),
        ("educationDenominator", education[0]),
    ]:
        assert sum(m[prop] for m in muni.values()) == expected
    assert sum(m["housing"]["dwellings"] for m in muni.values()) == housing[0]
    national = dict(
        gdp=raw("gdp")[0] * 1000,
        cereals=round(sum(raw("cereals")), 2),
        production=sum(regional_employment.read()["enterprises"]["counts"].values()),
        culture=gallery_visits()[0],
        labour=labour[0],
        agriculture=agriculture[0],
    )
    return muni, national


def descriptors(base):
    groups = {
        "food": ("cereals", "t"),
        "production": ("production", "enterprises"),
        "gold": ("gdp", "EUR"),
        "science": ("education", "residents"),
        "culture": ("culture", "visits"),
    }
    rows = [
        dict(
            d,
            unit=groups[d["key"]][1],
            source="ask_" + groups[d["key"]][0],
            year=int(SOURCE[groups[d["key"]][0]][1][:4]),
            description=SOURCE[groups[d["key"]][0]][1] + " · " + SOURCE[groups[d["key"]][0]][2],
        )
        for d in base
    ]
    for row in rows:
        if row["key"] == "culture":
            _, coverage, details = gallery_visits()
            row["coverageLabel"] = coverage
            row["description"] += " " + details
            row["revisionUrl"] = read("culture-publications.json")["reports"][1]["url"]
    return rows
