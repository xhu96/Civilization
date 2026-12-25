import { css } from "../color.js";
import { esc, moneyAmount, popShort } from "../format.js";
import { isCapital } from "../world.js";
import { yieldGrid, amenities, industries, gdpRow, popLine, growthSpan, showPanel } from "./infoPanel.js";

/**
 * Opens the panel for state `idx` (index into world.json states / states.json).
 * ctx: {w, nation, states (states.json or null), cities, onClose, onPedia, onCity(city)}
 */
export function openStatePanel(idx, ctx) {
  const { w, nation } = ctx;
  const n = nation.nation;
  const geo = w.raw.states[idx] || {};
  // states.json is in the same order as world.json states; fall back to matching by fips.
  let st = ctx.states?.[idx];
  if (st && geo.fips && st.fips && st.fips !== geo.fips) st = ctx.states.find((s) => s.fips === geo.fips);
  st = st || { ...geo };
  const name = st.name || geo.name || "State";
  const abbr = st.abbr || geo.abbr || "";
  const isKosovo = geo.country === "XK";
  const kind = isKosovo ? "District" : "Qark";
  const regions = isKosovo ? "districts" : "qarqe";
  const count = w.raw.states.filter(s => (s.country || "AL") === (geo.country || "AL")).length;
  const popSource = window.__app.data.sources.find(s => s.id === (st.populationSource || n.populationSource || "instat_census"));
  const populationLink = popSource?.homepage ? `<a href="${esc(popSource.homepage)}" target="_blank" rel="noopener"${popSource.publisher ? ' translate="no"' : ""}>${esc(popSource.publisher || "Census")} ↗</a>` : "";

  const cities = (ctx.cities || []).filter(c => c.isMunicipalSeat && c.states?.includes(abbr));
  const cityRows = cities.length
    ? `<div class="city-list">${cities
        .map((c) => {
          const multi = (c.states || []).length > 1 ? `<span class="muted"> · ${esc(c.states.join("–"))}</span>` : "";
          return `<button class="city-row" data-city="${esc(c.id)}" title="${esc(c.full || c.name)}">
            <span class="cr-name">${isCapital(c) ? "★ " : ""}${esc(c.municipality || c.name)}${multi}</span>
            <span class="cr-pop">${popShort(c.municipal_population)}</span><span class="cr-go" aria-hidden="true">›</span></button>`;
        })
        .join("")}</div>`
    : `<p class="muted">No municipal seats mapped.</p>`;

  const hasEcon = st.population != null || st.yields;
  showPanel({
    kind: "state", kindLabel: kind,
    stripe: css(w.stateColor[idx] || [190, 190, 190]),
    title: name,
    sub: `${kind} · ${isKosovo ? "Kosovo" : "Albania"} · ${esc(geo.fips)}`,
    headExtra: hasEcon ? `<div class="cp-pop"><b>${st.population?.toLocaleString("en-GB") ?? "–"}</b> residents · Census ${esc(st.censusYear || n.censusYear || 2023)}</div>${st.populationNote ? `<p class="muted">${esc(st.populationNote)}</p>` : ""}${populationLink}` : "",
    sections: [
      Object.values(st.yields || {}).some(Number.isFinite) && { title: `Yields · rank among ${regions}`, html: `<div class="yield-grid">${yieldGrid(nation, st.yields, st.ranks, count)}</div>` },
      st.gdp != null && { title: "Regional accounts", html: `<div class="stat-row"><span>GDP · ${esc(st.gdp_year)}</span><b>${st.gdp?.toLocaleString("en-GB") ?? "–"} ALL</b></div><div class="stat-row"><span>GDP per resident · ${esc(st.gdp_year)}</span><b>${st.gdp_per_capita?.toLocaleString("en-GB") ?? "–"} ALL</b></div>` },
      Number.isFinite(st.gross_wage) && { title: "Qark wages · 2024", html: `<div class="stat-row"><span>Mean gross monthly wage</span><b>${moneyAmount(st.gross_wage,"ALL")}</b></div><a href="${esc(st.wageSourceUrl)}" target="_blank" rel="noopener">INSTAT · Regional Statistical Yearbook ↗</a>` },

      { title: "Municipalities · residents", html: cityRows },
      !hasEcon && { title: "Data", html: `<p class="muted">State statistics are not in this data build (states.json is missing).</p>` },
    ],
    foot: `${esc(nation.vintage)}. Ranks are among the ${count} ${regions} (1 = largest).`,
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      panel.querySelectorAll("[data-city]").forEach((b) => {
        b.onclick = () => {
          const c = ctx.cities.find((x) => x.id === b.dataset.city);
          if (c) ctx.onCity(c);
        };
      });
    },
  });
}
