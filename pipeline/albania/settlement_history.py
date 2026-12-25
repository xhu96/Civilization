"""Publish reviewed observations for named Albanian settlements in other years."""

import json
from pathlib import Path

INPUT = Path(__file__).parent / "input/statistics/settlement-population-review.json"
HISTORICAL_METHODS = {"census", "municipal-observation", "population-register", "published-local-series"}


def read():
    return json.loads(INPUT.read_text()) if INPUT.is_file() else {"approved": {}, "sources": []}


def for_place(approved, place_id, municipality):
    record = approved.get(place_id)
    if record is None:
        return []
    if municipality != record["municipality"]:
        raise ValueError(f"Historical municipality disagrees with {place_id}")
    history = record["history"]
    seen = set()
    for entry in history:
        identity = entry["year"], entry["method"]
        precision = entry.get("precisionResidents", 1)
        if (entry["scope"] != "settlement" or type(entry["year"]) is not int or not 0 < entry["year"] < 2023
                or entry["method"] not in HISTORICAL_METHODS
                or type(entry["residents"]) is not int or entry["residents"] < 0
                or type(precision) is not int or precision < 1 or entry["residents"] % precision
                or type(entry.get("approximate", False)) is not bool
                or identity in seen or not entry["name"] or not entry["url"].startswith("https://")):
            raise ValueError(f"Invalid historical observation for {place_id}: {entry}")
        seen.add(identity)
    return sorted(history, key=lambda entry: -entry["year"])
