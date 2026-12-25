import json
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pipeline.challenge_server import Challenge, draw, distance

ROOT = Path(__file__).resolve().parents[1]


class DailyChallengeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = json.loads((ROOT / "web/data/challenge-places.json").read_text())["groups"]

    def test_rolling_window_contains_600_distinct_places(self):
        for start in (date(2026, 11, 17), date(2027, 1, 1)):
            window = []
            for offset in range(120):
                places = draw(self.groups, start + timedelta(days=offset))
                self.assertEqual(sorted([sum(p["country"] == c for p in places) for c in ("AL", "XK")]), [2, 3])
                window.extend(p["link"] for p in places)
            self.assertEqual(len(set(window)), 600)

    def test_resume_deadline_retries_and_shared_score(self):
        with TemporaryDirectory() as tmp:
            now = [1796300000.0]
            service = Challenge(self.groups, Path(tmp)/"scores.db", lambda: now[0])
            player, other = "1"*32, "2"*32
            call = lambda action, **fields: service.act(dict(action=action, player=player, **fields))
            round_one = call("start", name="Explorer")
            self.assertEqual(round_one["phase"], "locate")
            self.assertNotIn("lon", round_one["target"])
            self.assertEqual(call("resume")["deadline"], round_one["deadline"])
            now[0] += 31
            expired = call("resume")
            self.assertTrue(expired["last"]["expired"])
            self.assertEqual(expired["total"], 0)
            self.assertEqual(call("guess", step=1, lat=42, lon=20)["total"], 0)
            for number in range(2, 6):
                state = call("next", step=number-1)
                self.assertEqual(call("next", step=number-1)["deadline"], state["deadline"])
                point = draw(self.groups, date.fromisoformat(state["day"]))[number-1]
                answer = call("guess", step=number, lat=point["lat"], lon=point["lon"])
                self.assertEqual(answer["last"]["points"], 1000)
                self.assertEqual(call("guess", step=number, lat=0, lon=0)["total"], (number-1)*1000)
            done = call("next", step=5)
            self.assertEqual((done["phase"], done["total"]), ("finished", 4000))
            self.assertEqual(call("start", name="Again")["phase"], "finished")
            self.assertEqual(service.act(dict(action="resume", player=other))["leaders"][0]["name"], "Explorer")
            self.assertAlmostEqual(distance([0, 0], [1, 0]), 111.195, places=3)

    def test_all_players_keep_the_same_puzzle_after_a_catalogue_refresh(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"scores.db"
            now = lambda: 1796300000.0
            first = Challenge(self.groups, db, now).act(dict(action="start", player="1"*32))
            altered = {cc: {k: p[1:]+p[:1] for k,p in groups.items()} for cc,groups in self.groups.items()}
            second = Challenge(altered, db, now).act(dict(action="start", player="2"*32))
            self.assertEqual(first["target"], second["target"])

    def play(self, service, player, name, hits, rounds=5):
        state = service.act(dict(action="start", player=player, name=name))
        places = draw(self.groups, date.fromisoformat(state["day"]))
        for step, point in enumerate(places[:rounds], 1):
            lat, lon = (point["lat"], point["lon"]) if step <= hits else (0, 0)
            service.act(dict(action="guess", player=player, step=step, lat=lat, lon=lon))
            state = service.act(dict(action="next", player=player, step=step))
        return state

    def test_tied_leaders_share_their_personal_rank(self):
        with TemporaryDirectory() as tmp:
            service = Challenge(self.groups, Path(tmp)/"scores.db", lambda: 1796300000.0)
            self.play(service, "1"*32, "Bert", hits=5)
            self.play(service, "2"*32, "adele", hits=5)
            third = self.play(service, "3"*32, "Cara", hits=4)
            self.assertEqual(third["leaders"], [
                dict(name="adele", points=5000, rank=1),
                dict(name="Bert", points=5000, rank=1),
                dict(name="Cara", points=4000, rank=3),
            ])
            self.assertEqual(third["rank"], 3)
            self.assertEqual(service.act(dict(action="resume", player="1"*32))["rank"], 1)

    def test_expired_final_round_counts_before_its_player_returns(self):
        with TemporaryDirectory() as tmp:
            now = 1796300000.0
            db = Path(tmp)/"scores.db"
            service = Challenge(self.groups, db, lambda: now)
            self.play(service, "1"*32, "Bert", hits=4, rounds=4)
            self.play(service, "2"*32, "Cara", hits=3)
            self.play(service, "3"*32, "Dina", hits=3, rounds=3)
            now += 29
            self.assertEqual(service.act(dict(action="resume", player="2"*32))["rank"], 1)
            now += 1
            other = service.act(dict(action="resume", player="2"*32))
            self.assertEqual(other["rank"], 2)
            self.assertEqual([row["name"] for row in other["leaders"]], ["Bert", "Cara"])

            service = Challenge(self.groups, db, lambda: now)
            returned = service.act(dict(action="resume", player="1"*32))
            self.assertEqual((returned["phase"], returned["step"], returned["total"]), ("reveal", 5, 4000))
            self.assertTrue(returned["last"]["expired"])
            self.assertEqual(returned["leaders"], other["leaders"])
            done = service.act(dict(action="next", step=5, player="1"*32))
            self.assertEqual((done["phase"], done["rank"], len(done["answers"])), ("finished", 1, 5))
