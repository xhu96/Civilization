// The city screen: a docked dashboard (a bottom sheet on phones) with the header (and its city-type badge),
// Citizens (figure rows from citizens.json), Districts (districts.json + military.json), Economy, Workforce,
// Resources and Compare. Plain HTML strings + inline SVG charts; render(el, model, handlers) fills `el`. The
// citizens and districts files load on demand (h.loadData) and fill their sections when they arrive.
import { esc, int, moneyAmount, pct, tonnes } from "../../format.js";
import { compact, popShort } from "./fmt.js";
import { icon, glyph } from "../../ui/icon.js";
import { css } from "../../color.js";
import { isCapital } from "../../world.js";
import { yieldGrid, sourceNoteHtml, referenceRentHtml, settlementHistoryHtml } from "../../ui/infoPanel.js";
import { populationReviewHtml, settlementLabel } from "../../ui/populationReview.js";
import { bar } from "./charts.js";
import { energyAmount, generationSeries } from "../plantGeneration.js";
import { capacityLabel, resourceValue } from "./model.js";
import { citizensHtml, mountCitizens } from "./citizens.js";
import { badgeHtml, cityDistricts, districtsHtml } from "./districts.js";

const TABS = [
  ["citizens", "Citizens", "pop"],
  ["districts", "Districts", "i-manufacturing"],
  ["economy", "Economy", "y-gold"],
  ["workforce", "Workforce", "i-manufacturing"],
  ["resources", "Resources", "resources"],
  ["compare", "Compare", "layers"],
];

function municipality(city) {
  return esc(city.municipality) + " Municipality";
}
function regionType(city) {
  return city.country === "XK" ? "District" : "County";
}

