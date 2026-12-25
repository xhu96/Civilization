"""Rebuild municipal internet observations from INSTAT reports and an ASK PxWeb response."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from .extract_reports import DATA, key
from .kosovo_statistics import DATA as ASK_DATA, agricultural_land

ASK_API = ("https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/"
           "Qasja%20n%C3%AB%20ICT/tik02census.px")
ASK_TABLE = ("https://askdata.rks-gov.net/pxweb/en/ASKdata/"
             "ASKdata__Census%20population__Qasja%20n%C3%AB%20ICT/tik02census.px/")
INSTAT_CENSUS = ("https://www.instat.gov.al/en/themes/censuses/census-of-population-and-housing/"
                "publications/2023/main-results-of-the-population-and-housing-census-2023")
INSTAT_POLICY = "https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf"


def columns(text):
    return re.split(r" {2,}", text.strip())


def counts(text):
    return [int(part.replace(" ", "")) for part in columns(text) if re.fullmatch(r"\d[\d ]*", part)]


def read_report(pdf):
    pages = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True).split("\f")
    amenities_page, amenities = next(
        (i, page) for i, page in enumerate(pages, 1)
        if "Tab. 2.18" in page and "Physical internet connection" in page
    )
    lines = amenities.splitlines()
    television = next(i for i, line in enumerate(lines) if "Televizor | TV" in line)
    header = columns(lines[television - 2])
    if "Malësi e" in lines[television - 3] and "Madhe" in lines[television - 1]:
        header.insert(1, "Malësi e Madhe")
    connected = counts(next(line.split("Physical internet connection", 1)[1] for line in lines
                            if "Physical internet connection" in line))
    assert len(connected) == len(header) + 1 and connected[0] == sum(connected[1:]), pdf
    start = next(i for i, page in enumerate(pages) if "Inhabited dwellings, households and "
                 "population by municipality and administrative unit" in page and i > 90)
    households = {}
    for i in range(start, len(pages)):
        if "Tab. 3.8" in pages[i]:
            break
        lines = pages[i].splitlines()
        for j, line in enumerate(lines):
            line = line.strip()
            if line.startswith("BASHKIA "):
                fields = columns(line)
                values = counts(line) or counts(lines[j + 1])
                assert len(values) == 3 and key(fields[0][8:]) not in households, (pdf, line)
                households[key(fields[0][8:])] = (values[1], i + 1)
    assert set(households) == {key(name) for name in header}, (pdf, households.keys(), header)
    return {key(name): (numerator, *households[key(name)])
            for name, numerator in zip(header, connected[1:], strict=True)}, amenities_page


def file_record(path, url, **detail):
    raw = path.read_bytes()
    return dict(file=path.name, url=url, sha256=sha256(raw).hexdigest(), bytes=len(raw),
                retrieved="2026-12-01", **detail)


def build(pdf_directory, ask_file):
    reports = json.loads((DATA / "reports.json").read_text())
    world = json.loads((Path(__file__).resolve().parents[2] / "web/data/world.json").read_text())
    ids = {key(m["name"]): m["geoid"] for m in world["counties"] if m["country"] == "AL"}
    result = {}
    instat_files = []
    for report in reports.values():
        pdf = pdf_directory / report["file"]
        values, page = read_report(pdf)
        instat_files.append(file_record(pdf, report["url"] + f"#page={page}",
                                       table="2.18", denominatorPages=sorted({row[2] for row in values.values()})))
        assert not (set(result) & {ids[name] for name in values})
        result.update({ids[name]: dict(connected=n, households=d,
                                      sourceUrl=report["url"] + f"#page={page}",
                                      denominatorUrl=report["url"] + f"#page={p}")
                       for name, (n, d, p) in values.items()})
    assert len(result) == 61 and all(0 < r["connected"] <= r["households"] for r in result.values())
    ask = json.loads(ask_file.read_text())
    assert ask["size"] == [39, 1, 1] and ask["source"] == "ASK" and not ask.get("status")
    geo, residence, technology = [ask["dimension"][dimension]["category"] for dimension in ask["id"]]
    assert geo["index"] == {str(i): i for i in range(39)}
    assert list(residence["label"].values()) == ["Total"]
    assert list(technology["label"].values()) == ["Internet connection"]
    denominators = agricultural_land()
    assert ask["value"][0] == sum(ask["value"][1:])
    for code, count in enumerate(ask["value"]):
        total = denominators[code]["households"]
        assert type(count) is int and 0 <= count <= total
        if code:
            result[f"XK-{code:02}"] = dict(connected=count, households=total, sourceUrl=ASK_TABLE)
    agriculture = json.loads((ASK_DATA / "sources.json").read_text())["agricultural_land"]
    sources = [
        dict(id="instat_household_internet", title="Census 2023 · Physical household internet connection",
             publisher="INSTAT – Institute of Statistics", vintage="18 September 2023",
             homepage=INSTAT_CENSUS, files=instat_files, used_for=["Household internet lens", "Explorer"],
             description="Table 2.18 gives private households with a physical internet line. Table 3.7 provides "
                         "the corresponding municipal household totals in the 61 census municipalities.",
             license="© INSTAT. Attributed numerical observations with ratios calculated by AlvaCiv. INSTAT permits "
                     "personal copies of its publications and prohibits commercial gain from those copies.",
             licenseUrl=INSTAT_POLICY),
        dict(id="ask_household_internet", title="ReKos 2024 · Household internet connection",
             publisher="Kosovo Agency of Statistics (ASK)", vintage="2024", homepage=ASK_TABLE,
             files=[file_record(ask_file, ASK_API, selection="All municipalities / Total / Internet connection"),
                    agriculture],
             used_for=["Household internet lens", "Explorer"],
             description="Internet connection of enumerated households in 38 municipalities, divided by "
                         "enumerated households from the ReKos agricultural-land table. Technology and speed "
                         "are unspecified. The four northern municipalities exclude estimated households.",
             license="© Kosovo Agency of Statistics. Attributed published numerical observations. "
                     "The internet table metadata gives no explicit reuse licence."),
    ]
    return dict(municipalities=result, sources=sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_directory", type=Path)
    parser.add_argument("ask_json_stat2", type=Path)
    args = parser.parse_args()
    result = build(args.pdf_directory, args.ask_json_stat2)
    (DATA / "household-internet.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
