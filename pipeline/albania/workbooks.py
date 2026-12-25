"""Download and verify the seven original INSTAT workbooks used by the atlas."""

import argparse
from hashlib import sha256
from http.client import HTTPException
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


INPUT = Path(__file__).resolve().parent / "input"
WORKBOOKS = (
    "agriculture.xlsx",
    "culture.xls",
    "dwellings.xlsx",
    "enterprises.xlsx",
    "gdp.xlsx",
    "population.xlsx",
    "prefectures.xlsx",
)


def verify(content, record, location):
    digest = sha256(content).hexdigest()
    if len(content) != record["bytes"] or digest != record["sha256"]:
        raise ValueError(
            f"{location} does not match the pinned INSTAT revision "
            f"({record['bytes']} bytes, SHA-256 {record['sha256']})."
        )


def verify_local(path, record):
    with path.open("rb") as stream:
        verify(stream.read(record["bytes"] + 1), record, path)


def hydrate():
    catalog = json.loads((INPUT / "statistics-sources.json").read_text(encoding="utf-8"))
    records = {}
    for source in catalog:
        for record in source.get("files", []):
            name = record.get("file")
            if name in WORKBOOKS:
                if name in records:
                    raise ValueError(f"Duplicate catalog entry for {name}.")
                records[name] = record
    missing_records = set(WORKBOOKS) - records.keys()
    if missing_records:
        raise ValueError(f"Missing workbook catalog entries: {', '.join(sorted(missing_records))}.")

    directory = INPUT / "statistics"
    missing = []
    for name in WORKBOOKS:
        path = directory / name
        if path.exists():
            verify_local(path, records[name])
        else:
            missing.append(name)
    if not missing:
        return 0

    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory, prefix=".workbooks-", suffix=".part") as staging:
        stage = Path(staging)
        for name in missing:
            record = records[name]
            request = Request(record["url"], headers={"User-Agent": "AlvaCiv data builder"})
            with urlopen(request, timeout=60) as response:
                content = response.read(record["bytes"] + 1)
            verify(content, record, record["url"])
            (stage / name).write_bytes(content)

        for name in missing:
            path = directory / name
            try:
                # Publish atomically without replacing a file added by another run.
                path.hardlink_to(stage / name)
            except FileExistsError:
                verify_local(path, records[name])
    return len(missing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        downloaded = hydrate()
    except (OSError, HTTPException, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Verified {len(WORKBOOKS)} INSTAT workbooks ({downloaded} downloaded).")


if __name__ == "__main__":
    main()
