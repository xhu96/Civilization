"""Compare named ASK census rows without using the order of settlements across tables."""
import hashlib
import json
from pathlib import Path

DATA = Path(__file__).parent / "input/kosovo-statistics"
EVIDENCE = DATA / "settlement-checks/comparison.json"


def observations(source, measure, normalize):
    raw = (DATA / source["file"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError(f"ASK extract changed: {source['file']}")
    table = json.loads(raw)
    dims = table["dimension"]
    assert table["id"] == ["Vendbanimi", "Viti", measure]
    assert list(dims["Viti"]["category"]["label"].values()) == ["2024"]
    assert table["size"][1] == 1 and not table.get("status")
    names = dims["Vendbanimi"]["category"]
    fields = dims[measure]["category"]
    width = table["size"][2]
    assert len(table["value"]) == len(names["index"]) * width
    result = {}
    for code, index in names["index"].items():
        if code == "0":  # The municipal aggregate may share a name with the seat.
            assert names["label"][code].strip().isupper()
            continue
        name = normalize(names["label"][code])
        values = {fields["label"][k].strip(): table["value"][index * width + i]
                  for k, i in fields["index"].items()}
        assert name not in result and len(values) == width
        assert all(type(n) is int and n >= 0 for n in values.values())
        if measure == "Grupmosha":
            assert width == 19 and sum(v for k, v in values.items() if k != "Total") == values["Total"]
        result[name] = values
    return result


def reconcile(manifest, normalize):
    """Return decisions keyed by municipality and ASK label, never OSM proximity."""
    audit = json.loads(EVIDENCE.read_text())
    files = audit["extracts"]
    decisions = {}
    for mid, report in audit["tables"].items():
        code = mid[-2:]
        sex_source = manifest["settlements-" + code]
        family_source = files["PopEF" + code]
        by_sex = observations(sex_source, "Gjinia", normalize)
        families = observations(family_source, "Variabla", normalize)
        age = observations(files["PopMosha34"], "Grupmosha", normalize) if code == "34" else None
        labels = {normalize(name) for name in report["rows"]}
        assert len(labels) == len(report["rows"]) and labels == by_sex.keys() == families.keys()
        assert age is None or labels == age.keys()
        assert sum(r["Population"] for r in families.values()) == report["total"]
        assert sum(r["Total"] for r in by_sex.values()) == report["total"]
        for name, (printed, page) in report["rows"].items():
            key = normalize(name)
            original = by_sex[key]["Total"]
            population = families[key]["Population"]
            if age is not None:
                # Graçanicë: the population table, the sum of 18 age bands and report agree.
                assert population == age[key]["Total"] == printed
                if original == population:
                    continue
            else:
                # Zero enumerated is not an estimate of the actual population.
                assert population == original
                if printed != ":":
                    assert population == printed
                    continue
                assert population == families[key]["Households"] == 0
            review = dict(kind="aligned" if age else "enumerated", year=2024, name=name,
                          sexTotal=original, sexUrl=sex_source["url"], householdsUrl=family_source["url"],
                          pdfUrl=audit["report"]["url"] + f"#page={page}")
            if age:
                review["ageUrl"] = files["PopMosha34"]["url"]
            decisions[mid, key] = (population, review)
    return decisions
