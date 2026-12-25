"""Pinned observations for wages, disposable income and city rent benchmarks."""

from collections import defaultdict
from hashlib import file_digest
import json
import math
from pathlib import Path
import re
from subprocess import check_output

from .extract_reports import DATA, key

INPUT = DATA / "household-economy.json"
REGIONAL = "https://www.instat.gov.al/media/hj4bq120/vjetari-statistikor-rajonal-2025.pdf"
ATK = "https://www.atk-ks.org/wp-content/uploads/2025/04/Punesimi-2025.xlsx"
ATK_GUIDE = "https://www.atk-ks.org/wp-content/uploads/2024/02/Open-Data-Codebook.pdf"
SILC = "https://instat.gov.al/media/34cnk34o/tab-6-t%C3%AB-ardhurat-mesatare-mujore-t%C3%AB-disponueshme-t%C3%AB-individ%C3%ABve.xlsx"
RENT = "https://ec.europa.eu/eurostat/documents/6939681/0/Booklet_2026_rents_2025_e_Final.pdf/d2cd0065-f017-16a7-dfa2-7dad9d6fa84b?t=1766065004758"
ASK = "https://askapi.rks-gov.net/Custom/6710f2b6-7a5e-48cd-bded-80d9df03c8b7.pdf"
INCOME_XK = "https://ec.europa.eu/eurostat/databrowser/view/ilc_di03/default/table?lang=en"
INCOME_XK_QUERY = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_di03?freq=A&sex=T&age=TOTAL&statinfo=MED_EI&unit=EUR&geo=XK&sinceTimePeriod=2018"
RENT_NOTE = "Eurostat's survey covers standard dwelling types in selected city neighbourhoods used for EU staff cost-of-living comparisons."
ATK_NOTE = (
    "2025 tax declarations grouped by employer registration municipality. AlvaCiv weights the published group means "
    "by the number of employee records in each month. Groups with unreported pay are excluded. Public-sector "
    "declarations are registered in Prishtinë."
)
WAGE_NOTE = "Average gross monthly wage per salaried employee in 2024. INSTAT calculations from tax administration records."
FILES = {
    "regional.pdf": (REGIONAL, "3bb75ea53eaf4c2a3f4b7c267a1607d846499a59c68ce05f66cfdce7b71f4f97"),
    "payments-xk.xlsx": (ATK, "94af6d840c16e3bcb90b996688062c27e632ca03634776682044c82eac86b108"),
    "al-income.xlsx": (SILC, "bcb39c448628096e85fb1b8e48feb9a55d2f67a525385efd24d74069f17b0627"),
    "rent.pdf": (RENT, "c2fc71a2bd5fd8d3d14bdbb736aad491e9a5987663145e2242fea3ee6a03ae6a"),
}


def read():
    return json.loads(INPUT.read_text(encoding="utf-8"))


