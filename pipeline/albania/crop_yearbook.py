"""Extract four municipal production series from INSTAT's 2025 agriculture yearbook."""

from collections import defaultdict
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys

from .extract_reports import DATA, key

PAGE = "https://www.instat.gov.al/en/themes/agriculture-and-fishery/agriculture/"
URL = "https://www.instat.gov.al/media/bcdfoosw/vjetari-statistikor-ne-bujqesi-_2025_final_20260612_4.xlsx"
SHA256 = "5b4b81e3669b2b63397b042e53588bb2f2894ceef367a7c6ecc5d27364793a13"
SOURCE = "instat_crop_yearbook"
INPUT = DATA / "crop-yearbook-2025.json"
CROPS = {
    "cereals": "Cereal harvest",
    "vegetables": "Vegetable harvest",
    "olives": "Olive harvest",
    "vineyard_grapes": "Vineyard grape harvest",
}


def extract(path):
    from openpyxl import load_workbook

    with path.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Unexpected INSTAT Agriculture Statistical Yearbook edition")
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        field = list(book["Prodhimi bime arash "].values)
        permanent = list(book["Prodhimi_drufrutore "].values)
    finally:
        book.close()
    assert field[18][0] == "Production of field crops,by municipalities, 2025"
    assert permanent[21][1] == "Production of permanent crops by municipalities, 2025"
    geography = json.loads((DATA.parent / "municipalities.geojson").read_text())["features"]
    county_by_municipality = {key(f["properties"]["name"]): key(f["properties"]["county"]) for f in geography}
    records = defaultdict(dict)

    for rows, number, name, columns, qarks, national, municipalities in (
        (field, 0, 1, {"cereals": 2, "vegetables": 8}, slice(3, 15), 15, slice(22, 83)),
        (permanent, 1, 2, {"olives": 4, "vineyard_grapes": 8}, slice(4, 16), 16, slice(25, 86)),
    ):
        municipal_rows = rows[municipalities]
        assert [row[number] for row in municipal_rows] == list(range(1, 62))
        seen = set()
        for row in municipal_rows:
            town = key(row[name])
            if town == "mmadhe":
                town = "malesiemadhe"
            assert town not in seen
            seen.add(town)
            for crop, col in columns.items():
                value = row[col]
                assert type(value) in (int, float) and value >= 0 and math.isfinite(value)
                records[town][crop] = round(value, 3)
        assert seen == set(county_by_municipality)
        for crop, col in columns.items():
            subtotals = defaultdict(float)
            for town, county in county_by_municipality.items():
                subtotals[county] += records[town][crop]
            for row in rows[qarks]:
                assert abs(subtotals[key(row[name])] - row[col]) < 0.04, (crop, row[name])
            assert abs(sum(subtotals.values()) - rows[national][col]) < 0.04, crop
    return dict(year=2025, source=URL, sha256=SHA256, workbookBytes=path.stat().st_size, municipalities=dict(records))


def read():
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    assert data["year"] == 2025 and data["sha256"] == SHA256 and data["source"] == URL
    assert len(data["municipalities"]) == 61
    assert all(row.keys() == CROPS.keys() for row in data["municipalities"].values())
    return data


if __name__ == "__main__":
    INPUT.write_text(json.dumps(extract(Path(sys.argv[1])), ensure_ascii=False, indent=2) + "\n")
