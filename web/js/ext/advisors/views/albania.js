// Albanian indicators in USciv's original council, linked bar charts and table components.
import { esc } from "../core/util.js";
import { fmtValue, int, count3, pct } from "../core/fmt.js";
import { section, tiles, segmented, lensButton, sourcesHtml } from "../core/view.js";
import { barList } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { rowsHighlight } from "../core/data.js";
import { focusPoint } from "../core/frame.js";
import { energyAmount, generationSeries } from "../../plantGeneration.js";
import { regionalEmployment } from "./regionalEmployment.js";
import { money, moneyAmount } from "../../../format.js";

const measures = {
  economy: [
    ["states","y_gold","Regional GDP","gdp"],
    ["states","gdp_pc","GDP per resident","gdp_pc"],
    ["counties","production","Goods-producing enterprises","production"],
    ["counties","employment_rate","Employment rate","employment_rate"],
    ["counties","unemployment","Unemployment rate","unemployment"],
    ["counties","employed","Employed residents",null],
    ["counties","participation","Labour force participation",null],
    ["states","qark_gross_wage","Gross wages by qark",null],
    ["counties","gross_wage","Municipal gross wages","gross_wage"],
    ["counties","declared_wage","Declared pay by municipality","declared_wage"],
  ],
  people: [
    ["counties","population","Usual residents","density"],
    ["counties","children","Children aged 0–14","children"],
    ["counties","seniors","Residents aged 65+","seniors"],
  ],
  knowledge: [
    ["counties","education","Tertiary education · share","education"],
    ["states","y_science","Tertiary education · residents","education"],
  ],
};

