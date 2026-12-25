// INSTAT Census 2023, prefecture reports table 2.20 and national table 32.
import { esc, colorScale, RAMPS } from "../core/util.js";
import { count3, int, pct } from "../core/fmt.js";
import { section, tiles, lensButton, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { referenceRentHtml } from "../../../ui/infoPanel.js";

export function mount({ app, data, el, link }) {
  const level = data.levels.counties;
  const n = data.nat.housing;
  if (!n || !level) {
    el.innerHTML = '<p class="adv-empty pad">Municipal dwelling counts are unavailable.</p>';
    return {};
  }
  const kosovo = app.country === "XK";
  const rows = level.rows.filter(r => r.v.dwellings > 0);
  el.insertAdjacentHTML("beforeend", tiles([
    { label: "Conventional dwellings", value: count3(n.dwellings), sub: `${data.nat.countryName || "Albania"} · Census ${data.nat.censusYear || 2023}` },
    { label: "Occupied", value: int(n.occupied_dwellings), sub: pct(n.occupied_dwellings/n.dwellings) + " occupied by usual residents" },
    { label: "Unoccupied", value: int(n.unoccupied_dwellings), sub: `Census ${data.nat.censusYear || 2023}` },
  ]));
  if (kosovo && Number.isFinite(n.secondary_dwellings) && Number.isFinite(n.other_resident_dwellings)) {
    el.insertAdjacentHTML("beforeend",`<p class="adv-note">ASK reports ${int(n.secondary_dwellings)} secondary or occasional dwellings and ${int(n.other_resident_dwellings)} used by people outside the resident census. These categories are counted separately from unoccupied dwellings.</p>`);
  }
  const capital = app.data.cities.find(c => c.country === app.country && c.referenceRent);
  if (capital) {
    const rents = section(el,{title:`City rent benchmarks · ${capital.name}`,kicker:String(capital.referenceRent.year),
      note:"Municipal median rents are unknown."});
    rents.insertAdjacentHTML("beforeend",referenceRentHtml(capital.referenceRent));
    const open = document.createElement("button");
    open.type = "button";
    open.className = "adv-mini";
    open.textContent = "Open City View";
    open.addEventListener("click",()=>level.focus(level.byKey.get(capital.id),"economy"));
    rents.append(open);
  }
  const graph = section(el, {
    title:"Housing stock and occupancy",
    note:"Each dot represents a municipality. Its position shows the dwelling count and the share occupied on census day. Larger dots indicate more residents. Select a dot to visit the municipality or drag across the chart to highlight a group.",
  });
  for (const [key, label] of [["housing_occupancy","Map occupancy"],["unoccupied_dwellings","Map unoccupied dwellings"]]) {
    const button = lensButton(app,key,label);
    if (button) graph.appendChild(button);
  }
  const tableHost = section(el, {title:"Municipal housing register",note:"Unoccupied dwellings include homes without a usual resident on census day. The count gives no indication of whether a property is offered for sale or rent."});
  const head = [{ key:"name",label:"Municipality",align:"l",value:r=>r.name,html:r=>`${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` }];
  const table = createTable(tableHost, {
    caption:"Conventional dwellings by municipality",rows,rank:true,search:"Find a municipality",sort:{key:"occupancy",dir:"desc"},
    columns:head.concat([
      {key:"total",label:"Dwellings",value:r=>r.v.dwellings,text:r=>int(r.v.dwellings)},
      {key:"empty",label:"Unoccupied",value:r=>r.v.unoccupied_dwellings,text:r=>int(r.v.unoccupied_dwellings)},
      {key:"occupancy",label:"Occupied %",value:r=>r.v.housing_occupancy,text:r=>pct(r.v.housing_occupancy)},
    ]),
    onClick:r=>level.focus(r),onHover:r=>{link.hover(r?rowsHighlight(level,[r]):null);scatter.setHot(r?.key || null);},
  });
  const colour = colorScale({type:"seq",domain:[0.25,0.9],ramp:RAMPS.heat});
  const scatter = createScatter(graph, {
    height:275,points:rows.map(r=>({key:r.key,row:r,x:r.v.dwellings,y:r.v.housing_occupancy,
      s:r.v.population,c:r.v.housing_occupancy,label:r.name,sub:r.sub})),
    x:{label:"Conventional dwellings (log scale)",fmt:count3,log:true},y:{label:"Occupied share",fmt:v=>pct(v,0)},
    size:{label:"Municipal residents",fmt:int,min:2,max:15},color:colour,colorLabel:"Occupancy",colorFmt:pct,
    labels:rows.filter(r=>r.v.dwellings>=45000).map(r=>r.key),
    onHover:p=>{link.hover(p?rowsHighlight(level,[p.row]):null);table.setHot(p?.key || null,false);},
    onClick:p=>level.focus(p.row),
    onBrush:set=>{
      table.setSelected(set);
      const selected=rows.filter(r=>set?.has(r.key));
      link.base(selected.length?rowsHighlight(level,selected,{dim:true}):null);
    },
  });
  el.insertAdjacentHTML("beforeend",sourcesHtml(data,[data.nat.housingSource || "instat_housing"]));
  return {
    onMapHover:h=>{const key=level.rowAtCell(h.cell)?.key || null;table.setHot(key,false);scatter.setHot(key);},
    destroy(){scatter.destroy?.();table.destroy?.();},
  };
}
