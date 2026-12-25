"""Extract the 46 municipalities and their administrative units from the Law 100/2026 annex."""

import argparse
import json
from pathlib import Path


def text(value):
    return " ".join((value or "").replace("- ", "-").split())


def extract(path):
    import pdfplumber

    municipalities = []
    region = municipality = None
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages[2:28]:
            table = page.extract_table(dict(snap_x_tolerance=3, snap_y_tolerance=3, intersection_tolerance=5))
            assert table and len(table[0]) == 8 and table[1][3] == "Bashkia", page.page_number
            for row in table[2:]:
                _, qark, _, name, seat, _, unit, _ = map(text, row)
                if qark:
                    region = qark.replace("Gjirokast ër", "Gjirokastër")
                if name:
                    for broken, fixed in (("Gjirokast ër", "Gjirokastër"), ("Rrogozhi në", "Rrogozhinë"),
                                          ("Mallakast ër", "Mallakastër")):
                        name, seat = name.replace(broken, fixed), seat.replace(broken, fixed)
                    municipality = dict(name=name, region=region, seat=seat, page=page.page_number, units=[])
                    municipalities.append(municipality)
                if unit:
                    for broken, fixed in (("Administrati ve", "Administrative"),
                                          ("Skënderbega s", "Skënderbegas")):
                        unit = unit.replace(broken, fixed)
                    municipality["units"].append(dict(name=unit, page=page.page_number))
    assert len(municipalities) == 46, len(municipalities)
    assert all(m["units"] for m in municipalities)
    return municipalities


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annex", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.write_text(json.dumps(extract(args.annex), ensure_ascii=False, indent=2) + "\n")