function header(m) {
  const c = m.city;
  const historical = c.historicalPopulation;
  const unavailable = c.populationHistory?.length ? `Census ${c.censusYear} · Separate count unavailable` : "Separate count unavailable";
  const geography = c.seatGeography;
  const missing = c.missingPopulationNote;
  const hasSettlementCount = Number.isFinite(c.population);
  const review = c.populationReview;
  const countSource = c.populationSourceUrl && !review
    ? `<a class="cv-sub" target="_blank" rel="noopener" href="${esc(c.populationSourceUrl)}">${c.country === "XK" ? "Enumerated settlement" : "Urban unit"} · Census ${c.censusYear} ↗</a>`
    : `<span class="cv-sub">Census ${c.censusYear}</span>`;
  const col = css(m.stateRGB);
  const chips = m.states.map((s) => (s.index >= 0
    ? `<button class="chip" data-state="${s.index}" title="Open ${esc(s.name)}">${esc(s.name)} ${regionType(c)}</button>`
    : `<span class="chip">${esc(s.abbr)}</span>`)).join("");
  return `
  <div class="sheet-grip cv-grip" aria-hidden="true"></div>
  <header class="cv-head" style="--sc:${col}">
    <div class="cv-ribbon" aria-hidden="true"></div>
    <button class="icon-btn cv-close" data-close aria-label="Close the City View (Esc)" title="Back to the map (Esc)">${icon("close", "✕", { size: 13 })}</button>
    <div class="cv-kind">City View · ${esc(geography?.label || (c.isMunicipalSeat ? "Municipal seat" : c.placeType || "Settlement"))}</div>
    <div class="cv-title">
      <div class="cv-crest" aria-hidden="true"><span>${hasSettlementCount && review?.kind !== "enumerated" ? esc(popShort(c.population)) : icon("terrain", "•", { size: 18 })}</span></div>
      <div class="cv-tt">
        <h2 class="cv-name" tabindex="-1">${isCapital(c) ? `<span class="cv-cap" title="National capital">★</span> ` : ""}<span translate="no">${esc(c.name)}</span></h2>
        <div class="cv-full">${esc(c.full || "")}</div>
        <div class="cv-typeslot" data-ctype></div>
        ${chips ? `<div class="chips">${chips}</div>` : ""}
      </div>
    </div>
    <div class="cv-headline">
      ${hasSettlementCount ? `<div class="cv-big" data-population-scope="settlement">
        <span class="lbl">${icon("pop","👥",{size:13})} ${settlementLabel(review)}</span>
        <b>${int(c.population)}</b>${countSource}
        ${c.populationCensusName ? `<a class="cv-sub" target="_blank" rel="noopener" href="${esc(c.populationMatchUrl)}">Recorded as ${esc(c.populationCensusName)} ↗</a>` : ""}
      </div>` : ""}
      ${c.isMunicipalSeat ? `<div class="cv-big" data-population-scope="municipality"><span class="lbl">Municipal residents</span><b>${int(c.municipal_population)}</b><span class="cv-sub">${c.estimated ? "Includes northern estimates" : esc(c.municipality)} · ${c.censusYear}</span></div>` : `<div class="cv-big"><span class="lbl">Municipality</span><button type="button" class="chip" data-peer="${esc(c.municipality_id)}">${esc(c.municipality)} ›</button></div>`}
      ${hasSettlementCount ? "" : `<p class="cv-note cv-count-note">Settlement residents · ${esc(unavailable)}</p>`}
    </div>
    ${populationReviewHtml(review)}
    ${geography ? `<p class="cv-note" data-seat-geography>${sourceNoteHtml(geography.note, geography.sources)}</p>` : ""}
    ${missing ? `<p class="cv-note" data-population-note>${sourceNoteHtml(missing.text, missing.sources)}</p>` : ""}
    ${historical ? `<p class="cv-note"><a href="${esc(historical.url)}" target="_blank" rel="noopener">Historical census ${esc(historical.year)} · ${int(historical.residents)} residents ↗</a></p>` : ""}
    ${c.populationHistory?.length ? `<section class="cv-note" aria-label="Historical settlement population">
      <b>Historical settlement population</b>${settlementHistoryHtml(c.populationHistory)}</section>` : ""}
    ${c.populationNote && !review ? `<p class="cv-note">${esc(c.populationNote)}</p>` : ""}
  </header>
  <nav class="cv-tabs" aria-label="City View sections">
    ${TABS.filter(([id]) => id !== "workforce" || c.municipalLabour).map(([id, label, ic]) => `<button type="button" data-tab="${id}">${icon(ic, "•", { size: 14 })}<span>${label}</span></button>`).join("")}
  </nav>`;
}

// --- citizens ------------------------------------------------------------------------------------------------------
function citizens(m) {
  const internet = m.city.householdInternet;
  const physical = m.city.country === "AL";
  const householdNote = internet ? `<p class="cv-note"><b>${physical ? "Physical household internet lines" : "Household internet connections"} · ${esc(m.city.censusYear)}</b><br>
    ${int(internet.connected)} of ${int(internet.households)} ${physical ? "private" : "enumerated"} households in ${municipality(m.city)}.
    <a href="${esc(internet.sourceUrl)}" target="_blank" rel="noopener">Connection counts ↗</a>
    ${internet.denominatorUrl ? ` · <a href="${esc(internet.denominatorUrl)}" target="_blank" rel="noopener">Household totals ↗</a>` : ""}</p>` : "";
  return `<section class="cv-sec" data-sec="citizens"><h3>${icon("pop","👥",{size:16})}Citizens</h3>
    ${m.city.isMunicipalSeat ? `<p class="cv-lead">${m.city.country === "XK" ? "ASK" : "INSTAT"} · Census ${m.city.censusYear}</p><div data-citizens></div>${householdNote}` :
    '<p class="cv-note">The census breakdown is available in the municipal seat’s City View.</p>'}</section>`;
}

function districts(m) {
  return `<section class="cv-sec" data-sec="districts"><h3>${icon("i-manufacturing","◆",{size:16})}Districts</h3>
    <p class="cv-lead">Specialisation in ${municipality(m.city)}</p><div data-districts></div></section>`;
}

