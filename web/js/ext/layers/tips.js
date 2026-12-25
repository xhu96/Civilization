// Each tooltip describes the actual observation and its geographic scope.
import { esc, int, tonnes } from "../../format.js";
import { reportingCountry } from "./passengerReports.js";

const muted = (s) => `<span class="muted">${esc(s)}</span>`;
export const tips = {
  port(p) {
    return [`<b>${esc(p.name)}</b>`, `Cargo handled · <b>${int(p.metric_tonnes)} t</b> (${esc(p.year)})`,
      muted("INSTAT · port total across all routes"), p.note ? muted(p.note) : ""].filter(Boolean).join("<br>");
  },
  airport(a) {
    return [`<b>${esc(a.id)} · ${esc(a.name)}</b>`, muted("Mapped civil aerodrome · OpenStreetMap, January 2026"), Number.isFinite(a.passengers_total) ? int(a.passengers_total)+" passengers served · "+a.year : ""].filter(Boolean).join("<br>");
  },
  wonder(w) {
    return [`<b>${esc(w.name)}</b>`, esc(w.detail), muted(`UNESCO World Heritage · ${w.metrics.unesco} · ${w.metrics.year}`)].join("<br>");
  },
  route(rt) {
    const m = rt.route.measurement;
    if (rt.route.kind === "passengers" && m.reports) return [
      `<b>${esc(rt.a.short)} ⇄ ${esc(rt.b.short)}</b>`,
      ...m.reports.map(r => `${esc(reportingCountry(r.reporting_country))} · ${int(r.passengers)} passengers`),
      muted(`Eurostat · ${m.year} · separate reports`),
    ].join("<br>");
    if (rt.route.kind === "passengers") return [`<b>${esc(rt.a.short)} ⇄ ${esc(rt.b.short)}</b>`,
      `${int(m.passengers)} passengers · ${esc(m.year)}`, muted("Eurostat · both flight directions")].join("<br>");
    return [`<b>${esc(rt.a.name)} ⇄ ${esc(rt.b.name)}</b>`, esc(rt.route.service_type),
      muted(m ? `${tonnes(m.tonnes)} · ${m.year} · Eurostat` : "Documented service · freight volume unavailable")].join("<br>");
  },
};
