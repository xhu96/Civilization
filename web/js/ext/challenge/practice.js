// Static hosting and offline scorekeeping. The optional shared board validates its own clock and guesses.
const memory = new Map();
const unsaved = new Set();
export const store = {
  get(key) {
    // A full browser store can still return an earlier round after a failed write.
    if (unsaved.has(key)) return memory.get(key);
    try { return localStorage.getItem(key) ?? memory.get(key); } catch { return memory.get(key); }
  },
  set(key, value) {
    memory.set(key, value);
    try {
      localStorage.setItem(key, value);
      unsaved.delete(key);
    } catch { unsaved.add(key); }
  },
};

export function playerKey() {
  const key = "albciv.challenge.player";
  let id = store.get(key);
  if (!/^[0-9a-f]{32}$/.test(id || "")) {
    id = Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, "0")).join("");
    store.set(key, id);
  }
  return id;
}

function loadRun(key, day) {
  let run;
  try { run = JSON.parse(store.get(key)); } catch { /* no valid local game */ }
  if (run?.day !== day) run = null;
  if (!unsaved.has(key)) return run;

  // A second tab may have advanced while writes here were failing. After a
  // reveal, advancing to the next pin or the recap also counts as progress.
  const progress = game => 2 * game.answers.length + Number(game.phase !== "reveal");
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved?.day === day && (!run || progress(saved) >= progress(run))) return saved;
  } catch { /* storage is still unavailable */ }
  return run;
}

export function practice(groups, action, fields = {}) {
  const now = Date.now();
  const day = new Intl.DateTimeFormat("sv-SE", {timeZone: "Europe/Tirane", dateStyle: "short"}).format(now);
  const key = "albciv.challenge.practice";
  let run = loadRun(key, day);
  if (fields.day && fields.day !== day) action = "resume";
  if (!run && action === "start") {
    const index = Math.floor((Date.parse(day + "T00:00:00Z") - Date.UTC(2020, 0, 1)) / 86400000);
    const [first, second] = index % 2 === 0 ? ["AL", "XK"] : ["XK", "AL"];
    const pick = (cc, tier, n) => groups[cc][tier][n % groups[cc][tier].length];
    const places = [pick(first, "landmark", Math.floor(index / 2)), pick(second, "municipality", index),
      pick(first, "municipality", index), pick(second, "region", index), pick(first, "region", index)];
    run = {day, places, answers: [], phase: "locate", deadline: now + 30000};
  }
  const state = {day, now, phase: "welcome", leaders: [], shared: false};
  if (!run) return state;
  const answers = run.answers;
  if (run.phase === "locate" && (now >= run.deadline || (action === "guess" && fields.step === answers.length+1))) {
    const target = run.places[answers.length];
    const expired = now >= run.deadline;
    const guess = expired ? null : [fields.lat, fields.lon];
    const km = guess && distance(guess, target);
    const points = expired ? 0 : Math.round(1000 * Math.exp(-Math.max(0, km-3)/45));
    answers.push({target, expired, guess, km, points});
    run.phase = "reveal";
    run.deadline = null;
  } else if (run.phase === "reveal" && action === "next" && fields.step === answers.length) {
    run.phase = answers.length === 5 ? "finished" : "locate";
    if (run.phase === "locate") run.deadline = now + 30000;
  }
  store.set(key, JSON.stringify(run));
  const step = answers.length + Number(run.phase === "locate");
  return {...state, phase: run.phase, step, target: run.places[step-1], deadline: run.deadline,
    total: answers.reduce((sum, item) => sum + item.points, 0), answers,
    last: run.phase !== "locate" ? answers.at(-1) : null};
}

function distance([lat, lon], target) {
  const rad = d => d * Math.PI / 180;
  const chord = Math.sin(rad(target.lat-lat)/2)**2 +
    Math.cos(rad(lat)) * Math.cos(rad(target.lat)) * Math.sin(rad(target.lon-lon)/2)**2;
  return 12742.018 * Math.asin(Math.sqrt(Math.min(1, chord)));
}