function statistics(ctx) {
  const {el,app,data,advisor,link}=ctx;
  const choices=measures[advisor.id].filter(([level,key]) => data.levels[level].rows.some(r=>Number.isFinite(r.v[key])));
  const defs = advisor.id==="people" ? [{label:"Residents", value:count3(data.nat.population), sub:`${data.nat.countryName || "Albania"} · Census ${data.nat.censusYear || 2023}`}] :
    app.data.nation.yields.filter(y => (advisor.id==="knowledge"?["science"]:["gold","production"]).includes(y.key))
      .map(y => ({label:y.label,
        value:y.key === "gold" ? money(data.nat.yields.gold, data.nat.gdpUnit) :
          y.key === "production" ? int(data.nat.yields.production) : count3(data.nat.yields[y.key]),
        sub:y.key === "gold" ? String(y.year) : `${y.unit} · ${y.year}`,color:y.color}));
  el.insertAdjacentHTML("beforeend",tiles(defs));
  if (advisor.id === "economy" && data.nat.incomeAndPay?.length) {
    const annual = section(el,{title:"National wages and income",note:"Municipal disposable income is unknown."});
    for (const obs of data.nat.incomeAndPay) {
      annual.insertAdjacentHTML("beforeend",`<p class="adv-note"><b>${esc(obs.label)} · ${moneyAmount(obs.value,obs.currency)}</b>
        <br>${esc(obs.period)} · <a href="${esc(obs.url)}" target="_blank" rel="noopener">Source ↗</a></p>`);
    }
  }
  if (advisor.id === "economy" && app.country === "AL") regionalEmployment(ctx);
  if (advisor.id === "economy" && data.nat.enterprisesBySection) {
    const series = data.nat.enterprisesBySection;
    const names = {B:"Mining and quarrying", C:"Manufacturing", D:"Electricity and gas", E:"Water and waste", F:"Construction"};
    const body = section(el, {title:"Goods-producing enterprises", kicker:"Kosovo · 2024", note:"National count of active enterprises in the five NACE sections used for Production."});
    barList(body, {rows:Object.entries(series).map(([key,value]) => ({key,label:names[key],value,text:int(value)})), ariaLabel:"Active enterprises by NACE section"});
    body.insertAdjacentHTML("beforeend", sourcesHtml(data, ["ask_production"]));
  }
  const labour = advisor.id === "economy" ? data.nat.labour : null;
  if (labour) {
    el.insertAdjacentHTML("beforeend", tiles([
      {label:"Employed residents",value:int(labour.employed),sub:"ReKos 2024 · ages 15–64"},
      {label:"Unemployment rate",value:pct(labour.unemployment,1),sub:"Share of the labour force"},
    ]));
  }
  const regional = advisor.id === "economy" && app.country === "XK" && app.regionalGDP
    ? regionalEconomy(ctx, { activate: !app.state.lens }) : null;
  if (!choices.length) {
    const note=section(el,{title:data.nat.countryName,note:"Regional and municipal observations for this indicator are unavailable."});
    note.insertAdjacentHTML("beforeend",sourcesHtml(data,data.nation.yields.filter(y=>["gold","production"].includes(y.key)&&y.source).map(y=>y.source)));
    return regional || {};
  }
  const host=section(el,{title:labour ? "Municipal labour market" : "Rankings",note:"Hover a row to find it on the map. Select a place to open its dossier."});
  const bar=document.createElement("div");
  const notes=document.createElement("div");
  const tabs=document.createElement("div");
  host.append(tabs,bar,notes);
  let current, chart;
  function draw(index) {
    const [level,key,label,lensId]=choices[index];
    const pay = ["gross_wage","qark_gross_wage","declared_wage"].includes(key);
    current=data.levels[level];
    const field=current.field(key);
    bar.replaceChildren();
    notes.replaceChildren();
    const rows=current.rows.filter(r=>Number.isFinite(r.v[key])).sort((a,b)=>b.v[key]-a.v[key]).slice(0,12);
    const lens=app.lensById.get(lensId);
    const caption=document.createElement("p");
    caption.className="adv-note";
    caption.textContent=field?.description || lens?.description || label;
    bar.append(caption);
    chart=barList(bar,{rank:true,rows:rows.map(row=>({key:row.key,row,label:row.name,sub:current.noun,value:row.v[key],
      text:pay ? moneyAmount(row.v[key],field.unit) : fmtValue(field?.format,row.v[key],field?.unit),color:advisor.color})),
      onHover:r=>link.hover(r?rowsHighlight(current,[r.row]):null),onClick:r=>current.focus(r.row, pay ? "economy" : labour ? "workforce" : undefined)});
    const btn=lensButton(app,lensId);
    if (btn) notes.append(btn);
    notes.insertAdjacentHTML("beforeend",sourcesHtml(data,[field?.source,lens?.sourceByCountry?.[app.country] || lens?.source,
      ...(lens?.relatedSources || [])].filter(Boolean)));
  }
  const initial = Math.max(0, choices.findIndex(choice => choice[3] === app.state.lens?.id));
  segmented(tabs,{label:"Indicator",value:String(initial),options:choices.map((x,i)=>({value:String(i),label:x[2]})),onChange:id=>draw(+id)});
  draw(initial);
  return {onMapHover:h=>{
    chart?.setHot(current.rowAtCell(h.cell)?.key);
    regional?.onMapHover(h);
  }};
}

