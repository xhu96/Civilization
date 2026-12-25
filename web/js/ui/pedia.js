// The Almanac: what every number means and exactly where it comes from.
import { resolveTables } from "../terrain.js";
import { esc, pct } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
// Glyph colour that reads on a resource medallion (dark on light faces such as nuclear yellow or silver).
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = { energy: "Energy", mineral: "Minerals", agri: "Agriculture" };

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const sourceLink = id => {
    const rec = data.sources.find(s => s.id === id);
    return rec?.homepage ? `<a href="${esc(rec.homepage)}" target="_blank" rel="noopener" translate="no">${esc(rec.title)} ↗</a>` : esc(id || "");
  };
  const pages = {
    "About this map": () => `
      ${h2("pedia", "📖", "AlvaCiv")}
      <p>The Daily Map Challenge · Albania &amp; Kosovo</p>
      <p>Follow the Drin from Kosovo’s western plain to the Albanian coast. Choose Albania or Kosovo to see its census, national indicators and rankings. Select the eagle to see both countries while keeping your country and lens. During a challenge it recenters the map and keeps your pin in place.</p>
      <h4>Reading the map</h4>
      <p>Each hex is about 3.1 km from corner to corner. The coat of paint follows the dominant land cover. Trees, furrows, buildings and ridges are procedural illustrations. At national scale the banners favour both capitals and regional seats. Zoom in to find smaller settlements.</p>
      <p>In City View, the outline marks the municipal boundary. If the atlas has no separate count for a settlement in the latest census, its banner shows only the name. Municipal indicators cover the entire municipality. A blank value means the figure is unknown.</p>
      <h4>Controls</h4><p>Drag to pan. Scroll or pinch to zoom. Select a banner for City View or an open hex for its region. Press / to search, L to change lenses and ? for controls. Use Share to copy a link with the current selection, lens and map position. Explorer links also save the level, filters, columns and chart axes.</p>
      <h4>Credits</h4><p><a href="https://karpathy.ai/usaciv/" target="_blank" rel="noopener">Inspired by USciv by Andrej Karpathy</a>. Interface, Canvas renderer, procedural art and icons from USciv and its contributors (MIT). Geographical and statistical sources retain the terms listed under Sources.</p>`,
    Yields: () => `
      ${h2("y-production", "⚙️", "Yields")}
      <p>The national yields below refer to <b>${esc(data.nation.nation.countryName || "Albania")}</b>. Each figure has its own unit, date and reporting area. Select a national indicator to see its rankings.</p>
      <table>${data.nation.yields.map(y => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y,26)}</td><td><b>${esc(y.label)}</b><br>${esc(y.description)}<br>${sourceLink(y.source)}</td></tr>`).join("")}</table>`,
    "Regions & municipalities": () => `
      ${h2("terrain", "🗺️", "Regions & municipalities")}
      <p>Albania has 12 qarqe and 61 municipalities. Kosovo has seven districts and 38 municipalities. The Explorer compares places within the selected country. A settlement pin locates the town or village. Its municipal seat opens the wider municipality’s census and economy.</p>
      <p>INSTAT reports Albania’s 2023 census. ASK reports Kosovo’s 2024 census. The Kosovo resident totals include ASK estimates for four northern municipalities. Settlement counts follow the enumeration coverage stated in each dossier.</p><p>Albanian regional GDP is published in Albanian lek (ALL) and appears in the qark panel and GDP lens. The Kosovo national account uses euros. The <a href="#country=XK&amp;lens=xk-gdp-2021" data-map-view>Kosovo regional GDP lens</a> shows the experimental 2018–2021 series on ASK statistical regions. ${sourceLink("ask_regional_gdp")}</p>`,
    "Albania 2027": () => `
      ${h2("terrain", "🗺️", "Albania’s 2027 municipalities")}
      <p>Compare the 61 municipalities used for the 2023 census with the 46 listed for the 2027 elections. In each qark, links on the left open the existing municipal seat. The unit details link to the relevant annex pages.</p>
      <p>The map and all 2023 indicators use their census geography. This concordance records the units listed in the annexes. Technical boundaries under Article 4 are pending verification. ${sourceLink("al_admin_2027")}</p>
      <div data-admin-crosswalk aria-live="polite">Loading the concordance…</div>`,
    "Economy & energy": () => `
      ${h2("y-production", "⚙️", "Economy & energy")}
      <h4>Employment in Albania</h4>
      <p>INSTAT estimates people employed in agriculture, industry and services for each of the 12 qarqe and Albania in 2024 and 2025. Explore the qark figures in the Economy Advisor and the Explorer at regional level. ${sourceLink("instat_regional_employment")}</p>
      <h4>Enterprises in Kosovo</h4>
      <p>The Production yield is a national total of 12,837 active enterprises in sectors B–F for 2024. The sum covers mining, manufacturing, electricity and gas, water and waste, and construction. ${sourceLink("ask_production")}</p>
      <h4>Electricity at individual plants</h4>
      <p>Plant dossiers distinguish installed capacity, in MW, from annual generation, in MWh or GWh. The Energy Advisor compares plants with a separately published reading. ERE reports 2025 production for matched Albanian plants and reports the Drin cascade’s plant readings as gross GWh rounded to whole GWh. Kosovo’s ERO and ASK readings are shown separately where both report a plant. ${["ere_generation_2025","ero_generation_2025","ask_generation_2025"].map(sourceLink).join(" · ")}</p>`,
    Terrain: () => {
      const t = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "Terrain")}
      <p>Copernicus DEM GLO-90 supplies heights and local variation. ESA WorldCover supplies observed cover classes independently. Tree cover is drawn with the mixed-forest art because WorldCover does not identify the tree species. Water follows the coastline and mapped surface water.</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} Land cover</h4>
      ${hasCover
        ? `<p>The base colour of each hex is its dominant land-cover group: the largest group among the land samples inside it.
           Small symbols show the mix: trees scale with the forest share, and fields, reeds, shrubs and grass tufts mark farmland,
           wetland, scrub and grassland.</p>
           <table>${t.cover.filter((x) => x.id > 0).map(row).join("")}</table>`
        : `<p class="muted">This data build has no land-cover layer yet; land is coloured by elevation.</p>`}
      <h4>Explore the terrain</h4>
      <p><a href="#at=4910,3594,3.62" data-map-view>Myzeqe cropland</a> · <a href="#at=4675,2793,5" data-map-view>Durrës harbour</a> · <a href="#at=5225,1308,2.70" data-map-view>Drin reservoirs</a> · <a href="#country=XK&at=5580,294,3" data-map-view>Rugova Valley</a> · <a href="#country=XK&at=6819,507,3" data-map-view>Kosovo Plain</a> · <a href="#country=XK&at=6162,-125,3" data-map-view>Lake Ujman</a></p>
      <h4>Relief</h4>
      <table>${t.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} Water</h4>
      <table>${t.water.filter((x) => x.id > 0).map(row).join("")}</table>
      <h4>Beyond the borders</h4>
      <p class="muted">Neighbouring land is drawn under a light fog:
      it is shown for context and not mapped in detail.</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", "Lenses")}
      <p>Each lens names the source, year, units and reporting area. A municipal or regional value repeats across its territory. Land-cover and relief lenses use the observations of each individual hex.</p>
      <p>The legend shows how many hexes fall at each value. Hover or drag on it to show only that range on the map.</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !l.variantOf && (!g.id || l.group === g.id));
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${l.descriptionByCountry ? Object.entries(l.descriptionByCountry).map(([c,d])=>`<b>${c==="XK"?"Kosovo":"Albania"}</b> · ${esc(d)} ${sourceLink(l.sourceByCountry?.[c])}`).join("<br>") : esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">Scale: ${esc(l.scale)}, ${l.format === "pct" || l.unit === "%"
            ? l.domain.map(value => pct(value)).join("–")
            : l.domain.map(value => value.toLocaleString("en-GB")).join("–") + " " + esc(l.unit)}${
            l.higher_is === "good" ? " · higher is better" : l.higher_is === "bad" ? " · higher is worse" : ""}${l.source ? " · " + sourceLink(l.source) : ""}</span></p></div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", "Resources")}<p class="muted">This data build has no resources layer.</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((t) => t.category || "other"))];
      return `
      ${h2("resources", "⛏️", "Resources")}
      <p>Zoom to inspect documented economic sites. The inventory includes mapped locations with and without measured capacity. Press R to toggle them.</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>Type</th><th>What counts</th><th>Sites</th></tr>
        ${r.types.filter((t) => (t.category || "other") === c).map((t) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(t.color || "#24384f")};color:${inkOn(t.color)}">${glyph(t, 20)}</span></td>
          <td class="nm"><b>${esc(t.name)}</b>${t.unit ? `<br><span class="muted">value in ${esc(t.unit)}</span>` : ""}</td>
          <td>${esc(t.description || "")}<br><span class="muted">Source: ${(t.sources || [t.source]).map(sourceLink).join(" · ")}</span></td>
          <td class="num">${count.get(t.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    Sources: () => `
      ${h2("pedia", "📖", "Sources")}
      ${data.sources.map((s) => `
        <h4 translate="no">${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted"><span translate="no">${esc(s.publisher)}</span> · ${s.licenseUrl ? `<a href="${esc(s.licenseUrl)}" target="_blank" rel="noopener" translate="no">${esc(s.license)}</a>` : esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">Publication ↗</a></span></p>
        ${s.files?.length ? `<details><summary>${s.files.length} source file${s.files.length === 1 ? "" : "s"}</summary><table>${s.files.map(f => `<tr><td><a href="${esc(f.url)}" target="_blank" rel="noopener" translate="no">${esc(f.file || "Source file")} ↗</a>
          ${f.sha256 ? `<br><small style="overflow-wrap:anywhere">SHA-256 ${esc(f.sha256)}</small>` : ""}</td><td class="muted">${esc((f.retrieved || "").slice(0,10))} ${f.bytes ? ((f.bytes/1e6).toFixed(1)+" MB") : ""}</td></tr>`).join("")}</table></details>` : ""}`).join("")}`,
  };

  const show = (name) => {
    if (!pages[name]) name = "About this map";
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
    if (name === "Albania 2027") showAdministrativeCrosswalk(body.querySelector("[data-admin-crosswalk]"));
  };

  let administrativeCrosswalk;
  const annexLink = (url, page, label) =>
    `<a href="${esc(url)}#page=${page}" target="_blank" rel="noopener">${esc(label)} ↗</a>`;
  async function showAdministrativeCrosswalk(container) {
    try {
      administrativeCrosswalk ||= fetch("data/admin-2027.json").then(response => {
        if (!response.ok) throw new Error("Could not load the concordance");
        return response.json();
      });
      const { regions, oldUrl, newUrl, limits } = await administrativeCrosswalk;
      container.innerHTML = regions.map(region => `
        <details class="admin-region"><summary>${esc(region.name)} · ${region.previous.length} → ${region.successors.length}</summary>
        <table><thead><tr><th scope="col">2023 municipality</th><th scope="col">2027 annex</th></tr></thead><tbody>
        ${region.previous.map(municipality => {
          const names = [...new Set(municipality.units.map(u => u.successor?.municipality).filter(Boolean))];
          const open = `#country=AL&amp;city=${encodeURIComponent(municipality.id)}`;
          return `<tr><td><a href="${open}" data-map-view>${esc(municipality.name)}</a></td>
            <td>${esc(names.join(" · ") || "Assignment pending")}
            ${municipality.transfers.map(t => `<p>${annexLink(oldUrl,t.oldPage,t.settlement + " · " + t.fromUnit)}
              → ${annexLink(newUrl,t.newPage,t.toUnit + " · " + t.toMunicipality)} (village)</p>`).join("")}
            <details><summary>Administrative units</summary><ul>
              ${municipality.units.map(unit => `<li>${annexLink(oldUrl,unit.page,unit.name)} → ${annexLink(
                newUrl,unit.successor.page,`${unit.successor.unit} · ${unit.successor.municipality}`
              )}${unit.note ? ` <small>${esc(unit.note)}</small>` : ""}</li>`).join("")}
            </ul></details></td></tr>`;
        }).join("")}</tbody></table>
        <h4>2027 municipal seats</h4>
        <ul>${region.successors.map(municipality =>
          `<li>${annexLink(newUrl,municipality.page,municipality.name)} · ${esc(municipality.seat)}`
          + (municipality.unmatched.length ? `<details><summary>2027 urban units · correspondence pending</summary><ul>${municipality.unmatched.map(u =>
            `<li>${annexLink(newUrl,u.page,u.name)}</li>`).join("")}</ul></details>` : "")
          + "</li>").join("")}</ul></details>`).join("")
        + `<h4>Interpretation</h4><ul>${limits.map(note=>`<li>${esc(note)}</li>`).join("")}</ul>`;
    } catch {
      administrativeCrosswalk = null;
      container.textContent = "The concordance could not be loaded. Reopen this page to retry.";
    }
  }
  nav.innerHTML = `<div class="hd">Almanac</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(p)}</button>`).join("");
  nav.onclick = (e) => {
    const b = e.target.closest("button[data-page]");
    if (b) show(b.dataset.page);
  };
  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus && document.contains(restoreFocus)) restoreFocus.focus();
    restoreFocus = null;
  };
  modal.onclick = (e) => {
    if (e.target === modal || e.target.closest("[data-close], [data-map-view]")) close();
  };
  // Keep Tab inside the dialog.
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = "About this map") {
      if (modal.hidden) restoreFocus = document.activeElement;
      show(page);
      modal.hidden = false;
      (nav.querySelector("button.active") || card.querySelector("[data-close]"))?.focus();
    },
    close,
    get isOpen() {
      return !modal.hidden;
    },
  };
}
