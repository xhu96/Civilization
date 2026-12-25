"""Refresh the pinned, narrow ASK PxWeb extracts used by the Kosovo edition."""

from concurrent.futures import ThreadPoolExecutor
import argparse
from datetime import date
from html import unescape
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

DATA = Path(__file__).parent / "input/kosovo-statistics"
API = "https://askdata.rks-gov.net/api/v1/en/ASKdata/"
CENSUS = "Census population/"
SETTLE = CENSUS + "6_Sipas vendbanimeve"
HOUSING = CENSUS + "5_Ndërtesat, banesat dhe ekonomitë familjare/"
PATHS = {
    "census": CENSUS + "1_Demographic_Characteristics/tab04census.px",
    "education": CENSUS + "2_Education/tabcensusedu3.px",
    "housing": HOUSING + "tab01ncensus.px",
    "cereals": "Agriculture/Agricultural Household Survey/aeb02.px",
    "production": "Structural business statistics/asn01.px",
    "culture": "Culture and sport/Culture Statistics/cultura02.px",
    "gdp": "National and government accounts/National accounts/Annual national accounts/gdp09.px",
}
LABOUR = CENSUS + "4_Labour market/"
LABOUR_JOBS = [
    ("labour_activity", LABOUR + "lc02ensus.px", {"Type of residence": ["Total"], "Sex": ["Total"]}),
    ("labour_status", LABOUR + "lc03ensus.px", {"Type of residence": ["Total"], "Sex": ["Total"]}),
    ("labour_industries", LABOUR + "lc13ensus.px", {"Employment status": ["Total"], "Sex": ["Total"]}),
]
AGRICULTURE_JOB = ("agricultural_land", CENSUS + "Agriculture/agri02.px", {})
CULTURE_JOB = ("culture", PATHS["culture"], {"Year": ["2024"], "Variables": ["Visitors"]})


def request(path, body=None):
    req = Request(
        API + quote(path),
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json"},
    )
    for attempt in range(5):
        try:
            with urlopen(req, timeout=40) as response:
                return response.read()
        except URLError:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))


def site(path):
    directory, table = path.rsplit("/", 1)
    return "https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__" + quote(
        directory.replace("/", "__") + "/" + table + "/"
    )


def extract(name, path, selectors):
    variables = json.loads(request(path))["variables"]
    query = []
    for v in variables:
        labels = selectors.get(v["text"])
        if name.startswith("settlements-") and v["code"] == "Viti":
            labels = ["2024"]
        if labels is None:
            values = v["values"]
        else:
            index = {s.strip(): k for k, s in zip(v["values"], v["valueTexts"])}
            if "Ukupno" in index:
                index["Total"] = index["Ukupno"]
            values = [index[label] for label in labels]
        query.append(dict(code=v["code"], selection=dict(filter="item", values=values)))
    raw = request(path, {"query": query, "response": {"format": "json-stat2"}})
    data = json.loads(raw)
    assert "value" in data
    source_url = site(path)
    with urlopen(source_url, timeout=30) as document:
        page = unescape(" ".join(re.sub("<[^>]+>", " ", document.read().decode()).split()))
    flag = re.search(r"Copyright\s+(Yes|No)(?:\s|$)", page)
    target = DATA / f"{name}.json"
    target.write_bytes(raw)
    return dict(
        file=target.name,
        url=source_url,
        copyright=flag[1] if flag else "Not specified",
        api=API + quote(path),
        sha256=hashlib.sha256(raw).hexdigest(),
        bytes=len(raw),
        retrieved=date.today().isoformat(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--labour", action="store_true", help="Refresh only the three labour market tables")
    group.add_argument("--agriculture", action="store_true", help="Refresh only the agricultural land table")
    group.add_argument("--culture", action="store_true", help="Refresh the gallery visitor counts and published total")
    args = parser.parse_args()
    partial_refresh = args.labour or args.agriculture or args.culture
    DATA.mkdir(parents=True, exist_ok=True)
    jobs = [] if partial_refresh else [
        ("census", PATHS["census"], {"Sex": ["Total"]}),
        ("education", PATHS["education"], {"Sex": ["Total"], "Ethnicity": ["Total"]}),
        ("housing", PATHS["housing"], {"Type of residence": ["Total"]}),
        (
            "cereals",
            PATHS["cereals"],
            {
                "Year": ["2025"],
                "Crops": ["Wheat", "Corn", "Barley and barley beer", "Rye", "Oat", "Other grain cereals"],
                "Variables": ["Production (tons)"],
            },
        ),
        ("production", PATHS["production"], {"year": ["2023"]}),
        (
            "gdp",
            PATHS["gdp"],
            {"Year": ["2024"], "NACE Rev2-Economic activities": ["Gross Domestic Product"]},
        ),
    ]
    for sub in ([] if partial_refresh else json.loads(request(SETTLE))):
        code = int(sub["id"].split()[0])
        path = SETTLE + "/" + sub["id"] + f"/PopSex{code:02}.px"
        if code in (37, 38):
            # PopSex37/38 have misaligned totals. Population-and-household and age tables agree.
            path = SETTLE + "/" + sub["id"] + f"/PopEF{code}.px"
            selectors = {"Year": ["2024"], "Variable": ["Population"]}
        else:
            selectors = {"Year": ["2024"], "Sex": ["Total"]}
        jobs.append((f"settlements-{code:02}", path, selectors))
    if args.labour or not partial_refresh:
        jobs.extend(LABOUR_JOBS)
    if args.agriculture or not partial_refresh:
        jobs.append(AGRICULTURE_JOB)
    if args.culture or not partial_refresh:
        jobs.append(CULTURE_JOB)
    manifest_path = DATA / "sources.json"
    manifest = json.loads(manifest_path.read_text()) if partial_refresh else {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        files = list(pool.map(lambda args: extract(*args), jobs))
    manifest.update({j[0]: f for j, f in zip(jobs, files)})
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"Archived {len(files)} ASK query responses.")


if __name__ == "__main__":
    main()