function economy(m) {
  const c = m.city;
  const farming = c.municipalAgriculture;
  const wage = c.municipalWage;
  const kosovo = c.country === "XK";
  const source = m.sources.find(s => s.id === (kosovo ? "ask_agricultural_land" : "instat_crop_yearbook"));
  const rows = !farming ? [] : kosovo ? [
    ["Agricultural land available to households", farming.agricultural_land.toLocaleString("en-GB")+" ha"],
    ["Households with land", int(farming.households_with_land)+" of "+int(farming.households)],
  ] : [
    ["Cereal harvest", tonnes(farming.cereals)],
    ["Vegetable harvest", tonnes(farming.vegetables)],
    ["Olive harvest", tonnes(farming.olives)],
    ["Vineyard grape harvest", tonnes(farming.vineyard_grapes)],
  ];
  return `<section class="cv-sec" data-sec="economy"><h3>${icon("y-gold","💰",{size:16})}Economy</h3>
    ${c.isMunicipalSeat ? `<p class="cv-lead">Indicators for ${municipality(c)}</p><div class="yield-grid">${yieldGrid(m.nation,c.yields)}</div>
     ${c.country === "XK" ? `<p class="cv-note">Science counts enumerated municipal residents aged 15+ who completed higher school, college, university or a postgraduate degree in 2024. <a href="${esc(c.educationSourceUrl)}" target="_blank" rel="noopener">ASK · Education ↗</a></p>` :
     `<p class="cv-note">Production counts active goods-producing enterprises in 2024.
      Science counts residents aged 15+ with tertiary education in 2023.</p>
      <p class="cv-note"><a href="https://www.instat.gov.al/media/11uhxzpy/tab-1.xlsx" target="_blank" rel="noopener">Business register ↗</a> ·
      <a href="${esc(c.educationSourceUrl)}" target="_blank" rel="noopener">Census · table 2.10 ↗</a></p>`}` :
     '<p class="cv-note">No settlement-level economic series available.</p>'}
    ${wage ? `<h4>Municipal wages · ${wage.year}</h4><div class="stat-row"><span>${kosovo ? "Mean declared pay" : "Mean gross monthly wage"}</span>
      <b>${esc(moneyAmount(wage.value,wage.currency))}</b></div>
      <p class="cv-note">${kosovo ? `Employer registration municipality · weighted monthly declarations. ${int(wage.observed)} of ${int(wage.total)} employee records have published group pay. Public-sector declarations are registered in Prishtinë. ` : ""}
      <a href="${esc(wage.url)}" target="_blank" rel="noopener">${kosovo ? "ATK · Employment 2025" : "INSTAT · Regional Statistical Yearbook"} ↗</a></p>` : ""}
    ${c.referenceRent ? `<h4>City rent benchmarks · ${c.referenceRent.year}</h4>${referenceRentHtml(c.referenceRent)}` : ""}
    ${rows.length && source ? `<h4>Municipal agriculture · ${kosovo ? "2024 census" : "2025"}</h4>
      ${rows.map(([label, value]) => `<div class="stat-row"><span>${esc(label)}</span><b>${esc(value)}</b></div>`).join("")}
      <p class="cv-note">${kosovo ? "Figures include only households in the regular census. " : ""}<a href="${esc(kosovo ? source.homepage : source.files[0].url)}" target="_blank" rel="noopener">${kosovo ? "ASK · Table agri02" : "INSTAT · Agriculture Statistical Yearbook"} ↗</a></p>` : ""}
    <p class="cv-note">${c.country === "XK" ? "Kosovo GDP is available in the national Gold report." : "Open the county above for regional GDP."}</p></section>`;
}

