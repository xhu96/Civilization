"""Municipal Explorer columns, statistical lenses and provenance for the Albanian atlas."""

from hashlib import sha256
from pipeline.albania import crop_yearbook, household_economy as pay, kosovo_statistics as xk, regional_employment
from pipeline.albania.statistics import (
    BASE_URL,
    CENSUS,
    CENSUS_PAGE,
    CEREALS,
    CULTURE,
    DATA,
    ENTERPRISES,
    GDP,
    INPUT,
    LAW,
    OUT,
    POLICY,
    read,
    save,
)

# Lens IDs are stable share-link keys. Descriptions also serve as table field definitions.
DEFS = [
    (
        "density",
        "people",
        "Population density",
        "l-people",
        "👥",
        "residents / km²",
        "float",
        "log",
        "instat_census",
        "Municipal residents (18 September 2023) divided by the area of the full OSM municipal boundary in km² (1 January 2026), including inland water.",
        "Municipal average · 2023 census",
    ),
    (
        "children",
        "people",
        "Children aged 0–14",
        "l-people",
        "👥",
        "%",
        "pct",
        "linear",
        "instat_census",
        "Share of municipal residents aged 0–14 on 18 September 2023, INSTAT table 7.",
        "Municipal share · 2023 census",
    ),
    (
        "seniors",
        "people",
        "Residents aged 65+",
        "l-age",
        "⌛",
        "%",
        "pct",
        "linear",
        "instat_census",
        "Share of municipal residents aged 65 or older on 18 September 2023, INSTAT table 7.",
        "Municipal share · 2023 census",
    ),
    (
        "household_internet", "life", "Households with internet", "l-developed", "⌂", "%", "pct", "linear",
        "instat_household_internet",
        "Private households with a physical internet line (INSTAT 2023 census table 2.18), divided by all private households in the municipality (table 3.7).",
        "Albania 2023 · physical line. Kosovo 2024 · connection, technology unspecified.",
    ),
    (
        "education",
        "knowledge",
        "Tertiary education",
        "l-degree",
        "🎓",
        "%",
        "pct",
        "linear",
        "instat_education",
        "Residents aged 15+ with completed short-cycle tertiary, bachelor’s, master’s or doctoral education, divided by all municipal residents aged 15+. INSTAT table 2.10, 2023.",
        "Municipal share of residents aged 15+",
    ),
    (
        "production",
        "prosperity",
        "Goods-producing enterprises",
        "y-production",
        "⚙️",
        "enterprises",
        "int",
        "log",
        "instat_enterprises",
        "Active goods-producing enterprises, end-2024. INSTAT register excludes farmers. Blank where INSTAT marks a value confidential.",
        "Municipal totals · firms, 2024",
    ),
    (
        "goods_share",
        "prosperity",
        "Goods share of businesses",
        "y-production",
        "⚙️",
        "%",
        "pct",
        "linear",
        "instat_enterprises",
        "End-2024 share of active enterprises producing goods. INSTAT excludes farmers. Municipalities marked confidential retain missing values.",
        "Municipal share · end-2024",
    ),
    (
        "employment_rate", "prosperity", "Employment rate", "y-production", "⚙️", "%", "pct", "linear",
        "ask_labour_status",
        "Employed residents divided by all enumerated residents aged 15–64. " + xk.LABOUR_NOTE,
        "Municipality · Kosovo, 2024 census",
    ),
    (
        "gross_wage", "prosperity", "Mean gross wage", "y-gold", "💰", "ALL/month", "int", "linear",
        "instat_municipal_wage", pay.WAGE_NOTE, "Municipality · Albania, 2024",
    ),
    (
        "declared_wage", "prosperity", "Mean declared pay", "y-gold", "💰", "EUR/month", "float", "linear",
        "atk_declared_wage", pay.ATK_NOTE, "Employer registration municipality · Kosovo, 2025",
    ),
    (
        "unemployment", "prosperity", "Unemployment rate", "unemployment", "👥", "%", "pct", "linear",
        "ask_labour_status",
        "Unemployed residents divided by the labour force aged 15–64. " + xk.LABOUR_NOTE,
        "Municipality · Kosovo, 2024 census",
    ),
    (
        "gdp",
        "prosperity",
        "GDP by qark",
        "y-gold",
        "🪙",
        "million ALL",
        "int",
        "log",
        "instat_gdp",
        "Qark GDP at current prices in millions of Albanian lek, 2024. Every hex of the same qark repeats one regional total.",
        "Qark total · million lek, 2024",
    ),
    (
        "gdp_pc",
        "prosperity",
        "GDP per capita",
        "y-gold",
        "🪙",
        "ALL / resident",
        "int",
        "linear",
        "instat_gdp",
        "Published GDP per head at current prices, converted from thousands of lek in table B.8, 2024. Uses INSTAT’s population denominator for that year.",
        "Qark · lek per resident, 2024",
    ),
    (
        "cereals",
        "land",
        "Cereal harvest",
        "y-food",
        "🌾",
        "tonnes",
        "int",
        "log",
        crop_yearbook.SOURCE,
        "Tonnes of cereals harvested by municipality in 2025. The INSTAT Agriculture Statistical Yearbook reports a total for each municipality.",
        "Municipal harvest · Albania, 2025",
    ),
    (
        "agricultural_land", "land", "Agricultural land held by households", "y-food", "🌾",
        "ha", "float", "log", "ask_agricultural_land", xk.SOURCE["agricultural_land"][2],
        "Municipality · Kosovo, 2024 census",
    ),
    (
        "housing_occupancy",
        "life",
        "Dwelling occupancy",
        "l-home",
        "🏠",
        "%",
        "pct",
        "linear",
        "instat_housing",
        "Occupied conventional dwellings divided by all conventional dwellings in the municipality on census day, 18 September 2023. INSTAT prefecture report, table 2.20.",
        "Municipal share · conventional dwellings, 2023",
    ),
    (
        "unoccupied_dwellings",
        "life",
        "Unoccupied dwellings",
        "l-home",
        "🏠",
        "dwellings",
        "int",
        "log",
        "instat_housing",
        "Number of conventional dwellings recorded as unoccupied on census day, 18 September 2023. The municipal total repeats across its land cells. The census table does not distinguish dwellings offered for rent.",
        "Municipal total · census day, 2023",
    ),
    (
        "forest",
        "land",
        "Tree cover",
        "l-forest",
        "🌲",
        "%",
        "pct",
        "linear",
        "esa_worldcover",
        "Share of observed land samples classified as tree cover in this hex, ESA WorldCover 2021 v200.",
        "Hex share · 2021",
    ),
    (
        "farmland",
        "land",
        "Cropland",
        "y-food",
        "🌾",
        "%",
        "pct",
        "linear",
        "esa_worldcover",
        "Share of observed land samples classified as cropland in this hex, ESA WorldCover 2021 v200.",
        "Hex share · 2021",
    ),
    (
        "developed",
        "land",
        "Built-up land",
        "l-developed",
        "🏙",
        "%",
        "pct",
        "linear",
        "esa_worldcover",
        "Share of observed land samples classified as built-up in this hex, ESA WorldCover 2021 v200.",
        "Hex share · 2021",
    ),
    (
        "elevation",
        "land",
        "Median elevation",
        "terrain",
        "⛰",
        "m",
        "int",
        "linear",
        "cop_dem",
        "Median surface elevation of sampled land in this hex, in metres above sea level. Copernicus DEM GLO-90, sampled at 150 m intervals.",
        "Hex median · metres above sea level",
    ),
]

