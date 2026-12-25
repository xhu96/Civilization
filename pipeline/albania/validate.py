"""Check cross-file contracts and Albanian reporting geographies using only Python."""
from collections import Counter
import json
from pathlib import Path

from . import crop_yearbook, household_economy as pay, kosovo_statistics as xk, route_freight, route_passengers, settlement_history
from .extract_reports import key
from .gazetteer import reviewed_places
from .output import OUTPUT as DATA

INPUT = Path(__file__).parent / "input"


def check():
    files = {p.stem: json.loads(p.read_bytes()) for p in DATA.glob("*.json")}
    w, regions, cities = (files[k] for k in ("world", "states", "cities"))
    grid = w["grid"]
    n = grid["rows"] * grid["cols"]
    assert all(len(w[k]) == n for k in ("owner", "county", "water", "cover", "elev", "relief", "elev_max"))
    assert all(len(a) == n for a in w["pct"].values())
    profiles = files["nation"]["countries"]
    divisions = {"AL": (12, 61), "XK": (7, 38)}
    assert set(profiles) == set(divisions)
    assert len(regions) == len(w["states"]) == 19
    assert len(w["counties"]) == 99
    assert [r["fips"] for r in regions] == [r["fips"] for r in w["states"]]
    owners, municipalities = set(w["owner"]), set(w["county"])
    assert owners == set(range(-2, len(regions))) and municipalities == set(range(-1, len(w["counties"])))
    assert all((o >= 0) == (m >= 0) for o, m in zip(w["owner"], w["county"]))
    seats = [c for c in cities if c["isMunicipalSeat"]]
    assert {s["municipality_id"] for s in seats} == {m["geoid"] for m in w["counties"]}
    for code, (nregions, nseats) in divisions.items():
        region_rows = [r for r in regions if r["country"] == code]
        municipal_rows = [s for s in seats if s["country"] == code]
        assert len(region_rows) == nregions and len(municipal_rows) == nseats
        national = profiles[code]["population"]
        assert sum(s["municipal_population"] for s in municipal_rows) == national
        assert sum(r["population"] for r in region_rows) == national
    assert profiles["AL"]["population"] == 2402113
    assert profiles["XK"]["population"] == 1602515
    assert len(set(c["id"] for c in cities)) == len(cities)
    assert all(w["owner"][c["cell"]] >= 0 and c["cell"] in c["footprint"] for c in cities)
    assert all(c["gdp"] is None and c["yields"]["gold"] is None for c in cities)
    assert all(c["population"] is None or c["populationSourceUrl"] for c in cities)
    missing_population_notes = xk.read("missing-population-notes.json")
    cities_with_notes = [c for c in cities if "missingPopulationNote" in c]
    assert {c["id"]: c["missingPopulationNote"] for c in cities_with_notes} == {
        f"osm-{node}": note for node, note in missing_population_notes.items()
    }
    for c in cities_with_notes:
        assert c["country"] == "XK" and c["population"] is None and c["ranks"]["population"] is None
        note = c["missingPopulationNote"]
        assert note["text"] and note["sources"]
        assert all(s["label"] and s["url"].startswith("https://") for s in note["sources"])
    crosswalk = {c["id"]: c for c in cities if c.get("populationCensusName")}
    assert {k: c["population"] for k, c in crosswalk.items()} == {
        "osm-1907509126": 0, "osm-2380337836": 1779, "osm-2401263433": 290,
        "osm-4057251933": 1096, "osm-4704330387": 0, "osm-4990273444": 0,
        "osm-5001699866": 112, "osm-5022712316": 0,
        "osm-4539408294": 31,
    }
    assert all(c["populationMatchUrl"].startswith("https:") for c in crosswalk.values())
    tuxhec = crosswalk["osm-4539408294"]
    assert (tuxhec["lat"], tuxhec["lon"]) == (42.688191, 21.556679)
    assert tuxhec["sourceUrl"].endswith("/5022684000")
    assert all(c["id"] != "osm-5022684000" for c in cities)
    assert sum(c["country"] == "XK" and c["population"] is not None for c in cities) == 123
    assert all(sum(s["age"].values()) == s["municipal_population"] for s in seats)
    source_ids = {s["id"] for s in files["sources"]}
    assert len(source_ids) == len(files["sources"])
    gazetteer = files["gazetteer"]
    place_ids = {r["id"] for r in gazetteer["places"]}
    county_ids = {m["geoid"] for m in w["counties"]}
    assert len(place_ids) == len(gazetteer["places"]) == 4577
    assert set(gazetteer["redirects"]).isdisjoint(place_ids) and set(gazetteer["redirects"].values()) <= place_ids
    assert {r["city"] for r in gazetteer["places"] if "city" in r} == {
        c["id"] for c in cities if c["sourceUrl"].startswith("https://www.openstreetmap.org/node/")
    }
    assert all(r["municipality"] in county_ids and "population" not in r for r in gazetteer["places"])
    albanian_review = settlement_history.read()
    if "cases2023" in albanian_review:
        audit = albanian_review["cases2023"]
        ids = {c["id"] for c in cities if c["country"] == "AL" and c["population"] is None}
        assert len(audit) == len(ids) == 197 and {r["id"] for r in audit} == ids
        assert all(r["settlementPopulation2023"] is None and r["unitEvidence"]["source"] for r in audit)
    historical = {}
    history_records = [
        (point, point["municipality"]) for point in gazetteer["places"] if "populationHistory" in point
    ] + [(city, city["municipality_id"]) for city in cities if "populationHistory" in city]
    for location, municipality in history_records:
        assert not municipality.startswith("XK-") and location["id"] not in historical
        history = location["populationHistory"]
        assert history == settlement_history.for_place(albanian_review["approved"], location["id"], municipality)
        assert all(entry["source"] in source_ids for entry in history)
        historical[location["id"]] = history
    assert set(historical) == {key for key, record in albanian_review["approved"].items() if record["history"]}
    settlements = gazetteer["settlementCensus"]
    assert settlements["year"] == 2024 and settlements["source"] in source_ids
    ask_manifest = xk.read("sources.json")
    ask_tables = {f"XK-{code:02}": ask_manifest[f"settlements-{code:02}"] for code in range(1, 39)}
    assert settlements["tables"] == {mid: table["url"] for mid, table in ask_tables.items()}
    ask_rows = {mid: xk.settlement_table(table)[0] for mid, table in ask_tables.items()}
    reviewed = reviewed_places()
    if reviewed:
        review_file = INPUT / "kosovo-statistics/settlement-review.json"
        cases = json.loads(review_file.read_text())["cases"]
        assert len(cases) == len({r["id"] for r in cases}) == 236
        initial = json.loads(review_file.read_text())["approved"]
        assert sum(r["result"] == "accepted" for r in cases) == sum("replaces" not in r for r in initial.values())
        assert reviewed.keys() - initial.keys() == {"osm-2380337821", "osm-5438339900"}
    additional = {}
    used = set()
    for c in cities:
        if c["populationSource"] == "ask_settlements":
            mid = c["municipality_id"]
            row = next(k for k in xk.settlement_names(c) if k in ask_rows[mid] and ask_rows[mid][k][1] is not None)
            assert (mid, row) not in used and c["population"] == ask_rows[mid][row][1]
            assert c.get("populationReview") == xk.population_review(mid, row)
            used.add((mid, row))
    for place in gazetteer["places"]:
        if "settlementPopulation" not in place:
            continue
        mid, obs = place["municipality"], place["settlementPopulation"]
        row_key = xk.normalize(obs["name"])
        assert mid in ask_rows and "city" not in place and (mid, row_key) not in used
        if review := reviewed.get(place["id"]):
            assert (mid, obs["name"], obs["residents"]) == (review["municipality"], review["name"], review["residents"])
            assert obs["identity"] == review["identity"]
            assert review["identity"]["note"] and review["identity"]["sources"]
            assert all(link["label"] and link["url"].startswith("https://") for link in review["identity"]["sources"])
        else:
            assert row_key in xk.settlement_names(place)
            assert "identity" not in obs
        assert (obs["name"], obs["residents"]) == ask_rows[mid][row_key]
        assert place.get("populationReview") == xk.population_review(mid, row_key)
        assert type(obs["residents"]) is int and obs["residents"] >= 0
        used.add((mid, row_key))
        additional[place["id"]] = (mid, obs["name"], obs["residents"])
    expected_extra = sum("replaces" not in r for r in reviewed.values())
    extra_zeros = sum((r["residents"] == 0) - (r.get("replaces", {}).get("residents") == 0)
                      for r in reviewed.values())
    assert set(reviewed) <= set(additional)
    assert len(used) == 1283 + expected_extra
    assert len(additional) == 1160 + expected_extra and sum(r[2] == 0 for r in additional.values()) == 104 + extra_zeros
    assert additional["osm-2401263785"] == ("XK-26", "Lubishtë", 1056)
    assert additional["osm-2023657696"] == ("XK-19", "Nëntë Jugoviq", 3126)
    assert additional["osm-2521538646"] == ("XK-17", "Gllogjan", 296)
    assert additional["osm-4066925080"] == ("XK-01", "Gllogjan", 761)
    assert additional["osm-5438339900"] == ("XK-34", "Çagllavicë", 1243)
    assert additional["osm-5438334874"] == ("XK-19", "Çagllavicë", 8487)
    assert additional["osm-2380337821"] == ("XK-34", "Llapllasellë", 1387)
    assert Counter(p["populationReview"]["kind"] for p in cities + gazetteer["places"]
                   if "populationReview" in p) == {"aligned": 5, "enumerated": 78}
    assert additional["osm-3929405289"] == ("XK-12", "Qirkoviq", 0)
    if "osm-371547352" in reviewed:
        assert additional["osm-371547352"] == ("XK-34", "Livagjë", 306)
    concordance = files["admin-2027"]
    assert concordance["geography"] == "annex-assignments"
    assert (concordance["censusYear"], concordance["electionYear"]) == (2023, 2027)
    previous = [m for r in concordance["regions"] for m in r["previous"]]
    assert {m["id"] for m in previous} == {m["geoid"] for m in w["counties"] if m["country"] == "AL"}
    assert len(previous) == 61 and sum(len(r["successors"]) for r in concordance["regions"]) == 46
    assert {(m["name"], t["settlement"], t["toMunicipality"]) for m in previous for t in m["transfers"]} == {
        ("Krujë", "Rinas", "Tiranë"), ("Vorë", "Domje", "Tiranë")
    }
    labour = profiles["XK"]["labour"]
    assert (labour["working_age"], labour["labour_force"], labour["employed"], labour["unemployed"]) == (
        1063687, 514791, 443364, 71427,
    )
    labour_by_municipality = {c["id"]: c["municipalLabour"] for c in seats if c["country"] == "XK"}
    assert len(labour_by_municipality) == 38
    assert all(("municipalLabour" in c) == (c["country"] == "XK" and c["isMunicipalSeat"]) for c in cities)
    assert all(c["employed"] is None and c["unemployment"] is None for c in cities)
    counts = ("working_age", "labour_force", "employed", "unemployed", "inactive")
    assert all(sum(r[k] for r in labour_by_municipality.values()) == labour[k] for k in counts)
    for row in (labour, *labour_by_municipality.values()):
        assert row["employed"] + row["unemployed"] == row["labour_force"]
        assert row["labour_force"] + row["inactive"] == row["working_age"]
        assert len(row["by_industry"]) == 22 and sum(row["by_industry"].values()) == row["employed"]
        assert len(row["by_occupation"]) == 10 and sum(row["by_occupation"].values()) == row["employed"]
        assert len(row["by_workplace"]) == 4 and sum(row["by_workplace"].values()) == row["employed"]
    county = files["counties"]
    internet = json.loads((INPUT / "statistics/household-internet.json").read_text())["municipalities"]
    assert set(internet) == county_ids
    columns = {column: i for i, column in enumerate(county["columns"])}
    by_id = {r[columns["geoid"]]: r for r in county["rows"]}
    for mid, obs in internet.items():
        row = by_id[mid]
        assert row[columns["connected_households"]] == obs["connected"]
        assert row[columns["internet_households"]] == obs["households"]
        assert row[columns["household_internet"]] == obs["connected"] / obs["households"]
    assert (sum(obs["connected"] for mid, obs in internet.items() if mid.startswith("XK-")),
            sum(obs["households"] for mid, obs in internet.items() if mid.startswith("XK-"))) == (355848, 366595)
    assert profiles["XK"]["yields"]["production"] == 12837
    county_columns = {key: county["columns"].index(key) for key in (*counts, "employment_rate", "unemployment", "participation")}
    for row in county["rows"]:
        recorded = labour_by_municipality.get(row[0], {})
        assert all(row[i] == recorded.get(key) for key, i in county_columns.items())
    al_crops = crop_yearbook.read()["municipalities"]
    ask_land = xk.agricultural_land()
    assert profiles["XK"]["agriculture"] == ask_land[0]
    assert profiles["XK"]["agriculture"]["agricultural_land"] == 372409.62
    assert all(("municipalAgriculture" in c) == c["isMunicipalSeat"] for c in cities)
    agriculture = {c["id"]: c["municipalAgriculture"] for c in seats}
    for c in seats:
        albania = c["country"] == "AL"
        ref = al_crops[key(c["municipality"])] if albania else ask_land[int(c["id"].split("-")[1])]
        assert agriculture[c["id"]] == ref
        assert c["yields"]["food"] == ref.get("cereals")
    assert all(c["yields"]["food"] is None for c in cities if not c["isMunicipalSeat"])
    paid = pay.read()
    wages = paid["municipal"] | paid["declared"]
    assert len(paid["municipal"]) == 61 and len(paid["declared"]) == 38
    assert all(c["median_income"] is None and c["median_rent"] is None for c in cities)
    assert {c["id"] for c in cities if c.get("municipalWage")} == wages.keys()
    assert {c["id"]: c["referenceRent"]["values"] for c in cities if c.get("referenceRent")} == {
        "50": [112850, 90300, 59850, None, 206050], "XK-19": [740, 520, 370, 1050, 1500],
    }
    assert paid["municipal"]["50"]["value"] == 89133 and paid["qarks"]["tirane"]["value"] == 86575
    assert paid["declared"]["XK-19"] == {"value": 871.26, "observed": 2639397, "total": 2639814}
    for c in seats:
        wage = c["municipalWage"]
        assert wage["value"] == wages[c["id"]]["value"] and wage["source"] in source_ids
        assert wage["currency"] == ("EUR" if c["country"] == "XK" else "ALL")
    for region in regions:
        expected = paid["qarks"].get(key(region["name"])) if region["country"] == "AL" else None
        assert region.get("gross_wage") == (expected["value"] if expected else None)
    assert not any(s["country"] == "XK" and s["yields"]["food"] is not None for s in regions)
    for row in county["rows"]:
        for field in (*crop_yearbook.CROPS, "agricultural_land", "households_with_land_share"):
            assert row[county["columns"].index(field)] == agriculture[row[0]].get(field)
        for field, dataset in (("gross_wage", "municipal"), ("declared_wage", "declared")):
            assert row[county["columns"].index(field)] == paid[dataset].get(row[0], {}).get("value")
    historical = next(c for c in cities if c["id"] == "osm-5331892213")
    assert historical["population"] is None and historical["ranks"]["population"] is None
    assert historical["historicalPopulation"]["year"] == 1981 and historical["historicalPopulation"]["residents"] == 53
    assert historical["historicalPopulation"]["source"] in source_ids
    for y in files["nation"]["yields"]:
        assert y["source"] in source_ids and y["description"] and y["unit"]
    for code, descs in files["nation"]["countryYields"].items():
        for desc in descs:
            if profiles[code]["yields"].get(desc["key"]) is not None:
                assert desc["source"] in source_ids
    for lens in files["lenses"]["lenses"]:
        assert all(src in source_ids for src in lens.get("sourceByCountry", {}).values() if src)
        assert all(src in source_ids for src in lens.get("relatedSources", []))
        assert len(lens["values"]) == n and lens["source"] in source_ids, lens["id"]
        assert all(value is None for owner, value in zip(w["owner"], lens["values"]) if owner < 0), lens["id"]
        assert lens["domain"][1] > lens["domain"][0]
        if lens["id"] in ("employment_rate", "unemployment"):
            assert lens["country"] == "XK"
            for i, c in enumerate(w["county"]):
                row = labour_by_municipality.get(w["counties"][c]["geoid"]) if c >= 0 else None
                assert lens["values"][i] == (round(row[lens["id"]], 5) if row else None)
        if lens["id"] in ("cereals", "agricultural_land"):
            metric = lens["id"]
            assert lens["country"] == ("AL" if metric == "cereals" else "XK")
            for c, value in zip(w["county"], lens["values"]):
                expected_value = agriculture[w["counties"][c]["geoid"]].get(metric) if c >= 0 else None
                assert value == expected_value
        if lens["id"] in ("gross_wage", "declared_wage"):
            series = paid["municipal" if lens["id"] == "gross_wage" else "declared"]
            for c, value in zip(w["county"], lens["values"]):
                record = series.get(w["counties"][c]["geoid"]) if c >= 0 else None
                assert value == (record["value"] if record else None)
    accounts = files["lenses"]["askRegionalGDP"]
    assert accounts["source"] in source_ids and accounts["years"] == [2018, 2019, 2020, 2021]
    gdp_regions = {r["stateIndex"]: r for r in accounts["regions"]}
    assert len(gdp_regions) == 7 and all(len(r["gdp"]) == 4 for r in gdp_regions.values())
    mapping = accounts["regionByCounty"]
    assert len(mapping) == len(w["counties"])
    assert all((v in gdp_regions) if m["geoid"].startswith("XK-") else v is None for m, v in zip(w["counties"], mapping))
    remapped = {
        w["counties"][m]["geoid"] for s, m in zip(w["owner"], w["county"])
        if m >= 0 and mapping[m] is not None and s != mapping[m]
    }
    assert remapped == {"XK-01", "XK-14", "XK-30"}
    assert all(r["gdp"] is None for r in regions if r["country"] == "XK")
    types = {t["id"] for t in files["resources"]["types"]}
    for r in files["resources"]["items"]:
        assert r["type"] in types and 0 <= r["cell"] < n and r["url"].startswith("https:")
    for s in files["wonders"]["wonders"]:
        assert 0 <= s["cell"] < n and s["source"] in source_ids
    points = [s for s in files["wonders"]["wonders"] if s.get("representation") == "reference-point"]
    assert {s["metrics"]["unesco"] for s in points} == {"99quater-002", "1133quinquies-012", "1133quinquies-013"}
    assert all(s["cells"] == [s["cell"]] and s["country"] == "AL" for s in points)
    zones = {z["id"]: z for z in files["trade"]["zones"]}
    routes = files["trade"]["routes"]
    assert len(zones) == len(files["trade"]["zones"])
    assert len({(r["kind"], frozenset((r["a"], r["b"]))) for r in routes}) == len(routes)
    expected = {
        pair: (f"eurostat_{dataset}", series["url"], obs)
        for dataset, series in route_freight.snapshot().items()
        for pair, obs in series["observations"].items()
    }
    passenger_snapshot = route_passengers.snapshot()
    expected_passengers = {
        pair: (cc, table["url"], obs["passengers"])
        for cc, table in passenger_snapshot["reports"].items()
        for pair, obs in table["observations"].items()
    }
    assert set(passenger_snapshot["reports"]) == set(route_passengers.REPORTERS)
    assert Counter(pair.split("_")[3] for pair in expected_passengers) == {"LATI": 52, "BKPR": 18}
    assert expected_passengers["EL_LGAV_AL_LATI"][2] == 311036
    assert expected_passengers["TR_LTFJ_XK_BKPR"][2] == 244860
    assert Counter(r["a"] for r in routes if r["kind"] == "passengers") == {"LATI": 52, "BKPR": 17}
    services = 0
    for r in routes:
        a, b = r["a"], r["b"]
        assert a != b and a in zones and b in zones and r["source"] in source_ids
        assert r["value_musd"] is None and r["tmiles_m"] is None
        if r["kind"] == "service":
            services += 1
            assert r["tons_k"] is None and "measurement" not in r
            continue
        assert r["kind"] in {"freight", "passengers"} and r["top_mode"] == "air"
        assert zones[a]["kind"] == zones[b]["kind"] == "airport"
        m = r["measurement"]
        assert m["scope"] == "airport-pair"
        if r["kind"] == "passengers":
            assert r["tons_k"] is None and m["unit"] == "passengers"
            if "reports" in m:
                assert (a, b, m["passengers"]) == ("BKPR", "LFSB", None)
                assert {o["reporting_country"]: o["passengers"] for o in m["reports"]} == {"CH": 468333, "FR": 200039}
            for obs in m.get("reports", [m]):
                cc, url, passengers = expected_passengers.pop(obs["series"])
                reporter, partner, country, local = obs["series"].split("_")
                assert (a, b, r["country"], obs["reporting_country"]) == (local, partner, country, reporter)
                assert (obs["source"], obs["data_url"]) == (f"eurostat_passengers_{cc}", url + "&airp_pr=" + obs["series"])
                assert obs["source"] in source_ids
                assert (obs["year"], obs["passengers"]) == (passenger_snapshot["year"], passengers)
            continue
        assert r["kind"] == "freight"
        assert m["series"] == f"{zones[b]['country']}_{b}_{zones[a]['country']}_{a}"
        source, data_url, obs = expected.pop(m["series"])
        assert (r["source"], m["data_url"], m["year"]) == (source, data_url, obs["year"])
        assert m["tonnes"] == obs["FRM_LD_NLD"] and r["tons_k"] == m["tonnes"] / 1000 >= 0
        assert m["ab_tonnes"] == obs["FRM_NLD"] and m["ba_tonnes"] == obs["FRM_LD"]
    assert services == 7 and not expected and not expected_passengers
    train, = files["trade"]["line_passengers"]
    assert (train["scope"], train["year"], train["passengers"], train["unit"]) == ("rail-line", 2025, 88036, "passengers")
    assert "a" not in train and "b" not in train and train["source"] in source_ids
    tia = next(r for r in files["infrastructure"]["airports"] if r["id"] == "TIA")
    assert (tia["year"], tia["passengers_total"]) == (2025, 11640044) and tia["source"] in source_ids
    freight = files["trade"]["freight"]
    assert {(r["scope"], r["year"]): r["tonnes"] for r in freight} == {
        ("country-pair", 2025): 1021084, ("operator", 2024): 1984.66, ("operator", 2025): 0,
    }
    assert all(r["source"] in source_ids and "a" not in r and "b" not in r for r in freight)
    density = files["density-history"]
    assert "jrc_ghs_pop" in source_ids
    assert density["years"] == list(range(1975, 2021, 5)) and len(density["frames"]) == 10
    assert density["cells"] == [i for i, owner in enumerate(w["owner"]) if owner >= 0]
    assert all(len(frame) == len(density["cells"]) and all(v is not None and v >= 0 for v in frame)
               for frame in density["frames"])
    assert density["frames"][0] != density["frames"][-1]
    challenge = files["challenge-places"]["groups"]
    assert set(challenge) == {"AL", "XK"}
    links = set()
    targets = ({"city=" + c["id"] for c in cities} | {"place=" + i for i in place_ids}
               | {"site=wonder:" + p["id"] for p in files["wonders"]["wonders"]})
    for cc, tiers in challenge.items():
        for tier, minimum in (("landmark", 60), ("municipality", 120), ("region", 120)):
            assert len(tiers[tier]) >= minimum
            for p in tiers[tier]:
                assert p["country"] == cc and p["link"] in targets and p["link"] not in links
                assert p["url"].startswith("https://") and 39 < p["lat"] < 44 and 18 < p["lon"] < 22
                links.add(p["link"])
    lens_count = len(files["lenses"]["lenses"]) + 2  # ASK GDP and JRC density each expose a year selector.
    print(f"{n:,} hexes · Albania (12 regions, 61 municipalities) · Kosovo (7 districts, 38 municipalities) · {len(cities)} settlements · {lens_count} lenses")
    print("Economic sites:", dict(Counter(r["type"] for r in files["resources"]["items"])))
    print(f"{len(source_ids)} sources · geographic, census and cross-file checks passed")


if __name__ == "__main__":
    check()