function workforce(m) {
  const c = m.city;
  const labour = c.municipalLabour;
  if (!labour) return "";
  const figures = [
    ["Employed residents", int(labour.employed)],
    ["Unemployed residents", int(labour.unemployed)],
    ["Employment rate", pct(labour.employment_rate)],
    ["Unemployment rate", pct(labour.unemployment)],
    ["Labour force participation", pct(labour.participation)],
    ["Outside the labour force", int(labour.inactive)],
  ];
  const sectors = Object.entries(labour.by_industry).sort((a, b) => b[1] - a[1]);
  const breakdown = rows => rows.map(([label, count]) => `
    <div class="cv-ind"><span class="cv-ind-ic" style="--bg:#785b38" aria-hidden="true">${esc(label.startsWith("Unknown") ? "?" : label[0])}</span>
      <span>${esc(label.replace(/^[A-U] - /, ""))}</span><span class="cv-ind-v">${int(count)} <small>${pct(labour.employed ? count / labour.employed : null)}</small></span>
      ${bar(labour.employed ? count / labour.employed : 0, "#c9a45c")}</div>`).join("");
  const report = m.sources.find(s => s.id === "ask_labour_report");
  const reportPdf = report?.homepage.split("#")[0];
  const reportLink = (page, label) => reportPdf
    ? `<a href="${esc(reportPdf)}#page=${page}" target="_blank" rel="noopener">${label} ↗</a>` : "";
  const labourSources = [
    ["labour_activity", "Activity and working-age population"],
    ["labour_status", "Employment and unemployment"],
    ["labour_industries", "Economic sectors"],
  ].map(([id, label]) => {
    const src = m.sources.find(s => s.id === "ask_" + id);
    return src ? `<a href="${esc(src.homepage)}" target="_blank" rel="noopener">${label} ↗</a>` : "";
  }).filter(Boolean);
  return `<section class="cv-sec" data-sec="workforce" aria-labelledby="cv-h-workforce">
    <h3 id="cv-h-workforce">${icon("i-manufacturing","◆",{size:16})}Workforce</h3>
    <p class="cv-lead">${municipality(c)} · ReKos 2024 · enumerated residents aged 15–64</p>
    <div class="cv-stats">${figures.map(([label, value]) => `<div class="cv-stat cv-stat-top"><span class="sl">${label}</span><span class="sv"><b>${value}</b></span></div>`).join("")}</div>
    <p class="cv-note">Of ${int(labour.working_age)} working-age residents, ${int(labour.labour_force)} were in the labour force. Employment and participation rates use the working-age population. Unemployment uses the labour force.</p>
    ${c.estimated ? '<p class="cv-note">These figures cover enumerated residents. ASK’s northern population estimates are outside the labour tables.</p>' : ""}
    <h4>Employed residents by economic sector</h4>
    <div class="cv-inds">${breakdown(sectors.slice(0, 5))}</div>
    <details class="cv-more"><summary>All other sectors</summary><div class="cv-inds">${breakdown(sectors.slice(5))}</div></details>
    <details class="cv-more"><summary>Occupations · ISCO-08</summary>
      <div class="cv-inds">${breakdown(Object.entries(labour.by_occupation).sort((a, b) => b[1] - a[1]))}</div>
      <p class="cv-note">${reportLink(labour.occupationPage, "ASK · Occupations")}${c.id === "XK-01" ? " · " + reportLink(173, "ASK · Managers") : ""}</p>
    </details>
    <details class="cv-more"><summary>Type of workplace</summary>
      <div class="cv-inds">${breakdown(Object.entries(labour.by_workplace))}</div>
      <p class="cv-note">${reportLink(193, "ASK · Workplace type")}</p>
    </details>
    <p class="cv-note">ASK · ${labourSources.join(" · ")}</p>
  </section>`;
}

