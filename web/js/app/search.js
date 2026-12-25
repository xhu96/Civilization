// Top-bar search: exact countries come first, then place matches ranked by name and population.
import { esc, popShort } from "../format.js";
import { icon } from "../ui/icon.js";

const norm = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/đ/g, "dj").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
const MAX = 8;

/**
 * opts: {cities, states (list of {name, abbr, population?}), onPick({kind:'city'|'state'|'country', city?, index?, code?})}
 */
export function initSearch(opts) {
  const input = document.getElementById("search-input");
  const box = document.getElementById("search-results");
  if (!input || !box) return { focus() {}, close() {}, get isOpen() { return false; } };
  // The full placeholder only fits the wide search box; narrower ones say just "Search".
  const narrow = matchMedia("(max-width: 1120px)");
  const setPlaceholder = () => (input.placeholder = narrow.matches ? "Search" : "Search places");
  setPlaceholder();
  narrow.addEventListener?.("change", setPlaceholder);

  const entries = [
    {kind:"country", code:"AL", n:"albania", aliases:["shqiperi","shqiperia"], label:"Albania", sub:"Country", full:"", pop:0},
    {kind:"country", code:"XK", n:"kosovo", aliases:["kosova","kosove","косово"], label:"Kosovo", sub:"Country", full:"", pop:0},
  ];
  const byCity = new Map();
  const municipalities = new Map();
  for (const c of opts.cities || []) {
    const entry = { kind: "city", city: c, name: c.name, n: norm(c.name), aliases: [...(c.aliases || []), ...(c.capital && c.country === "XK" ? ["Prishtina"] : [])].map(norm), full: norm(c.full), pop: c.population || 0,
      sub: c.full || "", label: c.name };
    entries.push(entry);
    byCity.set(c.id, entry);
    if (c.isMunicipalSeat) municipalities.set(c.municipality_id, c);
  }
  (opts.states || []).forEach((s, index) => {
    if (!s) return;
    entries.push({ kind: "state", index, name: s.name, n: norm(s.name), full: norm(s.abbr), abbr: (s.abbr || "").toLowerCase(),
      pop: s.population || 0, sub: s.country === "XK" ? "District · Kosovo" : "Qark · Albania", label: s.name });
  });

  const byPlace = new Map();
  let loading = null;
  let loaded = false;
  let failed = false;
  function indexPlaces(data) {
    if (!data) throw new Error("Settlement index unavailable");
    const homonyms = new Map();
    for (const p of data.places) {
      const key = p.municipality + "|" + norm(p.name);
      homonyms.set(key, (homonyms.get(key) || 0) + 1);
    }
    for (const p of data.places) {
      const existing = byCity.get(p.city);
      if (existing) {
        existing.aliases = [...new Set([...existing.aliases, norm(p.name), ...(p.aliases || []).map(norm)])];
        byPlace.set(p.id, existing);
        continue;
      }
      const seat = municipalities.get(p.municipality);
      if (!seat) continue;
      const key = p.municipality + "|" + norm(p.name);
      const where = homonyms.get(key) > 1 ? `${p.formerUnit ? p.formerUnit + " · " : ""}${p.lat.toFixed(3)}°, ${p.lon.toFixed(3)}° · ` : "";
      const census = data.settlementCensus;
      const population = p.settlementPopulation && census?.tables[p.municipality]
        ? {...p.settlementPopulation, year: census.year,
          url: p.populationReview?.kind === "aligned" ? p.populationReview.householdsUrl : census.tables[p.municipality]} : null;
      const aliases = [...(p.aliases || [])];
      if (population?.identity) aliases.push(population.name);
      const entry = {kind: "place", place: p, seat, n: norm(p.name), label: p.name, aliases: aliases.map(norm),
        full: norm([p.formerUnit, seat.full].filter(Boolean).join(" ")), sub: where + seat.full, pop: 0, population};
      entries.push(entry);
      byPlace.set(p.id, entry);
    }
    for (const [oldId, newId] of Object.entries(data.redirects || {})) byPlace.set(oldId, byPlace.get(newId));
    loaded = true;
  }

  function loadPlaces() {
    if (!loading) {
      failed = false;
      loading = opts.loadPlaces().then(indexPlaces).catch(() => { failed = true; }).finally(() => {
        if (failed) loading = null;
        if (document.activeElement === input && input.value.trim()) update();
      });
    }
    return loading;
  }

  let results = [];
  let sel = -1;

  function score(e, q) {
    if (e.kind === "country" && (e.n === q || e.aliases.includes(q))) return -2;
    if (e.abbr && e.abbr === q) return 0;
    if (e.aliases?.includes(q)) return 0;
    if (e.n.startsWith(q)) return e.n === q ? 0 : 1;
    if (e.aliases?.some(a => a.startsWith(q))) return 2;
    if ((" " + e.n).includes(" " + q)) return 2;
    const words = q.split(" ");
    if (words.length > 1 && [e.n, ...(e.aliases || [])].some(name => q.startsWith(name + " ")
      && q.slice(name.length + 1).split(" ").every(word => e.full.split(" ").some(part => part.startsWith(word))))) return 1;
    if ((" " + e.full).includes(" " + q)) return 3;
    if (e.n.includes(q)) return 4;
    if (e.full.includes(q)) return 5;
    return null;
  }

  function query(q) {
    q = norm(q);
    if (!q) return [];
    const out = [];
    for (const e of entries) {
      const s = score(e, q);
      if (s !== null) out.push([s, e]);
    }
    out.sort((a, b) => a[0] - b[0] || Number(b[1].kind === "city") - Number(a[1].kind === "city") || b[1].pop - a[1].pop);
    return out.slice(0, MAX).map((x) => x[1]);
  }

  function position() {
    const r = input.getBoundingClientRect();
    const width = Math.min(Math.max(r.width, 320), window.innerWidth - 16);
    box.style.top = r.bottom + 6 + "px";
    box.style.left = Math.max(8, Math.min(window.innerWidth - width - 8, r.left)) + "px";
    box.style.width = width + "px";
  }

  function render() {
    if (!results.length) {
      const message = failed ? "The extended place index could not be loaded." : !loaded ? "Searching the settlement index…" : `No place or region matches “${esc(input.value.trim())}”`;
      box.innerHTML = input.value.trim() ? `<div class="sr-empty">${message}</div>` : "";
      box.hidden = !input.value.trim();
      input.setAttribute("aria-expanded", String(!box.hidden));
      input.removeAttribute("aria-activedescendant");
      if (!box.hidden) position();
      return;
    }
    box.innerHTML = results
      .map((e, i) => `<div class="sr-item ${i === sel ? "sel" : ""}" role="option" id="sr-${i}" aria-selected="${i === sel}" data-i="${i}">
        <span class="sr-ic">${e.kind === "city" || e.kind === "place" ? icon("pop", "🏙️", { size: 16 }) : icon("terrain", "🗺️", { size: 16 })}</span>
        <span class="sr-main"><b${e.kind==="country" ? "" : ' translate="no"'}>${esc(e.label)}</b><span class="sr-sub">${esc(e.sub)}</span></span>
        <span class="sr-pop">${e.pop ? popShort(e.pop) : ""}</span></div>`)
      .join("");
    box.hidden = false;
    input.setAttribute("aria-expanded", "true");
    if (sel >= 0) input.setAttribute("aria-activedescendant", `sr-${sel}`);
    else input.removeAttribute("aria-activedescendant");
    position();
  }

  function choose(i) {
    const e = results[i];
    if (!e) return;
    close();
    input.value = "";
    input.blur();
    if (e.kind === "country") { opts.onPick({ kind:"country", code:e.code }); return; }
    if (e.kind === "place") { opts.onPick(e); return; }
    opts.onPick(e.kind === "city" ? { kind: "city", city: e.city } : { kind: "state", index: e.index });
  }

  function close() {
    box.hidden = true;
    results = [];
    sel = -1;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  }

  function update() {
    results = query(input.value);
    sel = results.length ? 0 : -1;
    render();
  }
  input.addEventListener("input", () => { loadPlaces(); update(); });
  input.addEventListener("focus", () => {
    loadPlaces();
    if (input.value.trim()) update();
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!results.length) return;
      sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + results.length) % results.length;
      render();
      box.querySelector(".sel")?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (results[sel]?.kind === "country") {
        choose(sel);
      } else if (!loaded && !failed && input.value.trim()) {
        const submitted = input.value;
        loadPlaces().then(() => {
          if (document.activeElement === input && input.value === submitted && results.length) choose(Math.max(0, sel));
        });
      } else if (results.length) choose(Math.max(0, sel));
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      if (!box.hidden && input.value) { input.value = ""; close(); }
      else { close(); input.blur(); }
    }
  });
  input.addEventListener("blur", () => setTimeout(() => {
    if (document.activeElement !== input) close();
  }, 150));
  // Keep input focus until click. Cancelling touch pointerdown suppresses the click in WebKit.
  box.addEventListener("mousedown", (e) => e.preventDefault());
  box.addEventListener("click", (e) => {
    const it = e.target.closest(".sr-item");
    if (it) choose(+it.dataset.i);
  });
  box.addEventListener("pointermove", (e) => {
    const it = e.target.closest(".sr-item");
    if (it && +it.dataset.i !== sel) {
      sel = +it.dataset.i;
      box.querySelectorAll(".sr-item").forEach((x, i) => {
        x.classList.toggle("sel", i === sel);
        x.setAttribute("aria-selected", String(i === sel));
      });
    }
  });
  window.addEventListener("resize", () => !box.hidden && position());

  return {
    focus() {
      input.focus();
      input.select();
    },
    close() {
      close();
      input.blur();
    },
    query,
    async findPlace(id) { await loadPlaces(); return byPlace.get(id); },
    get isOpen() { return document.activeElement === input || !box.hidden; },
  };
}