RAMPS = {
    "people": ["#20112f", "#522961", "#a34c7f", "#e57665", "#f6bf74", "#ffefb1"],
    "prosperity": ["#202b47", "#284669", "#30716e", "#6b9d68", "#b4c764", "#f9df7e"],
    "knowledge": ["#211f3d", "#39396b", "#5f5fa1", "#8e7fbe", "#c6b9dd", "#f6e9ed"],
    "land": ["#3a3025", "#5c5330", "#7d8841", "#8fb85c", "#b9dd79", "#eef4ba"],
    "life": ["#342633", "#5c3f50", "#8b6060", "#b88972", "#dab494", "#f8e3bc"],
    "developed": ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
    "elevation": ["#466e44", "#89a561", "#baa05f", "#ab814b", "#948476", "#f1ecde"],
}


# Country-specific definitions also reach the Explorer, where proxy coverage differs.
XK_FIELDS = {
    "household_internet": ("ask_household_internet", "Enumerated households with an internet connection divided by all enumerated households in the municipality. ASK ReKos 2024, tables tik02census and agri02. Connection technology is unspecified. The four northern estimates are excluded."),
    "connected_households": ("ask_household_internet", "Households reporting an internet connection to ASK in the regular 2024 census. The connection technology is unspecified."),
    "internet_households": ("ask_household_internet", "All enumerated households in the 2024 census municipality, from ASK table agri02. This is the denominator of the household internet share."),
    "country": ("ask_census", "Atlas country code, XK for Kosovo."),
    "geoid": ("ask_census", "ASK 2024 municipal code, prefixed XK- in the atlas."),
    "name": ("ask_census", "Municipality in the 2024 Kosovo census."),
    "state": ("osm_kosovo_admin", "District code in the atlas."),
    "censusYear": ("ask_census", "Year of the municipal population census."),
    "estimated": ("ask_census", xk.NORTH_NOTE),
    "populationNote": ("ask_census", xk.NORTH_NOTE),
    "population": (
        "ask_census",
        "Municipal population, ASK 2024. Four northern municipality totals include estimates.",
    ),
    "density": (
        "ask_census",
        "2024 municipal residents per km² of the full mapped OSM municipal boundary including inland water. Northern totals include ASK estimates.",
    ),
    "children": (
        "ask_census",
        "Share of municipal residents aged 0–14. ASK 2024, with estimates in the north.",
    ),
    "seniors": (
        "ask_census",
        "Share of municipal residents aged 65+. ASK 2024, with estimates in the north.",
    ),
    "education": ("ask_education", xk.SOURCE["education"][2]),
    "housing_occupancy": ("ask_housing", xk.SOURCE["housing"][2]),
    "occupied_dwellings": ("ask_housing", "Ordinary dwellings used by one or more residents, ASK 2024."),
    "unoccupied_dwellings": (
        "ask_housing",
        "Ordinary dwellings classified as unoccupied by ASK, 2024. Occasional or secondary dwellings are counted separately.",
    ),
    "dwellings": ("ask_housing", "All ordinary dwellings in the 2024 census dwelling table."),
    "gdp": ("ask_regional_gdp", "The ASK statistical regions use their own boundaries. Open the Kosovo regional GDP lens for the experimental 2018–2021 series."),
    "gdp_pc": ("ask_regional_gdp", "ASK publishes historical GDP per resident for statistical regions in its experimental report, table 3."),
    "cereals": ("ask_cereals", "The 2025 Kosovo cereal harvest is available nationally."),
    "production": (
        "ask_production",
        "ASK’s active-enterprise count by economic section is national. Municipality counts are unavailable.",
    ),
    "goods_share": ("ask_production", "No comparable municipal enterprise breakdown is available."),
    "land_km2": (
        "osm_kosovo_admin",
        "Ellipsoidal area of the complete OSM municipal boundary, including inland water, in km².",
    ),
    "cbsa": ("osm_kosovo_admin", "Map link to the named municipal seat."),
    "cell": ("osm_kosovo_admin", "National land hex nearest the seat in its municipality."),
}