// --- resources -----------------------------------------------------------------------------------------------------
function resources(m) {
  const list = m.sites.map((s, k) => {
    const t = s.type;
    const val = resourceValue(s.item, t, compact);
    const output = generationSeries(s.item)[0];
    return `<button type="button" class="cv-site" data-site="${k}" title="Fly to ${esc(s.item.name)}">
      <span class="cv-med" style="--bg:${esc(t?.color || "#3a4a5e")}">${glyph(t, 16)}</span>
      <span class="cv-site-t"><b>${esc(s.item.name)}</b><small>${esc(t?.name || s.item.type)}${s.item.state ? ` · ${esc(m.states[0]?.name || s.item.state)} ${regionType(m.city)}` : ""}</small>
        ${s.item.detail ? `<small class="cv-site-d">${esc(s.item.detail)}</small>` : ""}</span>
      <span class="cv-site-v">${esc(val)}<i aria-hidden="true">›</i></span>
    </button>
    ${output ? `<a class="cv-note" href="${esc(output.url)}" target="_blank" rel="noopener">${esc(s.item.name)} · ${esc(energyAmount(output))} · ${esc(output.basis)} · ${esc(output.publisher)} ${esc(output.year)} ↗</a>` : ""}
    ${s.item.source_url || s.item.url ? `<a class="cv-note" href="${esc(s.item.source_url || s.item.url)}" target="_blank" rel="noopener">${esc(s.item.name)} · source ↗</a>` : ""}`;
  }).join("");
  const cats = {};
  for (const s of m.sites) cats[s.type?.category || "other"] = (cats[s.type?.category || "other"] || 0) + 1;
  const mw = m.sites.filter((s) => s.type?.unit === "MW").reduce((a, s) => a + (s.item.value || 0), 0);
  const summary = m.sites.length
    ? `<p class="cv-lead">${m.sites.length} mapped site${m.sites.length === 1 ? "" : "s"}${
      mw ? ` · ${capacityLabel(mw)} of mapped generating capacity` : ""}. Click one to fly there.</p>`
    : `<p class="muted cv-note">No agricultural, quarry or energy sites in the inventory for this place.</p>`;
  return `
  <section class="cv-sec" id="cv-resources" data-sec="resources" aria-labelledby="cv-h-resources">
    <h3 id="cv-h-resources">${icon("resources", "⛏️", { size: 15 })}Resources</h3>
    ${m.city.isMunicipalSeat ? `<p class="cv-lead">${municipality(m.city)}</p>` : ""}
    ${summary}
    <div class="cv-sites">${list}</div>
    <div data-landmarks></div>
    ${m.sites.length ? `<p class="cv-note">Sites recorded in this municipality. Capacity covers installations with a published rating.</p>` : ""}
  </section>`;
}

// --- compare -------------------------------------------------------------------------------------------------------
const COMPARE = {
  size: [
    ["Municipal residents", c => c.municipal_population, int],
    ["Goods firms", c => c.yields?.production, int],
    ["Tertiary graduates", c => c.yields?.science, int],
  ],
};
export function compareTable(m, set = "size") {
  const rows = [m.city, ...m.peers];
  const cols = COMPARE[set] || COMPARE.size;
  const max = cols.map(([, f]) => Math.max(...rows.map((c) => Math.abs(f(c) ?? 0))) || 1);
  return `<div class="cv-cmp" role="table" aria-label="${esc(m.city.name)} and its peers">
    <div class="cv-cmp-r cv-cmp-h" role="row"><span role="columnheader">Municipality</span>${cols.map(([l]) => `<span role="columnheader">${esc(l)}</span>`).join("")}</div>
    ${rows.map((c, k) => `<div class="cv-cmp-r${k === 0 ? " me" : ""}" role="row">
      <span role="cell">${k === 0 ? `<b class="cv-cmp-n">${esc(c.municipality)}</b>` : `<button type="button" class="cv-cmp-n" data-peer="${esc(c.id)}" title="Open ${esc(c.full || c.name)} in the City View">${esc(c.municipality)}</button>`}<small>${esc(c.name)}</small></span>
      ${cols.map(([, f, fmt], j) => {
        const v = f(c);
        const col = v != null && v < 0 ? "#f08a6a" : k === 0 ? "#ecd08e" : "#8fa6bd";
        return `<span role="cell"><em>${v == null ? "–" : esc(fmt(v))}</em>${bar(v == null ? 0 : Math.abs(v) / max[j], col)}</span>`;
      }).join("")}
    </div>`).join("")}
  </div>`;
}

