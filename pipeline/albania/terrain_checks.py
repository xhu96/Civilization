"""Verify terrain and hydrology against fixed lowland and mountain windows in Kosovo."""

import json
from pathlib import Path
from statistics import median
from .geo import GRID, lonlat, project

ROOT = Path(__file__).resolve().parents[2]
WINDOWS = {
    "Rugova": (20.03, 42.65, 20.22, 42.78),
    "Fushë Kosovë": (21.00, 42.54, 21.10, 42.65),
}


def inside(lon, lat, window):
    west, south, east, north = window
    return west <= lon <= east and south <= lat <= north


def inspect_window(w, bounds):
    cells = [
        i
        for i, owner in enumerate(w["owner"])
        if owner >= 0
        and w["states"][owner]["country"] == "XK"
        and inside(*lonlat(*GRID.center(*GRID.col_row(i))), bounds)
    ]
    rivers = {
        r["name"]
        for r in w["rivers"]
        if any(
            inside(*lonlat(x, y), bounds) for x, y in zip(r["pts"][::2], r["pts"][1::2])
        )
    }
    if not cells:
        raise ValueError(f"No Kosovo land samples in {bounds}")
    observations = {
        "elevation_m": w["elev"],
        "relief_class": w["relief"],
        "tree_percent": w["pct"]["forest"],
        "crop_percent": w["pct"]["crop"],
    }
    return {
        "cells": len(cells),
        "rivers": sorted(rivers),
        **{k: median(v[i] for i in cells) for k, v in observations.items()},
    }


def check(world=None):
    w = world or json.loads((ROOT / "web/data/world.json").read_bytes())
    profiles = {name: inspect_window(w, bounds) for name, bounds in WINDOWS.items()}
    mountains, plain = profiles.values()
    assert mountains["elevation_m"] - plain["elevation_m"] > 700, profiles
    assert mountains["relief_class"] >= 2 and plain["relief_class"] == 0, profiles
    assert mountains["tree_percent"] > 50 and plain["crop_percent"] > 50, profiles
    assert (
        "Lumbardhi i Pejës" in mountains["rivers"] and "Sitnicë" in plain["rivers"]
    ), profiles
    for name in ("Drini i Bardhë", "Ibër", "Lepenc", "Morava e Binçës"):
        assert any(r["name"] == name and len(r["pts"]) >= 4 for r in w["rivers"]), name
    outlines = {f["id"]: f for f in w["reservoirOutlines"]}
    assert set(outlines) == {"ujman", "batllava", "badoc", "radoniq", "perlepnica"}
    # Ujman spans a border. The whole OSM polygon should survive even beyond Kosovo's owner cells.
    ring = outlines["ujman"]["rings"][0]
    longitudes = [lonlat(x, y)[0] for x, y in zip(ring[::2], ring[1::2])]
    assert min(longitudes) < 20.45 and max(longitudes) > 20.64
    assert (
        w["projection"]["shareOffsetY"] == 900 and len(set(w["owner"]) - {-1, -2}) == 19
    )
    assert len(set(w["county"]) - {-1}) == 99
    return profiles


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))
