// INSTAT's annual Labour Force Survey reports employed residents by qark.
import { int } from "../core/fmt.js";
import { barList } from "../core/charts.js";
import { section, segmented, selectBox, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";

export function regionalEmployment(ctx, agricultureOnly = false) {
  const {app, data, el, link} = ctx;
  const national = data.nat.employmentBySector;
  if (!national) return;
  const level = data.levels.states;
  const body = section(el, {
    title: agricultureOnly ? "Agricultural employment by qark" : "Employment by qark",
    note: "INSTAT Labour Force Survey estimates for residents aged 15 and over. Select a qark to open its dossier.",
  });
  let year = "2025";
  let sector = agricultureOnly ? "agriculture" : "total";
  const options = [["total","All sectors"],["agriculture","Agriculture"],["industry","Industry"],["services","Services"]];
  const control = document.createElement("div");
  const summary = document.createElement("p");
  const bars = document.createElement("div");
  summary.className = "adv-note";
  body.append(control, summary, bars);
  function draw() {
    summary.textContent = `Albania · ${int(national[year][sector])} employed in ${year}`;
    const rows = level.rows.map(row => {
      const value = app.data.states[row.ref].employmentBySector[year][sector];
      return {key:row.key, label:row.name, value, text:int(value), row};
    }).sort((a,b) => b.value - a.value);
    bars.replaceChildren();
    barList(bars, {rows, rank:true, ariaLabel:`${year} ${sector} employment by qark`,
      onHover:item => link.hover(item ? rowsHighlight(level, [item.row]) : null),
      onClick:item => level.focus(item.row)});
  }
  segmented(control, {label:"Survey year", value:year, options:Object.keys(national).map(y => ({value:y,label:y})),
    onChange:value => {year = value; draw();}});
  if (!agricultureOnly) selectBox(control, {label:"Sector", value:sector,
    options:options.map(([value,label]) => ({value,label})), onChange:value => {sector = value; draw();}});
  draw();
  body.insertAdjacentHTML("beforeend", sourcesHtml(data, ["instat_regional_employment"]));
}