def country_metadata(key, source, description):
    ks, note = XK_FIELDS.get(key, (source, description))
    return dict(
        sourceByCountry={"AL": source, "XK": ks}, descriptionByCountry={"AL": description, "XK": note}
    )


def ask_regional_gdp(w):
    accounts = xk.read("regional-gdp.json")
    state_indices = {s["name"]: i for i, s in enumerate(w["states"]) if s["country"] == "XK"}
    region_by_municipality = {}
    regions = []
    for region in accounts["regions"]:
        state_index = state_indices[region["name"]]
        for code in region["municipalities"]:
            mid = f"XK-{code:02d}"
            assert mid not in region_by_municipality
            region_by_municipality[mid] = state_index
        regions.append(dict(id=region["id"], name=region["name"], stateIndex=state_index, gdp=region["gdp"]))
    assert set(region_by_municipality) == {m["geoid"] for m in w["counties"] if m["geoid"].startswith("XK-")}
    # Table 5's published rows sum to 522 thousand below the national line in 2020.
    differences = [sum(r["gdp"][i] for r in regions) - total for i, total in enumerate(accounts["national"])]
    assert differences == [0, 0, -522, -1]
    return dict(
        years=accounts["years"], national=accounts["national"], regions=regions,
        differenceThousands=differences,
        regionByCounty=[region_by_municipality.get(m["geoid"]) for m in w["counties"]],
        source="ask_regional_gdp", geographyUrl=accounts["source"] + "#page=9",
    )