function regionalEconomy(ctx, { activate }) {
  const {el, app, data, link} = ctx;
  const accounts = app.regionalGDP;
  const lensId = year => `xk-gdp-${year}`;
  const currentLens = app.state.lens;
  let year = currentLens?.source === accounts.source ? currentLens.year : accounts.years.at(-1);
  const body = section(el, {title:"GDP by ASK statistical region", kicker:"Regional accounts · experimental estimates",
    note:"GDP at current prices, in euro. Select a region to locate it on the map. The boundaries follow ASK’s groupings of the 38 municipalities."});
  const yearTabs = segmented(body, {label:"GDP year", value:year,
    options:accounts.years.map(value => ({value, label:String(value)})),
    onChange:value => { year = value; ctx.setLens(lensId(year)); draw(); }});
  const chartHost = document.createElement("div");
  const reconciliation = document.createElement("p");
  reconciliation.className = "adv-note";
  body.append(chartHost, reconciliation);
  body.insertAdjacentHTML("beforeend", sourcesHtml(data, [accounts.source]) +
    `<p class="adv-note"><a class="adv-link" href="${esc(accounts.geographyUrl)}" target="_blank" rel="noopener">ASK region membership · tables 1–2 ↗</a></p>`);

  const geography = app.lensById.get(lensId(year)).geography;
  const byState = new Map(accounts.regions.map(region => [region.stateIndex, region]));
  const cells = new Map(accounts.regions.map(region => [region.id, new Set()]));
  geography.owner.forEach((state, cell) => {
    const region = byState.get(state);
    if (region) cells.get(region.id).add(cell);
  });
  const highlight = region => ({cells:cells.get(region.id), label:region.name + " statistical region"});
  let chart, selected;
  const select = region => {
    if (app.state.lens?.id !== lensId(year)) ctx.setLens(lensId(year));
    selected = region.id;
    chart.setSelected(selected);
    link.hover(null);
    link.base(highlight(region));
    link.frame();
  };
  function draw() {
    const index = accounts.years.indexOf(year);
    const rows = accounts.regions.map(region => {
      const euros = region.gdp[index] * 1000;
      return {key:region.id, label:region.name, value:euros, text:moneyAmount(euros,"EUR"), region};
    }).sort((a,b) => b.value - a.value);
    chartHost.replaceChildren();
    chart = barList(chartHost, {rows, selected, rank:true, ariaLabel:`${year} GDP by statistical region`,
      onHover:row => link.hover(row ? highlight(row.region) : null), onClick:row => select(row.region)});
    const difference = accounts.differenceThousands[index] * 1000;
    reconciliation.hidden = !difference;
    reconciliation.textContent = difference ? `The regional rows sum to ${moneyAmount(Math.abs(difference),"EUR")} below the national row in ASK’s table 5.` : "";
  }
  ctx.on("lens", lens => {
    if (lens?.source !== accounts.source || lens.year === year) return;
    year = lens.year;
    yearTabs.set(year);
    draw();
  });
  if (activate) ctx.setLens(lensId(year));
  draw();
  return {onMapHover:hit => chart.setHot(byState.get(geography.owner[hit.cell])?.id)};
}

function energy(ctx) {
  const {el,app,data,link}=ctx;
  const capacity = value => Number.isFinite(value) ? value.toLocaleString("en-US",{maximumFractionDigits:2}) : "—";
  const sites = data.items.filter(r => (r.country || "AL") === app.country);
  const rated = sites.filter(r => data.typeById.get(r.type)?.unit === "MW" && Number.isFinite(r.value));
  const withOutput = sites.filter(r => generationSeries(r).some(obs => obs.year === 2025));
  el.insertAdjacentHTML("beforeend",tiles([
    {label:"Installed capacity",value:capacity(rated.reduce((sum,r)=>sum+r.value,0)) + " MW",sub:rated.length+" mapped plants with a rating"},
    {label:"Generation records",value:int(withOutput.length),sub:"Mapped plants with 2025 output"},
  ]));
  const body=section(el,{title:"Economic sites",note:"The energy column shows 2025 electricity generation in MWh. Select a plant for the published unit, measurement basis and source."});
  const types=[...data.typeById.values()].filter(t=>sites.some(r=>r.type===t.id));
  const ctl=document.createElement("div"), list=document.createElement("div"), detail=document.createElement("div");
  detail.className="adv-sources";
  detail.setAttribute("aria-live","polite");
  body.append(ctl,list,detail);
  function show(row) {
    link.base({cells:new Set([row.cell]),label:row.name});
    focusPoint(app,row.x,row.y,1.5);
    const observations = generationSeries(row).map(obs =>
      `<p><b>${esc(energyAmount(obs))}</b> · ${esc(obs.basis)} · <a href="${esc(obs.url)}" target="_blank" rel="noopener">${esc(obs.publisher)} ${esc(obs.year)} · ${esc(obs.table)} ↗</a></p>`);
    detail.innerHTML = `<b>${esc(row.name)}</b><p>${esc(row.detail || "")}</p>${observations.join("")}
      <a href="${esc(row.source_url || row.url)}" target="_blank" rel="noopener">Site data ↗</a>`;
  }
  const tbl=createTable(list,{rank:false,search:"Find a site",columns:[
    {key:"name",label:"Site",align:"l"},{key:"kind",label:"Type",align:"l",hideBelow:420},
    {key:"value",label:"MW",text:r=>capacity(r.value)}, {key:"output",label:"2025 MWh",text:r=>int(r.output)}],
    rowKey:r=>r.id,rows:[],sort:{key:"output",dir:"desc"},
    onHover:r=>link.hover(r?{cells:new Set([r.cell]),label:r.name}:null),onClick:show});
  function filter(id) {
    ctx.setResourceFilter(id==="all"?null:{types:new Set([id])});
    tbl.setRows(sites.filter(r=>id==="all" || r.type===id).map(r=>({...r,kind:data.typeById.get(r.type)?.name,
      output:generationSeries(r).find(obs=>obs.year===2025)?.mwh ?? null})));
    detail.replaceChildren();
  }
  ctx.setShowResources(true);
  segmented(ctl,{label:"Resource type",value:"all",options:[{value:"all",label:"All"},...types.map(t=>({value:t.id,label:t.name}))],onChange:filter});filter("all");
  const sourceIds = app.country==="XK" ? ["ero_generation_2025","ask_generation_2025","ask_energy_2024","osm_kosovo"] : ["ere_generation_2025","kesh_drin","osm_albania"];
  const note = app.country === "XK"
    ? "The 2025 column uses ERO. The plant record also shows ASK’s annual balance where available. The two sources publish different values."
    : "Drin plants report gross generation rounded to whole GWh. ERE gives other matched plant rows in MWh. A blank means that the table supplies no separate plant figure.";
  el.insertAdjacentHTML("beforeend",sourcesHtml(data,sourceIds,[note]));
  return {destroy:()=>tbl.destroy()};
}

