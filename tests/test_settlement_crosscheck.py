import json
import unittest
from collections import Counter
from pathlib import Path

from pipeline.albania import kosovo_statistics as ask

DATA = Path(__file__).resolve().parents[1] / "web/data"


class SettlementCrosscheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cities = json.loads((DATA / "cities.json").read_text())
        cls.places = json.loads((DATA / "gazetteer.json").read_text())["places"]
        cls.rows = {row["id"]: row for row in cls.cities + cls.places if not row.get("city")}

    def test_five_values_by_name_not_position(self):
        for place, value, original in [
            ("osm-5438339900", 1243, 1387), ("osm-2380337821", 1387, 1779),
            ("osm-2380337836", 1779, 469), ("osm-2333692400", 469, 560),
            ("osm-3637158121", 560, 1243),
        ]:
            with self.subTest(place=place):
                row = self.rows[place]
                self.assertEqual(row.get("population", row.get("settlementPopulation", {}).get("residents")), value)
                review = row["populationReview"]
                self.assertEqual((review["kind"], review["sexTotal"]), ("aligned", original))
                self.assertTrue(review["pdfUrl"].endswith("#page=46"))
                self.assertTrue(review["ageUrl"].endswith("/PopMosha34.px/"))
                self.assertTrue(review["householdsUrl"].endswith("/PopEF34.px/"))
        self.assertEqual(self.rows["osm-5438334874"]["settlementPopulation"]["residents"], 8487)
        self.assertNotIn("populationReview", self.rows["osm-5438334874"])
        self.assertIn("/PopEF34.px/", self.rows["osm-2380337836"]["populationSourceUrl"])
        self.assertEqual(self.rows["osm-371547352"]["settlementPopulation"]["residents"], 306)

    def test_enumeration_is_not_an_estimate(self):
        reviewed = [r for r in self.rows.values() if r.get("populationReview", {}).get("kind") == "enumerated"]
        self.assertEqual(len(reviewed), 78)
        self.assertEqual(sum("population" in r for r in reviewed), 7)
        self.assertEqual(Counter(r.get("municipality_id", r["municipality"]) for r in reviewed),
                         {"XK-12": 17, "XK-28": 44, "XK-29": 17})
        for row in reviewed:
            review = row["populationReview"]
            self.assertEqual(review["sexTotal"], 0)
            self.assertEqual(row.get("population", row.get("settlementPopulation", {}).get("residents")), 0)
            self.assertNotIn("ageUrl", review)
        self.assertNotIn("populationReview", self.rows["osm-4715046379"])
        self.assertEqual(self.rows["osm-4715046379"]["settlementPopulation"]["residents"], 0)

    def test_community_total_is_unchanged(self):
        table, total = ask.settlement_table(ask.read("sources.json")["settlements-34"])
        self.assertEqual((len(table), total, sum(r[1] for r in table.values())), (17, 18486, 18486))
        self.assertEqual(table[ask.normalize("Çagllavicë")][1], 1243)
