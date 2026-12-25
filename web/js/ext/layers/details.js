// Site records use the same side panel and mobile bottom sheet as the city and qark inspectors.
import { esc, int, tonnes } from "../../format.js";
import { energyAmount, generationSeries } from "../plantGeneration.js";
import { showPanel, hidePanel } from "../../ui/infoPanel.js";
import { reportingCountry } from "./passengerReports.js";

const external = (url, text) => url && /^https?:\/\//.test(url)
  ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(text)} ↗</a>` : "";
const line = (label, value) => `<div class="stat-row"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;

export function siteKey(item) {
  if (item.kind === "route") {
    const r = item.data.route;
    return (r.kind === "passengers" ? "passengers:" : "route:") + r.a + ":" + r.b;
  }
  return item.kind+":"+item.data.id;
}

export function openSitePanel(app, item) {
  if (!item) return false;
  const d = item.data, kind = item.kind;
  let title = d.name, sub, table = "", links = [], notes = [];
  if (kind === "route") {
    const r = d.route, m = r.measurement;
    title = `${d.a.name} ⇄ ${d.b.name}`;
    sub = r.service_type;
    notes = ["The arc is a schematic connection between the named endpoints."];
    if (r.kind === "passengers") {
      title = `${d.a.short} ⇄ ${d.b.short}`;
      table = line("Year", m.year) + line("Airport pair", d.a.iata + " ⇄ " + d.b.iata);
      notes = ["Both flight directions combined. The endpoints are airports on the flight; passengers may connect elsewhere."];
      if (m.reports) {
        for (const report of m.reports) {
          const country = reportingCountry(report.reporting_country);
          table += line(country+" · passengers reported", int(report.passengers));
          links.push(external(report.data_url, "Eurostat · "+country+" observation"));
        }
        notes.unshift("Eurostat publishes different counts for this airport pair. Each reporting country’s figure is shown separately.");
      } else {
        table += line("Passengers carried", int(m.passengers)) + line("Reporting country", reportingCountry(m.reporting_country));
        links = [external(r.source_url,"Eurostat · air passengers"), external(m.data_url,"Exact airport-pair observation")];
      }
    } else if (m) {
      table = line("Freight on this pair", tonnes(m.tonnes)) + line("Year", m.year) +
        line(d.a.short+" → "+d.b.short, tonnes(m.ab_tonnes)) +
        line(d.b.short+" → "+d.a.short, tonnes(m.ba_tonnes));
      notes.unshift("Eurostat reports annual metric tonnes of freight and mail for the airport pair. The total covers both directions.");
      links = [external(r.source_url,"Eurostat · freight and mail"),external(m.data_url,"Filtered observations")];
    } else {
      table = line("Freight on this pair", tonnes(null));
      links = [external(r.source_url,"Service listing"),external(r.return_url,"Return service")];
      const lineObs = app.data.trade?.line_passengers?.find(obs => obs.service_a === r.a && obs.service_b === r.b);
      if (lineObs) {
        table += line("Recorded passengers · entire line, " + lineObs.year, int(lineObs.passengers));
        notes.push("This line total includes intermediate journeys. Fare-exempt passengers were unrecorded.");
        links.push(external(lineObs.source_url,"Trainkos · annual report, table 4.2.1"));
      }
    }
    links.push(external(d.a.url, d.a.name), external(d.b.url, d.b.name));
  } else if (kind === "port") {
    sub = "Seaport · annual cargo";
    table = line("Cargo handled", int(d.metric_tonnes)+" metric tonnes") + line("Year", d.year) + line("Rank among the four freight ports", d.rank);
    notes = [d.note,"Total for all destinations. Published to the nearest 100 tonnes."].filter(Boolean);
    links = [external(d.source_url, "INSTAT · Table 7"),external(d.url,"Port location")];
  } else if (kind === "airport") {
    sub = "Civil aerodrome";
    table = line("IATA code", d.id) + line("Map edition", "1 January 2026");
    links = [external(d.url,"OSM airport footprint")];
    if (Number.isFinite(d.passengers_total)) {
      table += line("Passengers served · "+d.year,int(d.passengers_total));
      notes = ["Annual airport total, both directions combined."];
      links.unshift(external(d.source_url,d.id === "TIA" ? "Tirana International Airport · traffic report" : "Civil Aviation Authority"));
    }
  } else if (kind === "wonder") {
    sub = d.detail;
    table = line("World Heritage component",d.metrics.unesco) + line("Year included",d.metrics.year);
    links = [external(d.url,"UNESCO component map"),external(d.register_url,"UNESCO DataHub record"),external(d.coordinates_url,"UNESCO nomination coordinates")];
  } else if (kind === "resource") {
    const type = app.w.resources?.typeById.get(d.type);
    sub = type?.name || "Economic site";
    table = line("Location", d.locationNote ? "See location note" : "OSM · January 2026");
    if (Number.isFinite(d.value)) {
      const label = d.capacityYear ? "Installed capacity · " + d.capacityYear : "Installed capacity";
      table += line(label, d.value.toLocaleString("en-US", {maximumFractionDigits:2}) + " " + (type?.unit || ""));
    }
    notes = [d.detail,d.locationNote].filter(Boolean);
    links = [external(d.url, "Mapped site"), external(d.locationEvidence, "Site location")];
    for (const obs of generationSeries(d)) {
      table += line(`${obs.publisher} · ${obs.year} · ${obs.basis}`, energyAmount(obs));
      links.push(external(obs.url, `${obs.publisher} ${obs.year} · ${obs.table}`));
    }
    if (d.source_url && d.source_url !== d.url) links.push(external(d.source_url,"Published indicator"));
  } else return false;
  const countries = kind==="route" ? d.route.countries : [d.country];
  if (countries?.length && !countries.includes(app.country)) app.setCountry?.(countries[0]);
  app.mapArt?.focusPassenger(d.route?.kind === "passengers" ? d.route : null);
  app.clearSelection();
  showPanel({
    kind: "site", stripe: "#c69b53", title, sub: esc(sub),
    sections: [{title:"Record", html:table+(notes.length ? `<p>${notes.map(note=>`<span>${esc(note)}</span>`).join(" ")}</p>` : "")}],
    foot:links.filter(Boolean).join(" · "), onClose:()=>{hidePanel(); app.hash.update();}, onPedia:()=>app.pedia.open("Sources"),
    wire(panel) {
      panel.dataset.siteKey = siteKey(item);
      panel.setAttribute("aria-label",title);
      panel.querySelector(".cp-kind").textContent = {port:"Port",airport:"Airport",wonder:"Wonder",resource:"Resource",
        route:d.route?.kind === "passengers" ? "Measured passengers" : d.route?.measurement ? "Measured freight" : "Commercial service"}[kind];
      panel.querySelector(".cp-close")?.focus({preventScroll:true});
    },
  });
  app.hash.update();
  return true;
}
