"""Optional local scoreboard for the atlas. The map itself needs only a static server."""
from contextlib import closing
from datetime import date, datetime
from functools import lru_cache
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import time
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Tirane")
EPOCH = date(2020, 1, 1)
ROUND_SECONDS = 30


def draw(groups, day):
    index = (day - EPOCH).days
    first, second = ("AL", "XK") if index % 2 == 0 else ("XK", "AL")
    schedule = [(first, "landmark", index // 2), (second, "municipality", index),
                (first, "municipality", index), (second, "region", index), (first, "region", index)]
    return [groups[cc][tier][i % len(groups[cc][tier])] for cc, tier, i in schedule]


def distance(a, b):
    lat, lon = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    chord = math.sin((lat2-lat)/2)**2 + math.cos(lat)*math.cos(lat2)*math.sin((lon2-lon)/2)**2
    return 12742.018 * math.asin(math.sqrt(min(1, chord)))


def record(run, guess=None):
    target = run["places"][len(run["answers"])]
    km = distance(guess, [target["lat"], target["lon"]]) if guess is not None else None
    points = round(1000 * math.exp(-max(0, km - 3)/45)) if km is not None else 0
    run["answers"].append(dict(target=target, guess=guess, km=km, points=points, expired=guess is None))
    run.update(phase="reveal", deadline=None)


def expire_final_rounds(con, day, now):
    """Count unattended final rounds before reading the day's standings."""
    due = con.execute("""SELECT player, game FROM runs WHERE day=? AND finished=0
                         AND json_extract(game, '$.deadline') <= ?
                         AND json_extract(game, '$.phase') = 'locate'
                         AND json_array_length(game, '$.answers') = 4""", (day, now)).fetchall()
    for player, game in due:
        run = json.loads(game)
        record(run)  # Zero points, so the saved total stays unchanged.
        con.execute("UPDATE runs SET finished=1, game=? WHERE day=? AND player=?",
                    (json.dumps(run), day, player))


class Challenge:
    def __init__(self, groups, database, clock=time.time):
        self.groups, self.database, self.clock = groups, Path(database), clock
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as con, con:
            con.execute("CREATE TABLE IF NOT EXISTS puzzles (day TEXT PRIMARY KEY, places TEXT NOT NULL)")
            con.execute("""CREATE TABLE IF NOT EXISTS runs (
                day TEXT, player TEXT, name TEXT, total INTEGER, finished INTEGER, game TEXT,
                PRIMARY KEY(day,player))""")

    def connect(self):
        return sqlite3.connect(self.database, timeout=6)

    def act(self, request):
        token, action = request.get("player"), request.get("action")
        if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{32}", token):
            raise ValueError("Invalid player")
        if action not in ("resume", "start", "guess", "next"):
            raise ValueError("Unknown action")
        now = self.clock()
        day = datetime.fromtimestamp(now, ZONE).date()
        key = (day.isoformat(), sha256(token.encode()).hexdigest())
        con = self.connect()
        try:
            with con:
                con.execute("BEGIN IMMEDIATE")
                row = con.execute("SELECT game FROM runs WHERE day=? AND player=?", key).fetchone()
                run = json.loads(row[0]) if row else None
                if request.get("day", key[0]) != key[0]:
                    action = "resume"
                if run is None and action == "start":
                    raw = request.get("name") or "Explorer"
                    if not isinstance(raw, str):
                        raise ValueError("Invalid name")
                    name = "".join(c for c in raw.strip() if c.isprintable())[:24] or "Explorer"
                    puzzle = con.execute("SELECT places FROM puzzles WHERE day=?", (key[0],)).fetchone()
                    if puzzle is None:
                        places = draw(self.groups, day)
                        con.execute("INSERT INTO puzzles VALUES (?,?)", (key[0], json.dumps(places)))
                    else:
                        places = json.loads(puzzle[0])
                    run = dict(name=name, places=places, answers=[],
                               phase="locate", deadline=now + ROUND_SECONDS)
                if run:
                    answers = run["answers"]
                    if run["phase"] == "locate" and now >= run["deadline"]:
                        record(run)
                    elif action == "guess" and run["phase"] == "locate" and request.get("step") == len(answers)+1:
                        lat, lon = request.get("lat"), request.get("lon")
                        if any(type(v) not in (int, float) for v in (lat, lon)) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                            raise ValueError("Choose a point on the map")
                        record(run, [lat, lon])
                    elif action == "next" and run["phase"] == "reveal" and request.get("step") == len(answers):
                        if len(answers) == len(run["places"]):
                            run["phase"] = "finished"
                        else:
                            run.update(phase="locate", deadline=now + ROUND_SECONDS)
                    total = sum(r["points"] for r in answers)
                    con.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?)",
                                (*key, run["name"], total, int(len(answers) == 5), json.dumps(run)))
                expire_final_rounds(con, key[0], now)
                board = con.execute("""SELECT name, total, RANK() OVER (ORDER BY total DESC)
                                    FROM runs WHERE day=? AND finished=1
                                    ORDER BY total DESC, name COLLATE NOCASE, player LIMIT 10""", (key[0],)).fetchall()
                response = dict(day=key[0], now=round(now*1000), phase="welcome", shared=True,
                                leaders=[dict(name=name, points=score, rank=rank) for name, score, rank in board])
                if run:
                    locating = run["phase"] == "locate"
                    step = len(answers) + int(locating)
                    target = run["places"][step-1]
                    response.update(phase=run["phase"], name=run["name"], step=step, total=total,
                                    deadline=round(run["deadline"]*1000) if locating else None,
                                    target={k:target[k] for k in ("name","kind","country","clue")},
                                    last=answers[-1] if answers and not locating else None)
                    if len(answers) == 5:
                        above = con.execute("SELECT COUNT(*) FROM runs WHERE day=? AND finished=1 AND total>?",
                                            (key[0], total)).fetchone()[0]
                        response.update(rank=above+1, answers=answers)
                return response
        finally:
            con.close()


@lru_cache(maxsize=4)
def service(directory, catalogue_version):
    web = Path(directory)
    groups = json.loads((web / "data/challenge-places.json").read_text(encoding="utf-8"))["groups"]
    default_db = Path(__file__).resolve().parents[1] / "data/local/daily-challenge.sqlite3"
    return Challenge(groups, os.environ.get("ALBCIV_CHALLENGE_DB") or default_db)


class AtlasHandler(SimpleHTTPRequestHandler):
    @property
    def endpoint(self):
        return urlsplit(self.path).path == "/api/challenge"

    def cors(self):
        origin = self.headers.get("Origin", "")
        if origin in ("http://127.0.0.1:8770", "http://localhost:8770"):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def reply(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlsplit(self.path).path == "/challenge-service.json":
            return self.reply({"api": "/api/challenge"})
        return super().do_GET()

    def do_OPTIONS(self):
        if not self.endpoint:
            return self.send_error(404)
        self.send_response(204)
        self.cors()
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        if not self.endpoint:
            return self.send_error(404)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2048 or self.headers.get_content_type() != "application/json":
                raise ValueError("Expected a small JSON request")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("Expected an object")
            catalogue = Path(self.directory) / "data/challenge-places.json"
            self.reply(service(self.directory, catalogue.stat().st_mtime_ns).act(body))
        except (ValueError, UnicodeError) as error:
            self.reply({"error": str(error)}, 400)