def make_layers(w, muni, places, states, members):
    m_by_index = [muni[c["geoid"]] for c in w["counties"]]
    primary = {c["municipality_id"]: c for c in places if c["isMunicipalSeat"]}
    defs = {d[0]: d for d in DEFS}
    other = {
        "geoid": (
            "Municipality code",
            "text",
            "instat_census",
            "INSTAT administrative classification code used in this atlas.",
        ),
        "name": ("Municipality", "text", "instat_census", "Municipality (bashki) in INSTAT census 2023."),
        "state": ("Qark code", "text", "instat_census", "Two-digit INSTAT prefecture code."),
        "population": (
            "Municipal population",
            "int",
            "instat_census",
            "Usual residents of the whole municipality on 18 September 2023.",
        ),
        "dwellings": (
            "Conventional dwellings",
            "int",
            "instat_housing",
            "All conventional dwellings in the municipality at Census 2023, table 2.20.",
        ),
        "occupied_dwellings": (
            "Occupied conventional dwellings",
            "int",
            "instat_housing",
            "Occupied conventional dwellings in the municipality at Census 2023, table 2.20.",
        ),
        "land_km2": (
            "Municipal area",
            "km2",
            "osm_albania",
            "Ellipsoidal area of the complete mapped OSM municipal boundary, including inland water, in km².",
        ),
        "crop": (
            "Cropland",
            "pct",
            "esa_worldcover",
            "Mean cropland share over assigned municipal land hexes, WorldCover 2021.",
        ),
        "cbsa": ("Place ID", "text", "osm_albania", "Map link for the corresponding named municipal hub."),
        "cell": (
            "Map cell",
            "int",
            "osm_albania",
            "Albanian land hex nearest the mapped hub within its municipality.",
        ),
    }
    other.update(
        {
            "country": ("Country", "text", "instat_census", "Atlas country code, AL for Albania."),
            "censusYear": ("Census year", "int", "instat_census", "Year of the municipal population census."),
            "estimated": (
                "Includes population estimates",
                "text",
                "instat_census",
                "Whether the municipal census total includes northern Kosovo estimates.",
            ),
            "populationNote": (
                "Population coverage",
                "text",
                "instat_census",
                "A note on the coverage of the municipal population total.",
            ),
        }
    )
    other.update({
        "working_age": ("Working-age population", "int", "ask_labour_activity", xk.LABOUR_NOTE),
        "labour_force": ("Labour force", "int", "ask_labour_activity", "Employed and unemployed residents. " + xk.LABOUR_NOTE),
        "employed": ("Employed residents", "int", "ask_labour_status", xk.LABOUR_NOTE),
        "unemployed": ("Unemployed residents", "int", "ask_labour_status", xk.LABOUR_NOTE),
        "inactive": ("Outside the labour force", "int", "ask_labour_activity", xk.LABOUR_NOTE),
        "participation": ("Labour force participation", "pct", "ask_labour_activity",
                          "Labour force divided by all enumerated residents aged 15–64. " + xk.LABOUR_NOTE),
    })
    labour_fields = [
        "working_age", "labour_force", "employed", "unemployed", "inactive",
        "employment_rate", "unemployment", "participation",
    ]
    crop_fields = [k for k in crop_yearbook.CROPS if k != "cereals"]
    other.update({
        k: (crop_yearbook.CROPS[k], "float", crop_yearbook.SOURCE,
            f"{crop_yearbook.CROPS[k]} in metric tonnes by municipality. INSTAT Agriculture Statistical Yearbook, 2025.")
        for k in crop_fields
    })
    other["connected_households"] = (
        "Households with a connection", "int", "instat_household_internet",
        "Private households with a physical internet line in the municipality, INSTAT census table 2.18, 2023.",
    )
    other["internet_households"] = (
        "Households in internet measure", "int", "instat_household_internet",
        "All private households in the municipality, INSTAT census table 3.7, 2023. This is the denominator of the household internet share.",
    )
    other["households_with_land_share"] = (
        "Households with land", "pct", "ask_agricultural_land", xk.SOURCE["agricultural_land"][2],
    )
    other_units = {"population": "people", "land_km2": "km²", "crop": "%", "households_with_land_share": "%"}
    other_units.update(dict.fromkeys(crop_fields, "tonnes"))
    other_units.update(dict.fromkeys(("connected_households", "internet_households"), "households"))
    columns = [
        "geoid",
        "name",
        "state",
        "population",
        "land_km2",
        "density",
        "children",
        "seniors",
        "education",
        "production",
        "goods_share",
        "forest",
        "crop",
        "developed",
        "cbsa",
        "cell",
        "dwellings",
        "occupied_dwellings",
        "unoccupied_dwellings",
        "housing_occupancy",
        "household_internet",
        "connected_households",
        "internet_households",
        "country",
        "censusYear",
        "estimated",
        "populationNote",
        *labour_fields,
        *crop_yearbook.CROPS,
        "agricultural_land",
        "households_with_land_share",
        "gross_wage",
        "declared_wage",
    ]
    fields = []
    for k in columns:
        if k in defs:
            d = defs[k]
            label, fmt, src, desc = d[2], d[6], d[8], d[9]
            unit = d[5]
            if k in ("forest", "developed"):
                cover = "tree cover" if k == "forest" else "built-up land"
                desc = f"Municipal mean of hex-level {cover} percentages, with equal weight for every assigned land hex. ESA WorldCover 2021 v200."
        else:
            label, fmt, src, desc = other[k]
            unit = other_units.get(k)
        fields.append(
            dict(
                key=k,
                label=label,
                format=fmt,
                unit=unit,
                higher_is="neutral",
                source=src,
                description=desc,
                **country_metadata(k, src, desc),
            )
        )
    cache = {}
    for m in m_by_index:
        mid = m["id"]
        p = m["population"]
        cells = [i for i in members[mid] if w["cover"][i] > 0]

        def mean(k):
            return round(sum(w["pct"][k][i] for i in cells) / (100 * len(cells)), 5) if cells else None

        cache[mid] = dict(
            geoid=mid,
            country=m["country"],
            censusYear=2024 if m["country"] == "XK" else 2023,
            estimated=m["estimated"],
            populationNote="Municipal population and age include northern estimates."
            if m["estimated"]
            else None,
            name=m["name"],
            state=m["countyId"],
            population=p,
            land_km2=m["areaKm2"],
            density=m["density"],
            children=m["age0to14"] / p,
            seniors=m["age65plus"] / p,
            education=m["science"] / m["educationDenominator"],
            production=m["production"],
            goods_share=m["production"] / m["enterprises"] if m["production"] is not None else None,
            gross_wage=m.get("gross_wage"),
            declared_wage=m.get("declared_wage"),
            forest=mean("forest"),
            crop=mean("crop"),
            developed=mean("developed"),
            cbsa=mid,
            cell=primary[mid]["cell"],
            connected_households=m["householdInternet"]["connected"],
            internet_households=m["householdInternet"]["households"],
            household_internet=m["householdInternet"]["connected"] / m["householdInternet"]["households"],
            **m["housing"],
            housing_occupancy=m["housing"]["occupied_dwellings"] / m["housing"]["dwellings"],
        )
        labour = m.get("labour", {})
        cache[mid].update({k: labour.get(k) for k in labour_fields})
        for k in (*crop_yearbook.CROPS, "agricultural_land", "households_with_land_share"):
            cache[mid][k] = m["agriculture"].get(k)
    save(
        OUT / "counties.json",
        dict(
            vintage="INSTAT 2023–25 · ASK Census 2024 · WorldCover 2021",
            columns=columns,
            fields=fields,
            rows=[[cache[m["id"]][k] for k in columns] for m in m_by_index],
        ),
    )
    lenses = []
    for d in DEFS:
        k, group, label, icon, emoji, unit, fmt, scale, source, desc, note = d
        values = []
        for i, o in enumerate(w["owner"]):
            ci = w["county"][i]
            if o < 0 or ci < 0:
                v = None
            elif k == "gdp":
                v = states[o]["gdp"] / 1e6 if states[o]["gdp"] is not None else None
            elif k == "gdp_pc":
                v = states[o]["gdp_per_capita"]
            elif k in ("farmland", "forest", "developed"):
                v = w["pct"]["crop" if k == "farmland" else k][i] / 100 if w["cover"][i] > 0 else None
            elif k == "elevation":
                v = w["elev"][i]
            else:
                v = cache[m_by_index[ci]["id"]][k]
            values.append(round(v, 5) if isinstance(v, float) else v)
        vals = sorted(v for v in values if v is not None)
        lo, hi = vals[int((len(vals) - 1) * 0.02)], vals[int((len(vals) - 1) * 0.98)]
        lenses.append(
            dict(
                id=k,
                group=group,
                name=label,
                icon=icon,
                emoji=emoji,
                unit=unit,
                format=fmt,
                scale=scale,
                source=source,
                description=desc,
                note=note
                if k in ("cereals", "household_internet") or k not in XK_FIELDS
                else (
                    "Municipal census · Albania 2023 / Kosovo 2024"
                    if k
                    in (
                        "density",
                        "children",
                        "seniors",
                        "education",
                        "housing_occupancy",
                        "unoccupied_dwellings",
                    )
                    else note + " · Albania"
                ),
                **country_metadata(k, source, desc),
                **({"country": "XK"} if k in (*labour_fields, "agricultural_land", "declared_wage") else {}),
                **({"country": "AL"} if k in ("cereals", "gross_wage") else {}),
                **({"relatedSources": ["ask_labour_activity"]} if k == "employment_rate" else {}),
                values=values,
                domain=[lo, max(hi, lo + 1e-5)],
                ramp=RAMPS.get(k, RAMPS[group]),
                higher_is="neutral",
            )
        )
    save(
        OUT / "lenses.json",
        dict(
            vintage="INSTAT · ASK · ESA · Copernicus",
            groups=[
                dict(id=k, name=v)
                for k, v in (
                    ("people", "People"),
                    ("prosperity", "Economy"),
                    ("knowledge", "Knowledge"),
                    ("life", "Housing"),
                    ("land", "Land"),
                )
            ],
            lenses=lenses,
            askRegionalGDP=ask_regional_gdp(w),
        ),
    )