function compare(m) {
  return `
  <section class="cv-sec" id="cv-compare" data-sec="compare" aria-labelledby="cv-h-compare">
    <h3 id="cv-h-compare">${icon("layers", "⚖️", { size: 15 })}Compare</h3>
    ${m.city.isMunicipalSeat ? `<p class="cv-lead">Five municipalities in ${esc(m.city.countryName)} closest in ${m.city.censusYear} resident population, compared by population ratio. Select a municipality to visit its seat.</p>
    <div data-compare>${compareTable(m, "size")}</div>` :
    `<button type="button" class="chip" data-peer="${esc(m.city.municipality_id)}">Compare ${municipality(m.city)} ›</button>`}
  </section>`;
}

function footer(m) {
  return `<div class="cv-foot"><a href="${esc(m.city.sourceUrl)}" target="_blank" rel="noopener">Place record ↗</a> ·
    ${m.city.censusSourceUrl ? `<a href="${esc(m.city.censusSourceUrl)}" target="_blank" rel="noopener">Municipal census ↗</a> · ` : ""}<a href="#" data-pedia>Almanac ›</a></div>`;
}

/**
 * Fill the dock. handlers: {onClose, onState(idx), onPeer(id), onSite(site), onSiteHover(site|null), onPedia,
 * loadCounties() → Promise<counties.json|null>, loadData(name) → Promise<data|null>, onDistricts(list)} (the
 * metro's districts once districts.json is in, for the map plaques).
 */
/**
 * Scrolls the dock to a section (its tab id, e.g. "districts"). Citizens and districts arrive later and change the
 * heights above, so the section is re-aligned as they do, for up to 4 s or until the user scrolls themselves.
 */
export function goToSection(el, id) {
  const sec = el?.querySelector(`[data-sec="${id}"]`);
  if (!sec) return false;
  const align = () => {
    const nav = el.querySelector(".cv-tabs");
    el.scrollTop = Math.max(0, sec.offsetTop - (nav?.offsetHeight || 0) - 4);
    el.onscroll?.(); // the tab spy (a scroll event is not always sent for a programmatic jump)
  };
  align();
  let ro = null;
  const stop = () => {
    ro?.disconnect();
    ro = null;
    for (const t of ["wheel", "touchstart", "keydown", "pointerdown"]) el.removeEventListener(t, stop);
  };
  for (const t of ["wheel", "touchstart", "keydown", "pointerdown"]) el.addEventListener(t, stop, { passive: true });
  if (typeof ResizeObserver === "function") {
    ro = new ResizeObserver(() => { if (sec.isConnected) align(); else stop(); });
    for (const c of el.children) ro.observe(c);
  }
  setTimeout(stop, 4000);
  return true;
}

