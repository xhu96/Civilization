// Commercial services, airport-pair freight, transport totals and routable road corridors.
import { esc } from "../core/util.js";
import { int } from "../core/fmt.js";
import { barList } from "../core/charts.js";
import { section, tiles, sourcesHtml } from "../core/view.js";
import { createTable } from "../core/table.js";
import { frameBox, focusPoint } from "../core/frame.js";
import { tonnes } from "../../../format.js";
import { reportingCountry, reportsFor } from "../../layers/passengerReports.js";

const pairKey = r => (r.kind === "passengers" ? "passengers:" : "") + `${r.a}:${r.b}`;

function source(parent, url, name) {
  if (!/^https?:\/\//.test(url)) return;
  const p = document.createElement("p");
  p.className = "adv-note";
  const a = document.createElement("a");
  a.className = "adv-link";
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.textContent = name+" ↗";
  p.append(a);
  parent.append(p);
}

export async function mount(ctx) {
  const {app, el, data, link} = ctx;
  const [trade, net] = await Promise.all([app.loadData("trade"), app.loadData("infrastructure")]);
  if (!trade || !net) {
    el.innerHTML = '<p class="adv-empty pad">Transport records are unavailable.</p>';
    return {};
  }
  const zones = new Map(trade.zones.map(z => [z.id,z]));
  const country = app.country || "AL";
  const inCountry = record => (record.countries || [record.country || "AL"]).includes(country);
  const routes = trade.routes.filter(inCountry);
  const freight = (trade.freight || []).filter(inCountry);
  const corridors = net.corridors.filter(inCountry);
  const airports = net.airports.filter(inCountry);
  const routeRows = routes.map((r) => {
    const a = zones.get(r.a), b = zones.get(r.b), m = r.measurement;
    return {key:pairKey(r), label:a.short+" ⇄ "+b.short, destination:b.short, code:b.iata, record:r,
      sub:m?.year, value:r.kind === "passengers" ? m.passengers : m?.tonnes,
      text:r.kind === "passengers" ? (m.reports ? "Separate reports" : int(m.passengers)) : m ? tonnes(m.tonnes) : "↗",
      color:r.kind === "freight" ? "#18a99a" : undefined};
  });
  const measuredRows = routeRows.filter(row=>row.record.kind === "freight")
    .sort((a,b)=>b.sub-a.sub || b.value-a.value);
  const passengerRows = routeRows.filter(row=>row.record.kind === "passengers").sort((a,b)=>b.value-a.value);
  const linePassengers = (trade.line_passengers || []).filter(inCountry);
  const serviceRows = routeRows.filter(row=>row.record.kind==="service");
  const ports = net.ports.filter(inCountry).map(p => ({
    key:p.id, label:p.name, text:int(p.metric_tonnes)+" t", value:p.metric_tonnes, color:"#5299bb", record:p,
  }));
  const total = ports.reduce((s,p)=>s+p.value,0);
  const traffic = airports.find(a=>Number.isFinite(a.passengers_total));
  el.insertAdjacentHTML("beforeend",tiles([
    ...(ports.length ? [{label:"Port cargo",value:(total/1e6).toFixed(2)+"M t",sub:"Four Albanian ports · 2025"}] : []),
    ...(traffic ? [{label:"Air passengers",value:(traffic.passengers_total/1e6).toFixed(2)+"M",sub:traffic.id+" · "+traffic.year}] : []),
    ...(passengerRows.length ? [{label:"Measured passenger pairs",value:String(passengerRows.length),sub:"Airports · Eurostat 2024"}] : []),
    ...(measuredRows.length ? [{label:"Measured freight pairs",value:String(measuredRows.length),sub:"Air freight and mail · Eurostat"}] : []),
    {label:"Passenger services",value:String(serviceRows.length),sub:"Documented terminal pairs"},
    {label:"Road connections",value:String(corridors.length),sub:"Between municipal centres"},
  ]));

  function routeList(title, note, rows) {
    const body = section(el,{title,note});
    const bars = barList(body,{rows,ariaLabel:title,onClick:selectRoute});
    const detail = document.createElement("div");
    detail.setAttribute("aria-live","polite");
    body.append(detail);
    return {bars, detail};
  }
  const measuredList = measuredRows.length ? routeList("Measured freight by airport pair",
    "Eurostat · annual tonnes of freight and mail in both directions. Each row shows its latest verified year.",measuredRows) : null;
  let passengerTable, passengerDetail;
  const differingDetails = new Map();
  if (passengerRows.length) {
    const hub = zones.get(passengerRows[0].record.a).iata;
    const single = passengerRows.filter(row => Number.isFinite(row.value));
    const differing = passengerRows.filter(row => row.record.measurement.reports);
    const observations = passengerRows.flatMap(row => reportsFor(row.record.measurement));
    const localReporters = new Set(observations.map(r => r.reporting_country));
    const allReporters = new Set(trade.routes.filter(r => r.kind === "passengers")
      .flatMap(r => reportsFor(r.measurement)).map(m => m.reporting_country));
    const coverage = differing.length ? `${observations.length} observations for ${passengerRows.length} airport pairs. The ranking covers the ${single.length} pairs with a single reported count.` :
      `${int(single.reduce((sum, row) => sum + row.value, 0))} passengers across ${passengerRows.length} airport pairs in both directions.`;
    const body = section(el,{title:"Air passengers by airport pair", kicker:hub+" · Eurostat 2024",
      note:`${coverage} ${localReporters.size} of the atlas’s ${allReporters.size} reporting countries recorded pairs with ${hub}. The map shows the five highest ranked pairs and any other pair you select.`});
    passengerTable = createTable(body,{caption:"Air passengers by airport pair",rows:single,rank:true,maxHeight:210,
      search:"Search airports or IATA codes",searchText:r=>r.destination+" "+r.code+" "+zones.get(r.record.b).name,
      columns:[
        {key:"destination",label:"Partner airport",align:"l",width:"minmax(0,1.8fr)",value:r=>r.destination},
        {key:"code",label:"IATA",align:"l",width:"44px",value:r=>r.code},
        {key:"value",label:"Passengers",value:r=>r.value,text:r=>int(r.value),bar:{max:single[0]?.value || 1,color:"rgba(154,123,201,.42)"}},
      ],sort:{key:"value",dir:"desc"},onClick:selectRoute});
    ctx.cleanup(()=>passengerTable.destroy());
    passengerDetail = document.createElement("div");
    passengerDetail.setAttribute("aria-live","polite");
    body.append(passengerDetail);
    if (differing.length) {
      const reports = section(el,{title:"Airport pairs with differing reports",
        note:"Eurostat publishes separate counts for these airports. Each reporting country’s observation is listed below."});
      for (const row of differing) {
        const pair = document.createElement("h4");
        pair.className = "adv-h4";
        pair.textContent = zones.get(row.record.b).name+" · "+hub+" ⇄ "+row.code;
        reports.append(pair);
        for (const m of row.record.measurement.reports) {
          source(reports,m.data_url,`${reportingCountry(m.reporting_country)} · ${int(m.passengers)} passengers · ${m.year}`);
        }
        const show = document.createElement("button");
        show.type = "button";
        show.className = "adv-mini";
        show.textContent = "Show "+hub+" ⇄ "+row.code+" on map";
        show.onclick = () => selectRoute(row);
        const detail = document.createElement("div");
        detail.setAttribute("aria-live","polite");
        reports.append(show, detail);
        differingDetails.set(row.key, detail);
      }
    }
  }
  const serviceList = routeList("Passenger services",
    "Published services between named terminals. Freight volumes are unknown on these pairs.",serviceRows);
  const tradeInitiallyOn = app.ui.mapToggles().find(t=>t.id==="trade")?.on;
  if (!tradeInitiallyOn) {
    app.ui.setMapToggle("trade",true);
    ctx.cleanup(()=>app.ui.setMapToggle("trade",false));
  }
  const flightsInitiallyOn = app.ui.mapToggles().find(t=>t.id==="passenger-flights")?.on;
  let selectedFlight = false;
  ctx.cleanup(()=>{
    if (app.hash.value("site")?.startsWith("passengers:")) return;
    if (selectedFlight && !flightsInitiallyOn) app.ui.setMapToggle("passenger-flights",false);
    app.mapArt?.focusPassenger(null);
  });
  function selectRoute(row) {
    const r = row.record, m = r.measurement, za = zones.get(r.a), zb = zones.get(r.b);
    const passenger = r.kind === "passengers";
    let detail;
    if (passenger) {
      detail = differingDetails.get(row.key) || passengerDetail;
      passengerTable.setSelected(m.reports ? null : new Set([row.key]));
      selectedFlight = true;
      app.ui.setMapToggle("passenger-flights",true);
    } else {
      const list = m ? measuredList : serviceList;
      detail = list.detail;
      list.bars.setSelected(row.key);
      app.ui.setMapToggle("trade",true);
    }
    app.mapArt?.focusPassenger(passenger ? r : null);
    link.hover(null);
    link.base(null);
    const a = za.anchor, b = zb.anchor;
    const beyond = b.cell === null;
    if (beyond) focusPoint(app,a.x,a.y,Math.max(0.29,app.cam.minScale));
    else frameBox(app,{x0:Math.min(a.x,b.x),x1:Math.max(a.x,b.x),
      y0:Math.min(a.y,b.y),y1:Math.max(a.y,b.y)},{pad:44, maxScale:1.2});
    const summary = m?.reports ? "The arc has a fixed width because the reporting countries publish different counts."
      : passenger ? `${int(m.passengers)} passengers carried in ${m.year} between ${za.iata} and ${zb.iata}, both directions combined.`
      : m ? `${tonnes(m.tonnes)} of freight and mail in ${m.year}, both directions combined.`
      : `${r.service_type}. Freight volume for this pair is unknown.`;
    detail.innerHTML = `<h4 class="adv-h4">${esc(row.label)}</h4><p class="adv-note">${esc(summary)}${beyond ? " The second terminal lies beyond the map frame." : ""}</p>`;
    if (!m?.reports) {
      source(detail,r.source_url,passenger ? "Eurostat · air passengers" : m ? "Eurostat · freight and mail" : "Published service");
      source(detail,m?.data_url ?? r.return_url,m ? "Filtered observations" : "Return service");
    }
    if (passenger) {
      const p = document.createElement("p"), a = document.createElement("a");
      a.className = "adv-link";
      a.href = "#country="+country+"&site="+encodeURIComponent(row.key);
      a.textContent = "Open airport-pair record on the map";
      p.append(a);
      detail.append(p);
    }
    return detail;
  }
  for (const observation of linePassengers) {
    const ra = zones.get(observation.service_a), rb = zones.get(observation.service_b);
    const body = section(el,{title:"Rail passengers on the line", kicker:observation.operator+" · "+observation.year,
      note:"Includes journeys between intermediate stations. The operator did not record passengers exempt from payment."});
    body.insertAdjacentHTML("beforeend",tiles([{label:ra.short+" ⇄ "+rb.short,value:int(observation.passengers),sub:"Recorded passengers · entire line"}]));
    source(body,observation.source_url,"Trainkos · annual report, table 4.2.1");
  }
  if (freight.length) {
    const body = section(el,{title:"Freight totals", kicker:"Published observations",
      note:"Totals for the named countries or operator."});
    const countryName = {AL:"Albania", XK:"Kosovo"};
    body.insertAdjacentHTML("beforeend",tiles(freight.map(r => r.scope === "country-pair" ? {
      label:`${countryName[r.origin]} exports to ${countryName[r.destination]}`, value:tonnes(r.tonnes),
      sub:`${r.year} · Country-to-country total`,
    } : {label:`${r.operator} freight`, value:tonnes(r.tonnes), sub:`${r.year} · Operator total, net tonnes`})));
    body.insertAdjacentHTML("beforeend",sourcesHtml(data,[...new Set(freight.map(r => r.source))]));
  }
  let portBars;
  if (ports.length) {
    const portBody = section(el,{title:"Cargo handled by port",kicker:"INSTAT · 2025",
      note:"Metric tonnes loaded and unloaded, across all destinations. Durrës includes MBM at Porto Romano."});
    portBars = barList(portBody,{rank:true,rows:ports,ariaLabel:"Port cargo ranking",
      onHover: row=>link.hover(row ? {cells:new Set([row.record.cell]),label:row.label} : null),
      onClick: row => {
        app.ui.setMapToggle("hubs",true);
        portBars.setSelected(row.key);
        focusPoint(app,row.record.x,row.record.y,1.35);
        link.base({cells:new Set([row.record.cell]),label:row.label});
      }});
    source(portBody,ports[0]?.record.source_url,"INSTAT · Transporti në shifra 2025, table 7");
  }
  const roadBody = section(el,{title:"Road connections",kicker:"OSM network · January 2026",
    note:"Each distance follows a public motor-road path. Select a connection to see its mapped corridor."});
  const roadTable = createTable(roadBody,{
    caption:"Road corridors",rows:corridors,rowKey:r=>r.id,search:"Find a road connection…",maxHeight:236,
    columns:[{key:"name",label:"From – to",align:"l",width:"minmax(0,2.2fr)"},
      {key:"road",label:"Road",align:"l",text:r=>r.road || "—"},
      {key:"km",label:"km",text:r=>r.km.toFixed(1)}],
    onClick: r=>{
      app.ui.setMapToggle("roads",true);
      roadTable.setSelected(new Set([r.id]));
      link.hover(null);
      link.base({cells:new Set(r.cells),label:r.name});
      link.frame();
    }});
  ctx.cleanup(()=>roadTable.destroy());
  const railBody = section(el,{title:"Railways and airports",note:net.rules.rail});
  const airportBars = barList(railBody,{rows:airports.map(a=>({key:a.id,label:a.city,text:a.id,record:a})),
    ariaLabel:"Civil airports",onClick:r=>{
      app.ui.setMapToggle("hubs",true);
      airportBars.setSelected(r.key);
      focusPoint(app,r.record.x,r.record.y,1.35);
      airportDetail.replaceChildren();
      if (Number.isFinite(r.record.passengers_total)) {
        const p = document.createElement("p");
        p.className = "adv-note";
        p.textContent = int(r.record.passengers_total)+" passengers served at "+r.record.id+" in "+r.record.year+". Both directions combined.";
        airportDetail.append(p);
        source(airportDetail,r.record.source_url,r.record.id === "TIA" ? "Tirana International Airport · traffic report" : "Civil Aviation Authority");
      }
      source(airportDetail,r.record.url,"Mapped airport");
    }});
  const airportDetail = document.createElement("div");
  airportDetail.setAttribute("aria-live","polite");
  railBody.append(airportDetail);
  const catalogue = [country==="XK"?"osm_kosovo":"osm_albania",
    ...(ports.length?["instat_ports","limion_port"]:[]),...(traffic?[traffic.source || "caa_prn_2025"]:[]),
    ...(passengerRows.length?["ourairports_locations"]:[]),...linePassengers.map(r=>r.source),
    ...passengerRows.flatMap(row => (row.record.measurement.reports || []).map(m => m.source)),
    ...routes.map(r=>r.source),...(routes.some(r=>r.return_url)?["prishtina_bus"]:[])];
  el.insertAdjacentHTML("beforeend",sourcesHtml(data,[...new Set(catalogue)]));
  return {
    onMapHover(e) {
      const route = e.item?.kind === "route" ? e.item.data.route : null;
      serviceList.bars.setHot(route?.kind==="service" ? pairKey(route) : null);
      measuredList?.bars.setHot(route?.kind==="freight" ? pairKey(route) : null);
      passengerTable?.setHot(route?.kind==="passengers" ? pairKey(route) : null,false);
      portBars?.setHot(e.item?.kind === "port" ? e.item.data.id : null);
    },
    onMapClick(e) {
      if (e.item?.kind !== "route") return false;
      const row = routeRows.find(row=>row.key === pairKey(e.item.data.route));
      if (!row) return false;
      selectRoute(row).scrollIntoView({block:"nearest"});
      return true;
    },
  };
}
