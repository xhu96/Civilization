"""Extract the aggregate occupation and workplace tables from ASK's pinned 2024 census report."""

import argparse
from hashlib import sha256
import json
import re
import subprocess
from urllib.request import urlopen

from .kosovo_statistics import DATA, normalize, read

URL = "https://askapi.rks-gov.net/Custom/cbf4dd9d-388b-4995-a05c-fc186921ad6e.pdf"
SHA256 = "b12fd5fe5188fd90a48b3bff499fe4752c66fff92058ac50c7697f7941f2ec2a"
OCCUPATIONS = {
    "Gjithsej": "Total",
    "Menaxherët": "Managers",
    "Profesionistët": "Professionals",
    "Teknikët dhe Bashkëpunëtorët profesionalë": "Technicians and associate professionals",
    "Punëtorë zyrash dhe asistentë": "Clerical support workers",
    "Punëtorët për shërbime dhe shitje": "Service and sales workers",
    "Punëtorët e aftësuar në bujqësi, pylltari dhe peshkatari": "Skilled agricultural, forestry and fishery workers",
    "Punonjësit e zejes dhe profesioneve të ngjashme": "Craft and related trades workers",
    "Operatorët dhe instaluesit në fabrika dhe makina": "Plant and machine operators and assemblers",
    "Profesionet elementare": "Elementary occupations",
    "Panjohura": "Unknown occupation",
}
WORKPLACES = ["Regular workplace", "Mainly at home", "No regular workplace", "Unknown workplace"]


def municipal_key(name):
    key = normalize(name)
    return {"kosova": "kosove", "gllogoc": "gllogovc", "mitrovicaeveriut": "mitrovicaveriore"}.get(key, key)


def number(value):
    return int(value.replace(" ", ""))


def occupation_rows(pages):
    labels = "|".join(re.escape(label) for label in OCCUPATIONS)
    pattern = re.compile(rf"^\s*(.*?)\s*({labels})\s+Gjithsej\s+([0-9]+(?: [0-9]{{3}})*)(?:\s{{2,}}|$)")
    rows, wrapped = {}, ""
    for page_number, page in pages:
        for line in page.splitlines():
            if line.strip() == "Mitrovica Veriore":
                wrapped = line.strip()  # This long place name is on the preceding line in the PDF.
            match = pattern.match(line)
            if match:
                name, label, count = match.groups()
                municipal = rows.setdefault(municipal_key(name.strip() or wrapped), {})
                value = number(count)
                assert label not in municipal or municipal[label][0] == value
                municipal[label] = (value, page_number)
    return rows


def extract(pdf):
    assert sha256(pdf).hexdigest() == SHA256, "Unexpected version of the ASK labour report"
    text = subprocess.run(["pdftotext", "-q", "-layout", "-", "-"], input=pdf, capture_output=True, check=True)
    pages = text.stdout.decode().split("\f")
    assert pages[172].startswith("Tab.12:") and pages[182].startswith("Tab.13:") and pages[192].startswith("Tab.14:")
    occupations = occupation_rows(enumerate(pages[182:192], 183))
    # The Deçan managers row is omitted from table 13 and printed in table 12.
    fallback = occupation_rows(enumerate(pages[172:173], 173))
    occupations["decan"]["Menaxherët"] = fallback["decan"]["Menaxherët"]
    workplaces = {}
    for line in pages[192].splitlines():
        fields = re.split(r"\s{2,}", line.strip())
        if len(fields) == 7 and fields[1] == "15-64":
            name, _, total, *counts = fields
            assert number(total) == sum(map(number, counts))
            workplaces[municipal_key(name)] = list(map(number, counts))
    places = read("labour_status.json")["dimension"]["Komuna"]["category"]["label"]
    municipal_codes = {municipal_key(name): code for code, name in places.items()}
    assert set(occupations) == set(workplaces) == set(municipal_codes)
    return {
        "url": URL,
        "sha256": SHA256,
        "occupations": list(OCCUPATIONS.values())[1:],
        "workplaces": WORKPLACES,
        "rows": {
            code: {
                "occupations": [occupations[k][label][0] for label in list(OCCUPATIONS)[1:]],
                "occupationPage": occupations[k]["Gjithsej"][1],
                "workplaces": workplaces[k],
            }
            for k, code in municipal_codes.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=argparse.FileType("rb"), help="Use a local copy of the pinned source")
    args = parser.parse_args()
    with (args.pdf or urlopen(URL, timeout=40)) as pdf:
        result = extract(pdf.read())
    (DATA / "labour_report.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