export function render(el, m, h) {
  el.classList.add("cv-dock");
  el.style.setProperty("--sc", css(m.stateRGB));
  el.innerHTML = header(m) + citizens(m) + districts(m) + economy(m) + workforce(m) + resources(m) + compare(m) + footer(m);
  el.scrollTop = 0;

  el.querySelector("[data-close]").onclick = () => h.onClose();
  el.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => h.onState(+b.dataset.state)));
  el.querySelector("[data-pedia]").onclick = (e) => { e.preventDefault(); h.onPedia(); };

  // Sites: hover lights the hex on the map, click flies there.
  el.querySelectorAll("[data-site]").forEach((b) => {
    const s = m.sites[+b.dataset.site];
    b.onclick = () => h.onSite(s);
    b.onmouseenter = b.onfocus = () => h.onSiteHover(s);
    b.onmouseleave = b.onblur = () => h.onSiteHover(null);
  });

  // Compare: metric sets and peer links (delegated, the table is re-rendered).
  const cmp = el.querySelector("[data-compare]");
  el.querySelectorAll("[data-set]").forEach((b) => (b.onclick = () => {
    el.querySelectorAll("[data-set]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    cmp.innerHTML = compareTable(m, b.dataset.set);
  }));
  el.onclick = (e) => {
    const b = e.target.closest("[data-peer]");
    if (b) h.onPeer(b.dataset.peer);
  };

  // Tabs scroll to their section; the active tab follows the scroll position.
  const nav = el.querySelector(".cv-tabs");
  const tabs = [...el.querySelectorAll("[data-tab]")];
  const secs = tabs.map((t) => el.querySelector(`[data-sec="${t.dataset.tab}"]`));
  tabs.forEach((t, k) => (t.onclick = () => {
    const top = secs[k].offsetTop - nav.offsetHeight - 4;
    el.scrollTo({ top, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }));
  const spy = () => {
    const y = el.scrollTop + nav.offsetHeight + 24;
    let k = 0;
    secs.forEach((s, j) => { if (s.offsetTop <= y) k = j; });
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 4) k = secs.length - 1;
    tabs.forEach((t, j) => t.classList.toggle("on", j === k));
  };
  el.onscroll = spy;
  spy();

  const districtHost = el.querySelector("[data-districts]");
  Promise.resolve(h.loadData("districts")).then(data => {
    if (!districtHost.isConnected) return;
    districtHost.innerHTML = data ? districtsHtml(m.city, data) : '<p class="cv-note">District data unavailable.</p>';
    el.querySelector("[data-ctype]").innerHTML = badgeHtml(m.city, data);
    h.onDistricts(cityDistricts(data, m.city));
  });

  const landmarks = el.querySelector("[data-landmarks]");
  if (m.city.isMunicipalSeat) Promise.all([h.loadData("infrastructure"), h.loadData("wonders")]).then(([infra, wonders]) => {
    if (!landmarks.isConnected) return;
    const groups = [
      [infra?.ports, "Port", "i-transportation"], [infra?.airports, "Airport", "i-transportation"],
      [wonders?.wonders, "World Heritage", "y-culture"],
    ];
    const sites = groups.flatMap(([rows, kind, iconId]) => (rows || [])
      .filter(r => r.cbsa === m.city.id).map(r => ({ r, kind, iconId })));
    landmarks.innerHTML = sites.map(({r,kind,iconId}, i) => `<button class="cv-site" type="button" data-landmark="${i}">
      <span class="cv-med">${icon(iconId, "◆",{size:16})}</span><span class="cv-site-t"><b>${esc(r.name)}</b><small>${esc(kind)}${r.metric_tonnes != null ? ` · ${int(r.metric_tonnes)} tonnes handled (${r.year})` : ""}</small>
      ${r.note ? `<small>${esc(r.note)}</small>` : ""}</span><i>›</i></button>
      <a class="cv-note" target="_blank" rel="noopener" href="${esc(r.source_url || r.url)}">${esc(r.name)} · source ↗</a>`).join("");
    landmarks.querySelectorAll("[data-landmark]").forEach(b => b.onclick = () => h.onSite({item:sites[Number(b.dataset.landmark)].r}));
  });
  // Citizens and districts arrive with their files (each loaded once, on demand).
  const czHost = el.querySelector("[data-citizens]");
  if (czHost) Promise.resolve(h.loadData?.("citizens")).then((data) => {
    if (!czHost.isConnected) return;
    czHost.innerHTML = citizensHtml(m, data ?? null);
    mountCitizens(czHost, m, data);
  }, () => { if (czHost.isConnected) czHost.innerHTML = citizensHtml(m, null); });
}
