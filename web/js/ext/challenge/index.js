import { esc } from "../../format.js";
import { playerKey, practice, store } from "./practice.js";

const countries = {AL: "Albania", XK: "Kosovo"};
const countryName = record => countries[record.country] || record.country;
const count = value => Number(value).toLocaleString("en-GB");
const dateFormat = new Intl.DateTimeFormat("en-GB", {dateStyle:"long", timeZone:"UTC"});
const sourceLinks = p => `<a href="#country=${p.country}&amp;${esc(p.link)}" target="_blank" rel="noopener">Explore in atlas</a>
  <a href="${esc(p.url)}" target="_blank" rel="noopener">Data source ↗</a>`;

function geography(record, reveal = false) {
  const regionType = record.country === "AL" ? "County" : "District";
  // Keep each round's existing clue scope, including puzzles already stored for the day.
  const parts = reveal ? [
    record.municipality && `${record.municipality} Municipality`,
    record.region && `${record.region} ${regionType}`,
  ] : [record.clue?.replace(/^(municipality|qark|county|district) of (.+)$/i, "$2 $1")
    .replace(/ municipality$/i, " Municipality")
    .replace(/ (?:qark|county|district)$/i, ` ${regionType}`)];
  return `<p class="ch-context" data-i18n-country="${esc(record.country)}">${[...parts, countryName(record)]
    .filter(Boolean).map(esc).join(" · ")}</p>`;
}

function standings(leaders) {
  if (!leaders.length) return "<p>No completed entries today.</p>";
  return `<ol class="ch-board">${leaders.map((l, i) =>
    `<li value="${esc(l.rank ?? i + 1)}"><span translate="no">${esc(l.name)}</span><strong>${count(l.points)}</strong></li>`).join("")}</ol>`;
}

function content(game) {
  const {phase, shared, target, last, step, total} = game;
  if (phase === "welcome") return `<h3>Find five places</h3>
    <p>Explore Albania and Kosovo. You have 30 seconds to mark each place. A pin within 3 km earns 1,000 points.</p>
    <p>Play right away — no account needed. Your progress is saved on this device.</p>
    ${shared ? `<label class="ch-name">Leaderboard name <input id="ch-name" maxlength="24" autocomplete="off"
        placeholder="Explorer" value="${esc(store.get("albciv.challenge.name") || "")}"></label>` : ""}
    <button class="btn ch-action" data-do="start">Start challenge</button>
    ${shared ? "<h4>Today's leaderboard</h4>" + standings(game.leaders) : ""}`;
  if (phase === "locate") return `<div class="ch-meta"><span>Round ${step} of 5</span><strong class="ch-clock" aria-label="Time remaining"></strong></div>
    <h3 translate="no">${esc(target.name)}</h3><p class="ch-kind" data-i18n-country="${esc(target.country)}">${esc(target.kind)}</p>
    ${geography(target)}
    <p class="ch-instruction" role="status"><span>Click or tap the map to place your pin.</span>
      <span>Pin placed. Click or tap again to move it, or confirm.</span></p>
    <div class="ch-actions ch-pin-actions"><button class="btn ch-confirm" data-do="guess" disabled>Confirm pin</button>
    <button class="btn ch-center" data-do="center" title="Pan with the arrow keys and use the center of the map">Use map center</button></div>`;
  if (phase === "reveal") return `<div class="ch-meta"><span>Round ${step} of 5</span><strong>${count(total)} / 5,000</strong></div>
    <h3 translate="no">${esc(last.target.name)}</h3>
    <p class="ch-result">${last.expired ? "Time expired" : count(Number(last.km.toFixed(1))) + " km away"} · <strong>${count(last.points)} points</strong></p>
    ${geography(last.target, true)}
    <div class="ch-key"><span><i class="ch-target"></i> Place</span>${last.guess ? "<span><i class='ch-guess'></i> Your pin</span>" : ""}</div>
    <div class="ch-links">${sourceLinks(last.target)}</div>
    <button class="btn ch-action" data-do="next">${step === 5 ? "See results" : "Next place"}</button>`;
  return `<h3>${count(total)} <small>/ <span>5,000</span></small></h3>
    <p>${shared ? "Daily rank #" + game.rank : "Challenge completed"} · Five places explored</p>
    <ol class="ch-recap">${game.answers.map(a => `<li><a href="#country=${a.target.country}&amp;${esc(a.target.link)}"
       target="_blank" rel="noopener" translate="no">${esc(a.target.name)}</a><strong>${count(a.points)}</strong></li>`).join("")}</ol>
    <button class="btn ch-action" data-do="close">Back to atlas</button>
    ${shared ? "<h4>Today's leaderboard</h4>" + standings(game.leaders) : ""}`;
}