def make_sources(reports):
    data = []

    def source(id, title, homepage, year, notes, files, uses):
        record = dict(
            id=id,
            title=title,
            homepage=homepage,
            vintage=year,
            publisher="INSTAT – Institute of Statistics",
            license="© INSTAT – Institute of Statistics. Cite the publication and year. INSTAT permits personal copies of publications and prohibits commercial gain from those copies.",
            licenseUrl=POLICY,
            description=notes,
            used_for=uses,
            files=[],
        )
        for name, url in files:
            path = DATA / name
            record["files"].append(
                dict(
                    file=name,
                    url=url,
                    retrieved="2026-11-28",
                    sha256=sha256(path.read_bytes()).hexdigest(),
                    bytes=path.stat().st_size,
                )
            )
        data.append(record)
        return record

    source(
        "instat_census",
        "Population and Housing Census · Municipal residents and age",
        CENSUS,
        "18 September 2023",
        "Tables 7 and 6 give municipal age counts and prefecture totals. The 61 municipalities sum to the national total of 2,402,113.",
        [("population.xlsx", CENSUS), ("prefectures.xlsx", BASE_URL + "/media/13668/tab6.xlsx")],
        ["Municipal dossiers", "Population", "Age lenses", "City View citizens"],
    )
    qarks = source(
        "instat_education",
        "Population and Housing Census · Prefecture reports",
        CENSUS_PAGE,
        "18 September 2023",
        "Municipal table 2.10 reports residents aged 15+ by educational attainment. Table 3.1 gives administrative-unit populations. A place receives a separate city count only where Annex 115/2014 identifies the unit as exclusively urban; Tiranë includes its eleven urban subdivisions.",
        [],
        ["Science", "Citizens", "Urban population"],
    )
    for v in reports.values():
        qarks["files"].append(
            {k: v[k] for k in ("file", "url", "bytes", "sha256")} | dict(retrieved="2026-11-28")
        )
    housing = source(
        "instat_housing",
        "Population and Housing Census · Dwelling occupancy",
        CENSUS_PAGE,
        "18 September 2023",
        "Table 2.20 of the prefecture reports counts all conventional dwellings and records their occupancy status for each municipality. National table 32 independently confirms the totals. Unoccupied dwellings are measured on census day; no price or availability is recorded.",
        [("dwellings.xlsx", BASE_URL + "/media/13676/tab32.xlsx")],
        ["Housing Advisor", "Occupancy lenses", "Municipal dossiers"],
    )
    housing["files"].extend(
        {k: v[k] for k in ("file", "bytes", "sha256")}
        | dict(url=v["url"] + f"#page={v['housing_page']}", retrieved="2026-11-28")
        for v in reports.values()
    )
    source(
        "instat_enterprises",
        "Business register · Active enterprises by municipality",
        ENTERPRISES,
        "End-2024",
        "Table 1, active enterprises by economic activity, excluding farmers. Production counts goods-producing enterprises. Kolonjë and Pustec are marked confidential in the source. Goods-share specialisation compares each municipal share to the national share.",
        [("enterprises.xlsx", ENTERPRISES)],
        ["Production", "Local specialisations", "Business lenses"],
    )
    source(
        "instat_gdp",
        "Regional accounts · GDP at current prices",
        GDP,
        "2024 · released 5 November 2026",
        "Table B.2, millions of current lek, rounded to the nearest million by geographic unit. The rounded qark sum is one million lek below the separately rounded national figure. Gross domestic product per capita uses the published B.8 figure, in thousands of lek, converted to lek.",
        [("gdp.xlsx", GDP)],
        ["Gold", "GDP lenses", "Qark statistics"],
    )
    source(
        "instat_cereals",
        "Field crops · Cereal production by prefecture",
        CEREALS,
        "2025",
        "INSTAT/Ministry of Agriculture and Rural Development, field crops table 2. Cereal production in tonnes is available at the national and qark scales.",
        [("agriculture.xlsx", CEREALS)],
        ["Food", "Regional harvest lens"],
    )
    crops = crop_yearbook.read()
    source(
        crop_yearbook.SOURCE,
        "Agriculture Statistical Yearbook · Municipal harvests",
        crop_yearbook.PAGE,
        "2025",
        "Ministry of Agriculture and Rural Development, published by INSTAT. Municipal worksheets report cereal, "
        "vegetable, olive and vineyard grape production in metric tonnes. AlvaCiv matches municipality names and maps the observations. "
        "The vineyard series covers grapes harvested from vineyards.",
        [],
        ["Food", "Cereal harvest lens", "Explorer", "Land Advisor", "Municipal City View"],
    )["files"].append(dict(
        file="Agriculture Statistical Yearbook 2025.xlsx", url=crops["source"],
        sha256=crops["sha256"], bytes=crops["workbookBytes"], retrieved="2026-11-29",
    ))
    source(
        "instat_culture",
        "Culture statistics · Visits to material heritage institutions",
        CULTURE,
        "2025",
        "INSTAT/Ministry of Economy, Culture and Innovation, culture table 5. Museum, archaeological park, castle and other monument visits cover institutions under the ministry. The national table provides no breakdown by site or municipality.",
        [("culture.xls", CULTURE)],
        ["Culture"],
    )
    data.append(
        dict(
            id="administrative_law",
            title="Territorial division · Law No. 115/2014, annex",
            homepage=LAW,
            vintage="2014 territorial reform",
            publisher="Republic of Albania",
            license="Official legal text, Republic of Albania",
            description="The annex distinguishes cities from villages within each administrative unit. It supplies the geographic cross-check for city-only census populations.",
            used_for=["Urban population coverage"],
            files=[],
        )
    )
    data.append(
        dict(
            id="geonames_vore",
            title="Vorë · GeoNames settlement record",
            homepage="https://www.geonames.org/3183708/vore.html",
            vintage="Checked 28 November 2026",
            publisher="GeoNames",
            license="GeoNames geographical database · Creative Commons Attribution 4.0",
            licenseUrl="https://creativecommons.org/licenses/by/4.0/",
            description="The WGS84 position for the seat of Vorë uses populated-place record 3183708 in the GeoNames Albania gazetteer.",
            used_for=["Vorë coordinates"],
            files=[],
        )
    )
    employment = regional_employment.read()["employment"]
    source(
        "instat_regional_employment", "Labour Market 2025 · Employment by qark and sector",
        employment["url"], "2024 and 2025 · Labour Force Survey, table 3.3", regional_employment.LABOUR_NOTE,
        [], ["Economy Advisor", "Employment by qark"],
    )["files"].append(dict(file="Labour Market 2025 · table 3.3", url=employment["url"],
                           sha256=employment["sha256"], bytes=employment["bytes"], retrieved="2026-12-01"))
    data.extend(xk.sources())
    data.extend(pay.sources(POLICY))
    data.extend(read(DATA / "household-internet.json")["sources"])
    save(INPUT / "statistics-sources.json", data)
