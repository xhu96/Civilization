"""Pinned Labour Force Survey and Structural Business Survey observations."""

from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import DEVNULL, check_output

DATA = Path(__file__).parent / "input/statistics"
SECTORS = ("agriculture", "industry", "services", "total")
INSTAT = "https://instat.gov.al/media/z2spcnzy/tregu-i-punes-2025____.pdf"
ASK = "https://askapi.rks-gov.net/Custom/e56df7b5-fe59-4973-b2bd-9f7f47e63648.pdf"
LABOUR_NOTE = (
    "INSTAT Labour Force Survey household sample, residents aged 15 and over. "
    "Annual estimates of employed people in agriculture, industry and services for each qark and for Albania. "
    "The published totals and sector estimates are rounded separately."
)
B_F_NOTE = (
    "ASK Structural Business Survey 2024, table 1. AlvaCiv adds the national counts for mining (B), "
    "manufacturing (C), electricity and gas (D), water and waste (E), and construction (F). "
    "The table covers active enterprises in the surveyed sectors."
)


def read():
    return json.loads((DATA / "regional-employment.json").read_text())


def extract(directory):
    def page(filename, number):
        path = directory / filename
        text = check_output(["pdftotext", "-layout", "-f", str(number), "-l", str(number), str(path), "-"],
                            text=True, stderr=DEVNULL)
        return text, sha256(path.read_bytes()).hexdigest(), path.stat().st_size

    body, digest, size = page("labour.pdf", 51)
    assert "Employment by prefectures and main economic activities" in body
    rows = {}
    for line in body.split("TAB. 3.4")[0].splitlines():
        cols = line.split()
        if len(cols) != 9 or not all(re.fullmatch(r"\d+(?:\.\d{3})+", x) for x in cols[1:]):
            continue
        numbers = [int(x.replace(".", "")) for x in cols[1:]]
        rows[cols[0]] = {str(2024+y): dict(zip(SECTORS, numbers[y::2])) for y in (0, 1)}
    assert len(rows) == 13 and rows["Total"]["2025"]["total"] == 1172359
    for years in rows.values():
        for estimate in years.values():
            assert abs(sum(estimate[k] for k in SECTORS[:3]) - estimate["total"]) <= 1
    for year in ("2024", "2025"):
        for sector in SECTORS:
            assert abs(sum(v[year][sector] for k,v in rows.items() if k != "Total") - rows["Total"][year][sector]) <= 2
    qark = dict(rows=rows, url=INSTAT + "#page=51", sha256=digest, bytes=size)

    body, digest, size = page("sbs.pdf", 10)
    assert "2015–2024" in body
    counts = {}
    for line in body.split("Tab. 2:", 1)[0].splitlines():
        match = re.match(r"^\s*([B-F])\s{2,}.*?\s{2,}(\d+(?: \d{3})?)\s*$", line)
        if match:
            counts[match[1]] = int(match[2].replace(" ", ""))
    assert set(counts) == set("BCDEF") and sum(counts.values()) == 12837
    sbs = dict(year=2024, counts=counts, url=ASK + "#page=10", sha256=digest, bytes=size)
    return dict(employment=qark, enterprises=sbs)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory containing labour.pdf and sbs.pdf")
    args = parser.parse_args()
    (DATA / "regional-employment.json").write_text(json.dumps(extract(args.directory), ensure_ascii=False, indent=2) + "\n")
