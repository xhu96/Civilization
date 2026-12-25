// Karpathy's district plaques use municipal ratios in the Albanian edition.
import { esc } from "../../format.js";
import { icon } from "../../ui/icon.js";

export function cityDistricts(data, city) {
  const catalog = new Map((data?.catalog || []).map(d => [d.id, d]));
  return (city.specializations || []).map(spec => {
    const d = catalog.get(spec.district);
    return d && { ...d, ...spec, mapLq: spec.ratio };
  }).filter(Boolean);
}

export function badgeHtml(city, data) {
  const d = cityDistricts(data, city)[0];
  if (!d) return "";
  return `<span class="cv-type" style="--tc:${esc(d.color)}" title="${esc(d.description)}">
    <span class="cv-type-ic">${icon(d.icon,"◆",{size:13})}</span>${esc(d.label)}</span>`;
}

export function districtsHtml(city, data) {
  if (!city.isMunicipalSeat) return '<p class="cv-note">Municipal comparisons are available at the seat.</p>';
  const list = cityDistricts(data, city);
  if (!list.length && city.country === "XK") return '<p class="cv-note">The municipal share with tertiary education falls below 1.25 times the Kosovo census share. Enterprise counts are reported at national level.</p>';
  if (!list.length) return `<p class="cv-note">${city.yields.production == null ?
    "The business register withholds this municipality’s sector counts. Its education share falls below the threshold." :
    "Neither measured share reaches 1.25 times its national reference."}</p>`;
  return list.map(d => `<article class="cv-bld" style="--dc:${esc(d.color)}"><div class="cv-bld-head">
    <span class="cv-med" style="--bg:${esc(d.color)}">${icon(d.icon,"◆",{size:18})}</span>
    <b>${esc(d.name)}</b><span class="cv-lq hi">×${d.ratio.toFixed(2)}</span></div>
    <p>${esc(d.description)}</p><a href="${esc(d.url)}" target="_blank" rel="noopener">${city.country === "XK" ? "ASK" : "INSTAT"} source ↗</a>
    </article>`).join("") + '<p class="cv-note">Each plaque marks a municipal specialisation. Its position inside the municipality is schematic.</p>';
}