async function culture(ctx) {
  const {el,app,data,link}=ctx;
  const records=await app.loadData("wonders");
  const sites=(records?.wonders || []).filter(s=>(s.country || "AL")===app.country);
  const y=data.nation.yields.find(y=>y.key==="culture");
  const visits = data.nat.yields.culture;
  const galleryCoverage = app.country === "XK"
    ? `${y?.coverageLabel || "ASK gallery table"} · ${y?.year || 2024}`
    : "Public heritage institutions · 2025";
  el.insertAdjacentHTML("beforeend", tiles([
    {label: "Cultural visits", value: app.country === "XK" ? int(visits) : count3(visits),
      sub: visits == null ? "National series unavailable" : galleryCoverage},
    {label: "Heritage sites", value: String(sites.length), sub: "Mapped components"},
  ]));
  const s=section(el,{title:"World Heritage",note:"Select a site to see its location. The source for each mapped component is linked below."});
  for (const site of sites) {
    const btn=document.createElement("button");
    btn.className="city-row";btn.innerHTML=`<span class="cr-name">${esc(site.name)}</span><span class="cr-pop">${esc(site.metrics.year)}</span><span>›</span>`;
    btn.onclick=()=>{link.base({cells:new Set([site.cell]),label:site.name});focusPoint(app,site.x,site.y,1.5);};
    btn.onmouseenter=()=>link.hover({cells:new Set([site.cell]),label:site.name});btn.onmouseleave=()=>link.hover(null);s.append(btn);
    const decision = site.decisionUrl ? ` · <a href="${esc(site.decisionUrl)}" target="_blank" rel="noopener">Inclusion decision ↗</a>` : "";
    s.insertAdjacentHTML("beforeend",`<p class="adv-note adv-heritage-links">${esc(site.detail)}
      <a href="#country=${esc(app.country)}&amp;site=wonder:${encodeURIComponent(site.id)}">Site details</a> ·
      <a href="${esc(site.url)}" target="_blank" rel="noopener">UNESCO map ↗</a>${decision}</p>`);
  }
  const notes = [esc(y?.description || "")];
  if (y?.revisionUrl) {
    notes.push(`<a href="${esc(y.revisionUrl)}" target="_blank" rel="noopener">ASK Culture Statistics 2025 · table 2 ↗</a>`);
  }
  el.insertAdjacentHTML("beforeend",sourcesHtml(data,[y?.source,...new Set(sites.map(s=>s.source))].filter(Boolean),notes));
  return {};
}

export function mount(ctx) {
  if (ctx.advisor.id==="energy") return energy(ctx);
  if (ctx.advisor.id==="culture") return culture(ctx);
  return statistics(ctx);
}
