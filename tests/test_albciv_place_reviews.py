import unittest

from pipeline.albania.gazetteer import add_settlement_census
from pipeline.albania.kosovo_statistics import read


class ReviewedPlaceCensusTest(unittest.TestCase):
    def setUp(self):
        self.point = {"id": "osm-371547352", "name": "Livaxhë", "aliases": ["Livađe"], "municipality": "XK-34"}
        self.records = {self.point["id"]: {
            "municipality": "XK-34",
            "name": "Livagjë",
            "residents": 306,
            "statisticalUrl": read("sources.json")["settlements-34"]["url"],
            "identity": {
                "note": "Livađe and Livagjë are bilingual names for the same village.",
                "sources": [
                    {"label": "OSCE, note 27", "url": "https://cdn.osce.org/sites/default/files/f/documents/9/5/86274.pdf#page=9"}
                ],
            },
        }}

    def test_reviewed_identity_finds_the_named_ask_row(self):
        add_settlement_census([self.point], [], self.records)
        result = self.point["settlementPopulation"]
        self.assertEqual((result["name"], result["residents"]), ("Livagjë", 306))
        self.assertEqual(result["identity"], self.records[self.point["id"]]["identity"])

    def test_review_cannot_claim_an_ask_row_used_by_another_place(self):
        direct = {"id": "osm-1", "name": "Livagjë", "municipality": "XK-34"}
        with self.assertRaisesRegex(ValueError, "already used"):
            add_settlement_census([self.point, direct], [], self.records)

    def test_reviewed_reassignment_releases_only_the_stated_previous_observation(self):
        west = {"id": "osm-2380328052", "name": "Vrellë", "municipality": "XK-13"}
        east = {"id": "osm-4057232486", "name": "Vrellë e Gadimës", "municipality": "XK-13"}
        source = read("sources.json")["settlements-13"]["url"]
        evidence = self.records[self.point["id"]]["identity"]
        records = {
            east["id"]: dict(municipality="XK-13", name="Vrellë", residents=110,
                             statisticalUrl=source, identity=evidence),
            west["id"]: dict(municipality="XK-13", name="Vrellë e Goleshit", residents=531,
                             statisticalUrl=source, identity=evidence,
                             displayName="Vrellë e Goleshit",
                             replaces=dict(name="Vrellë", residents=110)),
        }
        add_settlement_census([west, east], [], records)
        self.assertEqual((west["settlementPopulation"]["residents"], east["settlementPopulation"]["residents"]), (531, 110))
        self.assertEqual(west["name"], "Vrellë e Goleshit")
        self.assertIn("Vrellë", west["aliases"])
