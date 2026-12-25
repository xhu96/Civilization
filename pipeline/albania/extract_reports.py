"""Extract census observations from INSTAT's bilingual prefecture reports with pdftotext."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
from urllib.request import urlopen
import unicodedata

BASE = Path(__file__).resolve().parent
DATA = BASE / "input" / "statistics"
CACHE = BASE / "cache" / "census_reports"
REPORTS = dict(
    berati="225iiyv2",
    dibra="qgbnn0iy",
    durresi="dlpbqp4m",
    elbasani="lgfdceha",
    fieri="bzxpmqrq",
    gjirokastra="3gujdxaq",
    korca="hm3clxly",
    kukesi="zlchcerr",
    lezha="o5dj0c2j",
    shkodra="t2ymsvam",
    tirana="asud245y",
    vlora="jrsa5pij",
)
# Law 115/2014, annex, last two columns. Only use a municipal seat's unit when it consists solely
# of the named city; Tiranë's city is the combined eleven urban subdivisions. Mixed units stay null.
CITY_ONLY = """Berat|Kuçovë|Çorovodë|Poliçan|Peshkopi|Burrel|Durrës|Shijak|Elbasan|Cërrik|Peqin|Gramsh|Librazhd|Fier|Ballsh|Gjirokastër|Libohovë|Tepelenë|Memaliaj|Përmet|Korçë|Ersekë|Bilisht|Pogradec|Bajram Curri|Lezhë|Koplik|Shkodër|Kavajë|Vlorë|Selenicë|Tiranë|Leskovik"""
LAW = "https://qeverisjavendore.gov.al/wp-content/uploads/2025/04/Ligj-115_2014-Per-ndarjen-administrativo-territoriale-te-njesive-te-qeverisjes-vendore-ne-RSH.pdf"


def key(name):
    normalized = unicodedata.normalize("NFKD", name.strip().lower())
    name = "".join(c for c in normalized if c.isalpha() and not unicodedata.combining(c))
    return {
        "lushnje": "lushnje",
        "uravajgurore": "dimal",
        "vaudejes": "vauidejes",
        "fushearres": "fushearrez",
        "korce": "korce",
        "malesiemadhe": "malesiemadhe",
    }.get(name, name)


def values(line):
    line = re.sub(r"^\s*(Gjithsej|Total|Meshkuj|Male|Femra|Female)\s+", "", line)
    fields = re.split(r"\s{2,}", line.strip())
    if len(fields) < 2:
        return "", []
    vals = []
    for f in fields[1:]:
        if not re.fullmatch(r"[\d ]+|[-–]", f):
            return "", []
        vals.append(0 if f in ("-", "–") else int(f.replace(" ", "")))
    return key(fields[0]), vals


def section(doc, start, end):
    # Headers can repeat on page breaks. Use the first complete header after the table of contents.
    pos = doc.index("Tab. 2.1 ", doc.index("Tab. 2.1 ") + 1)
    a = doc.index(start, pos)
    return doc[a : doc.index(end, a)].splitlines()


def report(name):
    url = f"https://www.instat.gov.al/media/{REPORTS[name]}/cens-2023-{name}.pdf"
    file = CACHE / url.split("/")[-1]
    if not file.exists():
        file.write_bytes(urlopen(url, timeout=90).read())
    text = subprocess.check_output(["pdftotext", "-q", "-layout", str(file), "-"]).decode()
    edu, population = {}, {}
    for line in section(text, "Tab. 2.10 ", "Tab. 2.11 "):
        label, counts = values(line)
        if len(counts) != 11 or label in edu:
            continue
        assert counts[0] == sum(counts[1:]), (name, label, counts)
        edu[label] = counts
    city_keys = {key(n) for n in CITY_ONLY.split("|")}
    for line in section(text, "Tab. 3.1 ", "Tab. 3.2 "):
        label, counts = values(line)
        if label in city_keys and len(counts) == 12:
            assert counts[0] == sum(counts[1:4]) == counts[4] + counts[8]
            population[label] = counts[0]
    block = section(text, "Tab. 2.20 ", "Tab. 2.21 ")
    names = [key(name) for name in re.split(r"\s{2,}", block[7].strip())]
    totals = [values(line)[1] for line in block if re.search(r"Gjithsej *\| *Total", line)]
    if len(totals) != 3 or set(names) != set(edu) or any(len(row) != len(names) for row in totals):
        raise ValueError(f"Housing table is incomplete for {name}")
    dwellings = dict(zip(names, zip(*totals)))
    assert all(n == occupied + empty for n, occupied, empty in dwellings.values())
    pages = text.split("\f")
    housing_page = next(
        i + 1
        for i, page in enumerate(pages)
        if "Tab. 2.20 " in page and "Occupancy status and type of building" in page
    )
    edu_page = next(i + 1 for i, page in enumerate(pages) if "Tab. 2.10 " in page and "Short cycle" in page)
    city_pages = {}
    actual = text.index("Tab. 2.1 ", text.index("Tab. 2.1 ") + 1)
    start = text.index("Tab. 3.1 ", actual)
    stop = text.index("Tab. 3.2 ", start)
    page_number = text[:start].count("\f") + 1
    for i, page in enumerate(text[start:stop].split("\f"), start=page_number):
        for line in page.splitlines():
            label, counts = values(line)
            if label in population and len(counts) == 12 and counts[0] == population[label]:
                city_pages[label] = i
    assert set(city_pages) == set(population)
    return dict(
        file=file.name,
        url=url,
        sha256=sha256(file.read_bytes()).hexdigest(),
        bytes=file.stat().st_size,
        education=edu,
        urban_population=population,
        housing=dwellings,
        housing_page=housing_page,
        education_page=edu_page,
        city_pages=city_pages,
    )


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = dict(zip(REPORTS, executor.map(report, REPORTS)))
    (DATA / "reports.json").write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    print({k: (len(v["education"]), len(v["urban_population"])) for k, v in results.items()})