def extract(directory):
    from openpyxl import load_workbook

    for name, (_, digest) in FILES.items():
        with (directory / name).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest, name
    geographies = {}
    for country, prefix in (("AL", ""), ("XK", "kosovo-")):
        features = json.loads((DATA.parent / (prefix + "municipalities.geojson")).read_text())["features"]
        geographies[country] = {key(f["properties"]["name"]): f["properties"] for f in features}
    pages = check_output(["pdftotext", "-layout", str(directory / "regional.pdf"), "-"], text=True).split("\f")
    qarks = {}
    municipal = {}
    for page, county in enumerate(("Berat", "Dibër", "Durrës", "Elbasan", "Fier", "Gjirokastër",
                                   "Korçë", "Kukës", "Lezhë", "Shkodër", "Tiranë", "Vlorë"), 6):
        profile = pages[page-1]
        qark = re.search(r"Paga mesatare mujore e personave të punësuar \(lekë\)\s+(\d{2}\.\d{3})", profile)
        qarks[key(county)] = dict(value=int(qark[1].replace(".", "")), page=page)
        seen = set()
        for line in profile.split("Bashkitë", 1)[1].splitlines():
            cols = re.split(r"\s{2,}", line.strip())
            if len(cols) not in (9, 10) or not re.fullmatch(r"\d{2}\.\d{3}", cols[-4]):
                continue
            name = key(cols[-9])
            # On this page the county label shares the line between the two halves of Malësi e Madhe.
            if county == "Shkodër" and name == "shkoder" and name in seen:
                assert "MALËSI E" in profile and "MADHE" in profile and cols[-4] == "61.536"
                name = "malesiemadhe"
            if name == "gjirokastertepelene":
                name = "tepelene"
            assert geographies["AL"][name]["county"] == county and name not in seen
            seen.add(name)
            municipal[geographies["AL"][name]["id"]] = dict(value=int(cols[-4].replace(".", "")), page=page)
    assert len(qarks) == 12 and len(municipal) == 61
    assert "77.485 lekë" in pages[48]

    # Each workbook row is one distinct month, industry, registration type and municipality.
    atlas_names = geographies["XK"]
    workbook = load_workbook(directory / "payments-xk.xlsx", read_only=True, data_only=True)
    totals = defaultdict(list)
    cells = set()
    try:
        rows = iter(workbook.active.iter_rows(min_row=7, values_only=True))
        header = next(rows)
        assert "Municipality" in header[5] and "Number of  employees" in header[7] and "Average Wage" in header[27]
        for r in rows:
            year, month, sector, _, registration, place, _, workers = r[:8]
            group = (month, sector, registration, place)
            assert year == 2025 and 1 <= month <= 12 and group not in cells and type(workers) is int and workers > 0
            assert workers == sum(r[i] or 0 for i in (8, 10)) == sum(r[i] or 0 for i in (11, 12, 13))
            cells.add(group)
            name = {"gllogoc":"gllogovc", "zvecan":"zveqan", "mitroviceveriore":"mitrovicaveriore"}.get(key(place), key(place))
            wage = r[27]
            assert wage is None or (type(wage) in (int, float) and wage > 0 and math.isfinite(wage))
            totals[atlas_names[name]["id"]].append((month, workers, wage))
    finally:
        workbook.close()
    assert len(totals) == 38 and len(cells) == 18402
    declared = {}
    for mid, records in totals.items():
        assert {m for m, _, _ in records} == set(range(1, 13))
        reported = sum(n for _, n, v in records if v is not None)
        declared[mid] = dict(value=round(math.fsum(n*v for _, n, v in records if v is not None)/reported, 2),
                             observed=reported, total=sum(n for _, n, _ in records))
    workbook = load_workbook(directory / "al-income.xlsx", read_only=True, data_only=True)
    try:
        assert workbook["Tab.6"]["J5"].value == 2025 and workbook["Tab.6"]["J6"].value == 56.487
    finally:
        workbook.close()
    pages = check_output(["pdftotext", "-layout", str(directory / "rent.pdf"), "-"], text=True).split("\f")
    rent = {}
    for city, mid, currency in (("Tirana", "50", "ALL"), ("Pristina", "XK-19", "EUR")):
        line = next(l for l in pages[5].splitlines() if re.search(r"\b" + city + r"\s{2,}", l))
        vals = re.split(r"\s{2,}", line.strip())[-6:]
        assert vals[-1] == currency
        rent[mid] = dict(currency=currency, values=[None if v == "-" else int(v.replace(" ", "")) for v in vals[:5]])
    return dict(municipal=municipal, declared=declared, qarks=qarks, rent=rent,
                national={
                    "AL": {"wage": 77485, "income": 56487}, "XK": {"wage": 713, "income": 2059},
                })


def sources(policy):
    eurostat = "https://ec.europa.eu/eurostat/help/copyright-notice"
    rows = [
        ("instat_municipal_wage", "Regional Statistical Yearbook 2025 · Wages", "INSTAT", REGIONAL + "#page=6",
         "2024 · released 2026", WAGE_NOTE + " Municipal and qark tables on pages 6–17. National figure on page 49.",
         policy, ["regional.pdf"]),
        ("atk_declared_wage", "Tax Administration of Kosovo · Employment 2025", "Tax Administration of Kosovo", ATK,
         "2025 · January–December", ATK_NOTE, None, ["payments-xk.xlsx"]),
        ("instat_disposable_income", "SILC 2025 · Monthly mean equivalised disposable income", "INSTAT", SILC,
         "Income year 2024 · survey 2025", "National mean monthly disposable income per equivalent person. The survey uses the modified OECD household equivalence scale.",
         policy, ["al-income.xlsx"]),
        ("ask_national_wage", "Level of wages in Kosovo in 2025", "Kosovo Agency of Statistics (ASK)", ASK,
         "2025", "National mean gross monthly wage per employee.", None, []),
        ("eurostat_xk_income", "SILC · Equivalised disposable income in Kosovo", "Eurostat", INCOME_XK,
         "2018 observation", "National median annual equivalised disposable income, all ages and sexes.",
         eurostat, []),
        ("eurostat_reference_rent", "Rent prices 2025 · Selected city neighbourhoods", "Eurostat", RENT + "#page=6",
         "2025", RENT_NOTE + " Rounded monthly amounts by dwelling type.",
         eurostat, ["rent.pdf"]),
    ]
    result = []
    for id, title, publisher, homepage, vintage, description, terms, names in rows:
        files = [dict(file=n, url=FILES[n][0], sha256=FILES[n][1]) for n in names]
        if id == "atk_declared_wage":
            files.append(dict(file="Tax Administration Open Data Codebook", url=ATK_GUIDE))
        if id == "eurostat_xk_income":
            files.append(dict(file="Filtered national SILC series (JSON)", url=INCOME_XK_QUERY))
        credit = "European Union, Eurostat" if publisher == "Eurostat" else publisher
        result.append(dict(id=id, title=title, publisher=publisher, homepage=homepage, vintage=vintage,
                           description=description, license="© " + credit, licenseUrl=terms, files=files))
    return result


if __name__ == "__main__":
    import sys

    INPUT.write_text(json.dumps(extract(Path(sys.argv[1])), ensure_ascii=False, indent=2) + "\n")
