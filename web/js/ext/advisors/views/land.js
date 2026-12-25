// Land advisor: land cover, crop production and agricultural land available to households.
import { esc, fin, ratio } from "../core/util.js";
import { pct, int, count3 } from "../core/fmt.js";
import { shareBar, barList, donut, smallMultiples } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { section, tiles, segmented, selectBox, lensButton, sourcesHtml, topBy, frameBtn } from "../core/view.js";
import { LAND_KEYS, LAND_LABEL, LAND_COLOR, rowsHighlight } from "../core/data.js";
import { regionalEmployment } from "./regionalEmployment.js";
import { tonnes } from "../../../format.js";

const LENS_OF = { forest: "forest", crop: "farmland", pasture: "farmland", developed: "developed" };

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const w = app.w;
  const P = w.raw.pct;
  const owner = w.raw.owner;
  const { states, counties } = data.levels;
  if (!P) {
    el.innerHTML = `<p class="adv-empty pad">world.json has no land-cover shares.</p>`;
    return {};
  }

  // --- national shares and dominant cover per hex ---------------------------------------------------------------
  const sums = Object.fromEntries(LAND_KEYS.map((k) => [k, 0]));
  const dominant = new Map(LAND_KEYS.map((k) => [k, []]));
  let cells = 0;
  for (let i = 0; i < w.grid.size; i++) {
    if (owner[i] < 0 || (w.raw.states[owner[i]].country || "AL") !== app.country) continue;
    let tot = 0, best = null, bv = 0;
    for (const k of LAND_KEYS) {
      const v = P[k]?.[i] || 0;
      tot += v;
      if (v > bv) { bv = v; best = k; }
    }
    if (!w.cover[i]) continue; // no land-cover samples
    cells++;
    for (const k of LAND_KEYS) sums[k] += P[k]?.[i] || 0;
    if (best) dominant.get(best).push(i);
  }
  const share = Object.fromEntries(LAND_KEYS.map((k) => [k, cells ? sums[k] / (cells * 100) : 0]));
  const other = Math.max(0, 1 - LAND_KEYS.reduce((a, k) => a + share[k], 0));

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "Forest", value: pct(share.forest, 0), sub: "of the land", color: LAND_COLOR.forest },
    { label: "Farmland", value: pct(share.crop, 0), sub: "mapped cropland", color: LAND_COLOR.crop },
    { label: "Built-up", value: pct(share.developed, 1), sub: "developed land", color: LAND_COLOR.developed },
  ]));

  // --- composition ----------------------------------------------------------------------------------------------
  const cBody = section(el, { title: "What covers the country", kicker: data.nat.countryName || "Albania", note: "Share of the land in each cover type (ESA WorldCover 2021, averaged over every hex). Hover a type to light up the hexes where it is the largest cover; click to keep them lit." });
  let pinned = null;
  const parts = [...LAND_KEYS.map((k) => ({ key: k, label: LAND_LABEL[k], value: share[k], color: LAND_COLOR[k], text: pct(share[k]) })), { key: "other", label: "Other (barren rock, sand, ice)", value: other, color: "#6c6358", text: pct(other) }].sort((a, b) => (a.key === "other") - (b.key === "other") || b.value - a.value);
  const domHighlight = (k, dim = true) => (dominant.has(k) ? { cells: new Set(dominant.get(k)), dimOthers: dim, color: LAND_COLOR[k] } : null);
  const sb = shareBar(cBody, {
    parts,
    onHover: (p) => link.hover(p && p.key !== "other" ? { ...domHighlight(p.key), color: "#fff3c4" } : null),
    onClick: (p) => pin(p.key === "other" || pinned === p.key ? null : p.key),
  });
  const pinInfo = document.createElement("div");
  pinInfo.className = "adv-brushinfo";
  cBody.appendChild(pinInfo);
  const lensRow = document.createElement("div");
  lensRow.className = "adv-row";
  for (const [id, label] of [["forest", "Forest lens"], ["farmland", "Farmland lens"], ["developed", "Built-up lens"]]) {
    const b = lensButton(app, id, label);
    if (b) lensRow.appendChild(b);
  }
  cBody.appendChild(lensRow);
  function pin(k) {
    pinned = k;
    sb.setSelected(k);
    link.base(k ? domHighlight(k) : null, { frame: true });
    if (!k) { pinInfo.innerHTML = ""; return; }
    const n = dominant.get(k).length;
    const lens = LENS_OF[k] && app.lensById.get(LENS_OF[k]);
    pinInfo.innerHTML = `<b>${esc(LAND_LABEL[k])}</b> is the largest cover on <b>${int(n)}</b> hexes (${pct(n / cells, 0)} of the land hexes) and covers ${pct(share[k])} of all land.
      ${lens ? `<button type="button" class="adv-mini" data-lens="${lens.id}">Show the ${esc(lens.name)} lens</button>` : ""}${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>`;
  }
  pinInfo.addEventListener("click", (e) => {
    if (e.target.closest("[data-clear]")) pin(null);
    const l = e.target.closest("[data-lens]")?.dataset.lens;
    if (l) app.setLens(l);
  });

  // --- per state ------------------------------------------------------------------------------------------------
  const sBody = section(el, { title: `Land cover by ${states.noun}`, note: "Select a region to inspect its land cover and open it on the map." });
  const stRows = states.rows.filter((r) => LAND_KEYS.some((k) => fin(r.v[`land_${k}`])));
  const comp = (r) => `<span class="adv-minibar">${LAND_KEYS.map((k) => {
    const v = r.v[`land_${k}`];
    return fin(v) && v > 0 ? `<i style="width:${(v * 100).toFixed(2)}%;background:${LAND_COLOR[k]}" title="${esc(`${LAND_LABEL[k]} ${pct(v)}`)}"></i>` : "";
  }).join("")}</span>`;
  const domOf = (r) => LAND_KEYS.reduce((b, k) => ((r.v[`land_${k}`] ?? -1) > (r.v[`land_${b}`] ?? -1) ? k : b), LAND_KEYS[0]);
  let sortKey = "forest";
  const colsFor = (k) => [
    { key: "name", label: states.label, align: "l", width: "minmax(0,1.1fr)", value: (r) => r.name, text: (r) => r.name },
    { key: "comp", label: "Land", align: "l", width: "minmax(0,1.6fr)", value: (r) => r.v[`land_${k}`], html: comp, title: `Sort by ${LAND_LABEL[k].toLowerCase()}` },
    { key: "share", label: LAND_LABEL[k], value: (r) => r.v[`land_${k}`], html: (r) => `<span class="dot" style="background:${LAND_COLOR[k]}"></span>${pct(r.v[`land_${k}`], 0)}` },
    { key: "dom", label: "Largest", align: "l", width: "minmax(0,.9fr)", value: (r) => LAND_LABEL[domOf(r)], text: (r) => LAND_LABEL[domOf(r)] },
  ];
  const sortSeg = document.createElement("div");
  sortSeg.className = "adv-row";
  sBody.appendChild(sortSeg);
  segmented(sortSeg, {
    label: "Sort by", value: sortKey,
    options: LAND_KEYS.map((k) => ({ value: k, label: LAND_LABEL[k].replace(" & hay", "").replace(" & desert", "") })),
    onChange: (k) => { sortKey = k; table.setColumns(colsFor(k), { key: "share", dir: "desc" }); drawShape(); },
  });
  let shape = "table";
  segmented(sortSeg, { label: "Show as", value: shape, options: [{ value: "table", label: "Table" }, { value: "grid", label: "Grid" }], onChange: (v) => { shape = v; drawShape(); } });
  const tableHost = document.createElement("div");
  const gridHost = document.createElement("div");
  sBody.append(tableHost, gridHost);
  const table = createTable(tableHost, {
    caption: "Land cover by state", rank: true, maxHeight: 320, rows: stRows, columns: colsFor(sortKey), sort: { key: "share", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(states, [r]) : null),
    onClick: (r) => states.focus(r),
  });
  // Small multiples: one donut per state, sorted by the chosen cover.
  let grid = null;
  function drawShape() {
    tableHost.hidden = shape !== "table";
    gridHost.hidden = shape !== "grid";
    if (shape !== "grid") return;
    gridHost.innerHTML = "";
    const sorted = [...stRows].sort((a, b) => (b.v[`land_${sortKey}`] ?? -1) - (a.v[`land_${sortKey}`] ?? -1));
    grid = smallMultiples(gridHost, {
      min: 92,
      items: sorted.map((r) => ({ key: r.key, label: r.v.abbr || r.key, sub: pct(r.v[`land_${sortKey}`], 0), row: r })),
      render: (cell, it) => donut(cell, {
        interactive: false, size: 62, thickness: 12,
        parts: LAND_KEYS.map((k) => ({ key: k, label: LAND_LABEL[k], value: it.row.v[`land_${k}`], color: LAND_COLOR[k] })),
        center: { big: pct(it.row.v[`land_${sortKey}`], 0), small: "" },
        ariaLabel: `${it.row.name}: ${LAND_KEYS.map((k) => `${LAND_LABEL[k]} ${pct(it.row.v[`land_${k}`], 0)}`).join(", ")}`,
      }),
      onHover: (it) => link.hover(it ? rowsHighlight(states, [it.row]) : null),
      onClick: (it) => states.focus(it.row),
    });
  }
  drawShape();

  // --- crop statistics and household land ----------------------------------------------------------------------
  const food = app.data.nation.yields?.find((y) => y.key === "food");
  const kosovo = app.country === "XK";
  const cropFields = kosovo
    ? [{value:"agricultural_land", label:"Agricultural land"}, {value:"households_with_land_share", label:"Households with land"}]
    : [{value:"cereals", label:"Cereals"}, {value:"vegetables", label:"Vegetables"},
      {value:"olives", label:"Olives"}, {value:"vineyard_grapes", label:"Vineyard grapes"}];
  const agriculture = section(el, {
    title:"Municipal agriculture",
    note:kosovo
      ? "ReKos 2024 · Land available through ownership or lease. The share uses all counted households. Northern estimates are excluded."
      : "INSTAT · 2025 harvest in metric tonnes. The grape series covers grapes harvested from vineyards.",
  });
  const landLens = lensButton(app, kosovo ? "agricultural_land" : "cereals",
    kosovo ? "Agricultural land lens" : "Cereal harvest lens");
  if (landLens) agriculture.append(landLens);
  const rankBy = selectBox(agriculture, {options:cropFields, value:cropFields[0].value, label:"Rank by", onChange:drawAgriculture});
  rankBy.select.setAttribute("aria-label","Rank municipal agriculture by");
  const cropHost = document.createElement("div");
  agriculture.append(cropHost);
  let municipalBars;
  function drawAgriculture(key) {
    const format = kosovo ? (key === "agricultural_land" ? v => v.toLocaleString("en-GB")+" ha" : pct) : tonnes;
    cropHost.replaceChildren();
    municipalBars = barList(cropHost,{
      rank:true, ariaLabel:counties.field(key)?.label,
      rows:topBy(counties.rows,r=>r.v[key],{n:12}).map(({r,v})=>({key:r.key,label:r.name,value:v,text:format(v),row:r})),
      onHover:r=>link.hover(r ? rowsHighlight(counties,[r.row]) : null),
      onClick:r=>counties.focus(r.row,"economy"),
    });
  }
  drawAgriculture(cropFields[0].value);
  const fBody = section(el, {title:kosovo ? "National cereal harvest" : "Cereal harvest by qark",note:food?.description});
  const cropRows = topBy(states.rows,r=>r.v.y_food,{n:12});
  if (!cropRows.length && Number.isFinite(data.nat.yields?.food)) fBody.insertAdjacentHTML("beforeend",tiles([{label:"Cereal harvest · 2025",value:tonnes(data.nat.yields.food)}]));
  if (cropRows.length) barList(fBody,{rank:true,rows:cropRows.map(({r,v})=>({key:r.key,label:r.name,value:v,text:count3(v)+" t",row:r})),
    onHover:r=>link.hover(r ? rowsHighlight(states,[r.row]) : null), onClick:r=>states.focus(r.row)});
  el.insertAdjacentHTML("beforeend",sourcesHtml(data,["esa_worldcover",food?.source,kosovo ? "ask_agricultural_land" : null].filter(Boolean)));
  if (app.country === "AL") regionalEmployment(ctx, true);
  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? states.rowAtCell(h.cell) : null;
      table.setHot(r ? r.key : null);
      municipalBars.setHot(h.cell >= 0 ? counties.rowAtCell(h.cell)?.key : null);
      if (shape === "grid") grid?.setHot(r ? r.key : null);
      if (h.cell >= 0 && owner[h.cell] >= 0) {
        let best = null, bv = 0;
        for (const k of LAND_KEYS) { const v = P[k]?.[h.cell] || 0; if (v > bv) { bv = v; best = k; } }
        sb.setHot(best);
      } else sb.setHot(null);
    },
    onEscape() {
      if (pinned) { pin(null); return true; }
      return false;
    },
  };
}
