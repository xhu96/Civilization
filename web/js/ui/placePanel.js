import { esc, int } from "../format.js";
import { showPanel, sourceNoteHtml, settlementHistoryHtml } from "./infoPanel.js";
import { populationReviewHtml, settlementLabel } from "./populationReview.js";

function populationHtml(place, seat, population) {
  const review = place.populationReview;
  const row = `<div class="stat-row" data-place-residents><span>${settlementLabel(review)}</span><b>${population ? int(population.residents) : "—"}</b></div>`;
  if (!population) return `${row}<p>${place.populationHistory?.length ? `Census ${esc(seat.censusYear)} · ` : ""}Separate census count not linked.</p>`;
  const name = `<div class="stat-row"><span>ASK census name</span><b>${esc(population.name)}</b></div>`;
  if (review) return row + name + populationReviewHtml(review);
  return `${row}${name}
    <p class="muted" data-place-census><a href="${esc(population.url)}" target="_blank" rel="noopener">ASK ${esc(population.year)} · Municipality settlement table ↗</a></p>
    ${seat.estimated ? '<p class="muted">Residents enumerated in the regular census. ASK municipal population estimates are excluded.</p>' : ""}`;
}

export function openPlacePanel(entry, ctx) {
  const { place, seat, population } = entry;
  const country = seat.country === "XK" ? "Kosovo" : "Albania";
  const label = {village: "Village", town: "Town", city: "City"}[place.type] || "Settlement";
  const aliases = place.aliases?.filter(a => a !== place.name);
  showPanel({
    kind: "place", kindLabel: label, stripe: "#b79b62", title: place.name, sub: esc(seat.full),
    sections: [
      {title: "Location", html: `<div class="stat-row"><span>Coordinates</span><b>${place.lat.toFixed(5)}° N, ${place.lon.toFixed(5)}° E</b></div>
        ${place.formerUnit ? `<div class="stat-row"><span>Former commune in OSM</span><b>${esc(place.formerUnit)}</b></div>` : ""}
        ${aliases?.length ? `<p>${aliases.map(esc).join(" · ")}</p>` : ""}`},
      {title: "Population", html: populationHtml(place, seat, population)},
      population?.identity && {title: "Settlement identification", html:
        `<p class="muted" data-place-census>${sourceNoteHtml(population.identity.note, population.identity.sources)}</p>`},
      place.populationHistory?.length && {title: "Historical settlement population",
        html: settlementHistoryHtml(place.populationHistory)},
      {title: "Municipality", html: `<button class="city-row" data-place-seat="${esc(seat.id)}">${esc(seat.municipality)} · ${country} ›</button>`},
    ],
    foot: `<a href="https://www.openstreetmap.org/node/${encodeURIComponent(place.id.slice(4))}" target="_blank" rel="noopener">Mapped point ↗</a> · 1 Jan 2026 · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>`,
    onClose: ctx.onClose, onPedia: ctx.onPedia,
    wire(panel) { panel.querySelector("[data-place-seat]").onclick = () => ctx.onCity(seat); },
  });
}

/** The pointer tip stays on the observed settlement coordinates at every scale. */
export function drawPlacePin(ctx, cam, point) {
  if (!point) return;
  const [x, y] = cam.toScreen(point.x, point.y);
  ctx.save();
  ctx.translate(x, y);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.bezierCurveTo(-2, -5, -8, -10, -8, -15);
  ctx.arc(0, -15, 8, Math.PI, 0);
  ctx.bezierCurveTo(8, -10, 2, -5, 0, 0);
  ctx.closePath();
  ctx.fillStyle = "#392821";
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = "#eed397";
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, -15, 3, 0, Math.PI * 2);
  ctx.fillStyle = "#eed397";
  ctx.fill();
  ctx.restore();
}