export function install(app) {
  const button = document.getElementById("btn-challenge");
  const projection = app.w.raw.projection;
  const toWorld = ([lat, lon]) => [(lon-projection.west)*projection.km_lon*projection.units_per_km,
    (projection.north-lat)*projection.km_lat*projection.units_per_km];
  const fromWorld = ([x, y]) => [projection.north-y/(projection.km_lat*projection.units_per_km),
    projection.west+x/(projection.km_lon*projection.units_per_km)];
  let panel, game, pin, endpoint, groups, interval, generation = 0, busy = false, clockOffset = 0;
  let error = "", practiceOnly = false, timerArmed = false, previousLens, lastRequest;
  const open = () => app.mode === "challenge";
  const player = playerKey();

  async function request(action, fields) {
    if (!practiceOnly && endpoint === undefined) {
      const config = await fetch("challenge-service.json", {cache:"no-store"});
      if (!config.ok) throw new Error("Challenge service information is unavailable.");
      endpoint = (await config.json()).api;
    }
    if (!practiceOnly && endpoint) {
      const response = await fetch(endpoint, {method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({player, action, ...fields}), signal:AbortSignal.timeout(8000)});
      if (!response.ok) throw new Error("The leaderboard could not be reached.");
      return response.json();
    }
    groups ??= (await app.loadData("challenge-places"))?.groups;
    if (!groups) throw new Error("The atlas places could not be loaded.");
    return practice(groups, action, fields);
  }

  function frameRound() {
    if (!panel || !open()) return;
    const area = app.visibleArea();
    app.cam.clampArea = area;
    // Keep room to tap near the credit, which switches edges when the phone rotates.
    const credit = document.querySelector(".map-credit")?.getBoundingClientRect();
    const pads = {padTop:24, padBottom:24};
    if (credit?.height) {
      if (credit.top < (area.y0 + area.y1) / 2) pads.padTop = credit.bottom - area.y0 + 18;
      else pads.padBottom = area.y1 - credit.top + 18;
    }
    if (game?.phase === "reveal") return frameAnswer(game.last, pads);
    const a = app.countryBounds.AL, k = app.countryBounds.XK;
    app.fitBounds(Math.min(a.x0,k.x0), Math.min(a.y0,k.y0), Math.max(a.x1,k.x1), Math.max(a.y1,k.y1),
      {...pads, ms:350});
  }
  // The sheet can change height after translation, or become a side panel on rotation.
  const sheetObserver = typeof ResizeObserver === "function" ? new ResizeObserver(frameRound) : null;
  app.on("resize", frameRound);
  // Use the existing round framing, including the space occupied by the sheet.
  // No round transition, clock reset or conversion of the stored geographic pin.
  app.on("recenter", () => {
    if (!open()) return false;
    frameRound();
    return true;
  });
  function frameAnswer(last, pads) {
    const [x,y] = toWorld([last.target.lat,last.target.lon]);
    const [gx,gy] = last.guess ? toWorld(last.guess) : [x,y];
    app.fitBounds(Math.min(x,gx)-120,Math.min(y,gy)-120,Math.max(x,gx)+120,Math.max(y,gy)+120,
      {...pads,padLeft:26,padRight:26,maxScale:0.85,ms:450});
  }
  function tick() {
    if (!game || game.phase !== "locate" || !panel || error) return;
    const seconds = Math.max(0, Math.ceil((game.deadline - Date.now() - clockOffset)/1000));
    const el = panel.querySelector(".ch-clock");
    if (el && el.textContent !== seconds+"s") el.textContent = seconds+"s";
    if (!seconds && !busy && timerArmed) {
      timerArmed = false;
      void act("resume");
    }
  }
  function render() {
    if (!panel) return;
    // Leave focus with a player who moved to settings or another input during a request.
    const active = document.activeElement;
    const focusRound = active === document.body || active === button || panel.contains(active);
    const body = error ? `<p role="alert">${esc(error)}</p><div class="ch-actions"><button class="btn" data-do="retry">Try again</button>
      ${!practiceOnly ? '<button class="btn" data-do="practice">Play on this device</button>' : ""}</div>` :
      game ? content(game) : "<p>Opening the daily challenge…</p>";
    panel.innerHTML = `<section class="ch-pane"><header><div><h2>Daily map challenge</h2>
      ${game ? `<time class="ch-date" datetime="${esc(game.day)}">${dateFormat.format(new Date(game.day + "T12:00:00Z"))}</time>` : ""}</div>
      <button class="icon-btn" data-do="close" aria-label="Close daily challenge">×</button></header>
      <div class="ch-content">${body}</div></section>`;
    const guess = panel.querySelector('[data-do="guess"]');
    if (guess) {
      guess.disabled = !pin || busy;
      panel.querySelector(".ch-instruction").classList.toggle("placed", !!pin);
    }
    panel.scrollTop = 0;
    if (focusRound) panel.querySelector(".ch-content button:enabled")?.focus();
    tick();
  }
  async function act(action, fields = {}) {
    if (busy || !open()) return;
    const id = generation, before = game;
    lastRequest = [action, fields];
    busy = true;
    error = "";
    panel?.setAttribute("aria-busy", "true");
    try {
      const next = await request(action, {...(before && {day:before.day}), ...fields});
      if (id !== generation || !open()) return;
      clockOffset = next.now - Date.now();
      game = next;
      timerArmed = true;
    } catch {
      if (id !== generation || !open()) return;
      error = "The challenge could not be reached. You can retry your last action.";
    } finally {
      if (id === generation && open()) {
        busy = false;
        panel?.removeAttribute("aria-busy");
        const changed = !error && (game.phase !== before?.phase || game.step !== before?.step);
        if (changed) pin = null;
        render();
        if (changed) frameRound();
        app.requestDraw();
      }
    }
  }
  function mark(x, y) {
    if (busy || error || game?.phase !== "locate") return;
    pin = fromWorld(app.cam.toWorld(x, y));
    panel.querySelector('[data-do="guess"]').disabled = false;
    panel.querySelector(".ch-instruction").classList.add("placed");
    app.requestDraw();
  }
  function handleClick(event) {
    const cmd = event.target.closest("button[data-do]")?.dataset.do;
    if (!cmd) return;
    if (cmd === "close") return app.setMode(null);
    if (busy) return;
    if (cmd === "practice") {
      practiceOnly = true;
      game = null;
      return void act("resume");
    }
    if (cmd === "retry") return void act(...lastRequest);
    if (cmd === "start") {
      const input = panel.querySelector("#ch-name");
      const name = input?.value.trim() || "Explorer";
      if (input) store.set("albciv.challenge.name", name);
      void act("start", {name});
    } else if (cmd === "center") {
      const a = app.visibleArea();
      mark((a.x0+a.x1)/2,(a.y0+a.y1)/2);
      panel.querySelector('[data-do="guess"]').focus({preventScroll:true});
    } else if (cmd === "guess" && pin) {
      void act("guess", {step:game.step, lat:pin[0], lon:pin[1]});
    } else if (cmd === "next") void act("next", {step:game.step});
  }
  app.on("mapclick", e => {
    if (!open()) return false;
    mark(e.x, e.y);
    return true;
  });
  app.registerOverlay({id:"daily-guess", z:105, space:"screen", draw(ctx, cam) {
    if (!open() || !game) return;
    const last = game.phase === "reveal" ? game.last : null;
    const guess = last?.guess || pin;
    const g = guess && cam.toScreen(...toWorld(guess));
    const t = last && cam.toScreen(...toWorld([last.target.lat,last.target.lon]));
    if (g && t) {
      ctx.strokeStyle = "#17222c"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(...g); ctx.lineTo(...t); ctx.stroke();
      ctx.setLineDash([5,4]); ctx.lineWidth = 2; ctx.strokeStyle = "#fff2c1"; ctx.stroke(); ctx.setLineDash([]);
    }
    if (g) {
      ctx.fillStyle = "#b6eafa"; ctx.strokeStyle = "#123142"; ctx.lineWidth = 2.5; ctx.beginPath();
      ctx.arc(...g, 7, 0, 2*Math.PI); ctx.fill(); ctx.stroke();
    }
    if (t) {
      const [x,y]=t;
      ctx.fillStyle="#ffe28c"; ctx.strokeStyle="#3b2812"; ctx.lineWidth=3;
      ctx.beginPath(); ctx.moveTo(x,y-10); ctx.lineTo(x+8,y); ctx.lineTo(x,y+10); ctx.lineTo(x-8,y); ctx.closePath(); ctx.fill(); ctx.stroke();
    }
  }});
  button.onclick = () => {
    app.setMode(open() ? null : "challenge");
    app.hash.flush();
  };
  app.registerMode("challenge", {
    enter() {
      generation++;
      game = pin = null;
      busy = practiceOnly = false;
      error = "";
      previousLens = app.state.lens?.id;
      app.clearSelection();
      app.search.close();
      app.setLens(null);
      app.state.hoverCell = -1;
      document.body.classList.add("challenge-open");
      button.setAttribute("aria-pressed","true");
      panel = app.ui.dock("left",{width:340, label:"Daily map challenge"});
      panel.addEventListener("click",handleClick);
      render();
      frameRound();
      sheetObserver?.observe(panel);
      interval = setInterval(tick,200);
      app.invalidate();
      void act("resume");
    },
    exit() {
      generation++;
      clearInterval(interval);
      sheetObserver?.disconnect();
      app.cam.clampArea = null;
      const restoreFocus = panel?.contains(document.activeElement);
      panel?.removeEventListener("click",handleClick);
      panel?.removeAttribute("aria-busy");
      panel = pin = game = null;
      document.body.classList.remove("challenge-open");
      button.setAttribute("aria-pressed","false");
      app.ui.undock("left");
      if (restoreFocus) button.focus({preventScroll:true});
      // A freshly opened atlas link supplies its own lens through the hash.
      if (previousLens && app.hash.value("challenge") === "daily" && !app.state.lens) app.setLens(previousLens);
      app.invalidate();
    },
  });
  app.hash.register("challenge", {get: () => open() ? "daily" : null, set: value => {
    if (value === "daily" && !open()) app.setMode("challenge");
    if (value !== "daily" && open()) app.setMode(null);
  }});
}
