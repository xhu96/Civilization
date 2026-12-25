import { css } from "../color.js";
import { esc, int } from "../format.js";
import { isCapital } from "../world.js";
import { yieldGrid, showPanel, hidePanel, sourceNoteHtml, settlementHistoryHtml } from "./infoPanel.js";
import { populationReviewHtml, settlementLabel } from "./populationReview.js";

/**
 * ctx: {w, nation, onClose, onPedia, onState(stateIndex)}
 */
export function openCityPanel(city, ctx) {
  const { w, nation } = ctx;
  const historical = city.historicalPopulation;
  const unavailable = city.populationHistory?.length ? `Census ${city.censusYear} · Separate count unavailable` : "Separate count unavailable";
  const geography = city.seatGeography;
  const missing = city.missingPopulationNote;
  const kosovo = city.country === "XK";
  const review = city.populationReview;
  const countSource = city.populationSourceUrl
    ? `<a target="_blank" rel="noopener" href="${esc(city.populationSourceUrl)}">${kosovo ? "Enumerated settlement" : "Urban unit"} · Census ${city.censusYear} ↗</a>`
    : `<small>${esc(unavailable)}</small>`;
  const municipality = esc(city.municipality) + " Municipality";
  const owner = city.cell != null ? w.raw.owner[city.cell] : -1;
  const col = css(w.stateColor[owner] || [190, 190, 190]);

  // The city's states as links to their state panels.
  const states = (city.states || [])
    .map((abbr) => ({ abbr, i: w.raw.states.findIndex((s) => s.abbr === abbr) }))
    .map(({ abbr, i }) => (i >= 0 && ctx.onState
      ? `<button class="chip" data-state="${i}" title="Open ${esc(w.raw.states[i].name)}">${esc(w.raw.states[i].name)} ${kosovo ? "District" : "County"}</button>`
      : `<span class="chip">${esc(abbr)}</span>`))
    .join("");

  showPanel({
    kind: "city",
    stripe: col,
    title: city.name,
    titleHtml: `${isCapital(city) ? `<span class="cap" title="National capital">★</span> ` : ""}${esc(city.name)}`,
    sub: `${esc(city.full || "")}${states ? `<div class="chips">${states}</div>` : ""}`,
    headExtra: `<div class="cp-pop">${settlementLabel(review)} <b>${int(city.population)}</b></div>${review ? "" : countSource}`,
    sections: [
      review && {title: "Population sources", html:
        `${review.name !== city.name ? `<div class="stat-row"><span>ASK census name</span><b>${esc(review.name)}</b></div>` : ""}${populationReviewHtml(review)}`},
      geography && {title: geography.label, html: `<p data-seat-geography>${sourceNoteHtml(geography.note, geography.sources)}</p>`},
      missing && {title: "Population sources", html: `<p data-population-note>${sourceNoteHtml(missing.text, missing.sources)}</p>`},
      historical && {title: `Historical census · ${historical.year}`, html: `<div class="stat-row"><span>Settlement residents</span><b>${int(historical.residents)}</b></div><a href="${esc(historical.url)}" target="_blank" rel="noopener">Census publication ↗</a>`},
      city.populationHistory?.length && {title: "Historical settlement population",
        html: settlementHistoryHtml(city.populationHistory)},
      city.isMunicipalSeat && {title: `${municipality} · Census ${city.censusYear}`, html: `<div class="stat-row"><span>Municipal residents</span><b>${int(city.municipal_population)}</b></div>${city.populationNote ? `<small>${esc(city.populationNote)}</small>` : ""}`},
      city.isMunicipalSeat && {title: "Municipal yields", html: `<div class="yield-grid">${yieldGrid(nation, city.yields)}</div>`},
      city.housing && {title:`Municipal housing · ${city.censusYear}`,html:`<div class="stat-row"><span>Occupied conventional dwellings</span><b>${int(city.housing.occupied_dwellings)}</b></div>
        <div class="stat-row"><span>Unoccupied conventional dwellings</span><b>${int(city.housing.unoccupied_dwellings)}</b></div>
        <a target="_blank" rel="noopener" href="${esc(city.housingSourceUrl)}">${kosovo ? "ASK · Dwelling use" : "INSTAT · table 2.20"} ↗</a>`},
      !city.isMunicipalSeat && {title:"Municipality",html:`<button class="city-row" data-seat="${esc(city.municipality_id)}">${municipality} ›</button>`},
    ],
    foot: `<a href="${esc(city.sourceUrl)}" target="_blank" rel="noopener">Settlement location ↗</a>${city.censusSourceUrl ? ` · <a href="${esc(city.censusSourceUrl)}" target="_blank" rel="noopener">Municipal census ↗</a>` : ""}`,
    onClose: ctx.onClose,
    onPedia: ctx.onPedia,
    wire(panel) {
      const seat = panel.querySelector("[data-seat]");
      if (seat) seat.onclick = () => ctx.onCity?.(ctx.cities.find(c => c.id === seat.dataset.seat));
      panel.querySelectorAll("[data-state]").forEach((b) => (b.onclick = () => ctx.onState(+b.dataset.state)));
    },
  });
}

export const closeCityPanel = hidePanel;
