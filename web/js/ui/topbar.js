import { esc } from "../format.js";
import { icon, glyph } from "./icon.js";
import { statDefs, fmtStat } from "./yieldReport.js";

const byId = id => document.getElementById(id);

export function renderTopbar(nation) {
  byId("yields").innerHTML = statDefs(nation).map(d => {
    const ic = d.yield ? glyph(d.yield, 20) : icon(d.iconId, d.emoji, { size: 20 });
    const value = fmtStat(d, d.value);
    const tip = `${d.name}: ${d.description} Click for the report.`;
    return `<button type="button" class="yield" data-report="${esc(d.key)}" aria-expanded="false" aria-haspopup="dialog" aria-controls="yield-report"
      title="${esc(tip)}" aria-label="${esc(d.name)}: ${esc(value)}. Open the report" style="--stat:${esc(d.color)}">
      <span class="ico">${ic}</span><span class="stat-name">${esc(d.key === "gold" ? "GDP" : d.label)}</span>
      <b>${esc(value).replace(/ ALL$/, '<span class="currency"> ALL</span>')}</b></button>`;
  }).join("");
  byId("indicator-country").textContent = byId("country").value === "XK" ? "Kosovo" : "Albania";
  byId("turn").textContent = `Census ${nation.nation.censusYear || 2023}`;
}

// Keep one instance of each control so the extensions, focus and shortcuts
// always use the same elements, even when a sheet replaces the bottom bar.
export function initAtlasControls(zoom) {
  const phone = matchMedia("(max-width: 700px)");
  const compact = matchMedia("(max-width: 1100px), (max-height: 660px)");
  const menu = byId("utilities"), trigger = byId("btn-menu");
  const top = document.querySelector(".tb-buttons"), bar = byId("lens-dock");
  const toggle = byId("indicator-toggle"), yields = byId("yields");
  let expanded = null;

  function showMenu(open, restore = false) {
    menu.hidden = !open;
    trigger.setAttribute("aria-expanded", String(open));
    if (open) menu.querySelector("button").focus({preventScroll:true});
    else if (restore) trigger.focus({preventScroll:true});
  }
  trigger.onclick = () => showMenu(menu.hidden);
  for (const event of ["pointerdown", "focusin"]) {
    document.addEventListener(event, e => {
      if (!menu.hidden && !menu.contains(e.target) && !trigger.contains(e.target)) showMenu(false);
    });
  }
  menu.addEventListener("click", e => {
    if (e.target.closest("button")) showMenu(false, true);
  }, true);
  document.addEventListener("keydown", e => {
    if (!menu.hidden && e.key === "Escape") {
      e.preventDefault();
      showMenu(false, true);
    }
  });
  byId("zoom-in").onclick = () => zoom(1.5);
  byId("zoom-out").onclick = () => zoom(1/1.5);

  function layout() {
    const sheet = document.body.matches(".dock-open, .panel-open");
    const destination = phone.matches ? (sheet ? menu : bar) : top;
    const share = byId("btn-share"), shareHost = phone.matches ? menu : top;
    for (const button of [byId("btn-advisors"), byId("btn-pedia")]) {
      if (button && button.parentElement !== destination) destination.append(button);
    }
    if (share.parentElement !== shareHost || (shareHost === top && shareHost.lastElementChild !== share)) shareHost.append(share);
    yields.hidden = !phone.matches && !(expanded ?? (!compact.matches && (!sheet || innerWidth >= 1540)));
    toggle.setAttribute("aria-expanded", String(!yields.hidden));
  }
  toggle.onclick = () => { expanded = yields.hidden; layout(); };
  new MutationObserver(layout).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  // On WebKit a resize can precede the media-query change on rotation.
  phone.addEventListener("change", layout);
  compact.addEventListener("change", layout);
  window.addEventListener("resize", layout);
  layout();
}
