// Municipal age and education figures from the INSTAT and ASK censuses.
import { esc, int, pct } from "../../format.js";
import { compact } from "./fmt.js";
import { CATEGORY_COLOR, figureCanvas, loadPainter } from "./figures.js";

const ROWS = [
  { id: "age", title: "Generations", sub: "all municipal residents", noun: "residents" },
  { id: "education", title: "Education level", sub: "share of municipal residents aged 15+", noun: "residents aged 15+" },
];

const SHORT = {
  age: { child: "0–14", midlife: "15–64", elder: "65+" },
  education: {
    less_than_hs: "Lower secondary or below", high_school: "Upper / post-secondary",
    some_college: "Short-cycle tertiary", bachelors: "Bachelor’s", graduate: "Master’s or doctorate",
  },
};

/** Largest-remainder rounding of counts into n figures (the pipeline's method, for rows without figures). */
export function largestRemainder(counts, keys, n) {
  const tot = keys.reduce((a, k) => a + (counts[k] || 0), 0);
  if (!(tot > 0)) return null;
  const raw = keys.map((k) => ((counts[k] || 0) / tot) * n);
  const out = raw.map(Math.floor);
  let left = n - out.reduce((a, v) => a + v, 0);
  const order = raw.map((v, j) => [v - Math.floor(v), j]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let k = 0; k < left; k++) out[order[k][1]]++;
  return Object.fromEntries(keys.map((k, j) => [k, out[j]]));
}

/** "1 in 7", "3 in 10", "fewer than 1 in 1,000". */
export function oneIn(share) {
  if (share == null || !Number.isFinite(share)) return null;
  if (share <= 0) return { text: "none", plural: true };
  if (share < 0.001) return { text: "fewer than 1 in 1,000", plural: false };
  if (share >= 0.3) {
    const k = Math.round(share * 10);
    return k >= 10 ? { text: "nearly all", plural: true } : { text: `${k} in 10`, plural: k !== 1 };
  }
  const n = Math.round(1 / share);
  return { text: `1 in ${int(n)}`, plural: false };
}

export function citizensHtml(m, data) {
  const c = m.city;
  if (data === undefined) return `<p class="muted cv-note">Loading census figures…</p>`;
  const row0 = data?.cities?.[c.id];
  if (!row0) return `<p class="cv-note">A separate age and education profile for ${esc(c.name)} is unavailable.</p>`;
  const nat = data.countries?.[c.country] || data.national;
  const groups = data.countryGroups?.[c.country] || data.groups;
  const label = Object.fromEntries(Object.entries(groups).map(([id, entries]) =>
    [id, Object.fromEntries(entries.map((entry) => [entry.key, entry.label]))]));

  const rows = ROWS.map((rd) => {
    const row = row0[rd.id];
    const head = `<div class="cv-cz-h"><b>${esc(rd.title)}</b><span>${esc(rd.sub)}</span></div>`;
    if (!row) {
      return "";
    }
    const keys = groups[rd.id].map((g) => g.key);
    const short = k => c.country === "XK" && rd.id === "education" ? label[rd.id][k] : (SHORT[rd.id]?.[k] || k);
    const n = data.figures[rd.id];
    const figs = row.figures || largestRemainder(row.counts, keys, n);
    if (!figs) return `<div class="cv-cz-row missing" data-row="${rd.id}">${head}<p class="muted cv-note">No counts for this row.</p></div>`;
    const per = row.total / n;
    const cells = [];
    for (const k of keys) {
      for (let j = 0; j < (figs[k] || 0); j++) {
        // One tab stop per category (its first figure), not one per figure.
        cells.push(`<span class="cv-fig" tabindex="${j ? -1 : 0}" role="img" data-k="${esc(k)}" aria-label="${esc(label[rd.id]?.[k] || k)}"></span>`);
      }
    }
    // Categories that
    // round to no figure are still listed (greyed), so nothing silently disappears.
    const legend = keys.map((k) => {
      const sh = row.shares?.[k], us = nat[rd.id]?.shares?.[k];
      return `<span class="cv-cz-k${figs[k] ? "" : " zero"}" data-k="${esc(k)}" title="${esc(label[rd.id]?.[k] || k)}: ${sh != null ? pct(sh, 1) : "–"}${us != null ? ` (${esc(c.countryName)} ${pct(us, 1)})` : ""}${figs[k] ? "" : ". Rounds to no figure."}"><i style="background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}"></i>${esc(short(k))} <small>${sh != null ? pct(sh, 0) : "–"}</small></span>`;
    }).join("");
    // National comparison bar (shares), aligned with the figures' order.
    const usBar = nat[rd.id]?.shares ? `<div class="cv-cz-us" title="National mix, same order"><span>${esc(c.country)}</span><div>${keys.map((k) => {
      const s = nat[rd.id].shares[k] || 0;
      return s > 0 ? `<i style="flex:${s};background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}" title="${esc(short(k))}: ${pct(s, 1)} in ${esc(c.countryName)}"></i>` : "";
    }).join("")}</div></div>` : "";
    const cap = `Each figure ≈ ${compact(per)} ${rd.noun} · ${int(row.total)} in ${c.municipality} municipality`;
    return `<div class="cv-cz-row" data-row="${rd.id}" style="--n:${n}">${head}
      <div class="cv-figs" role="group" aria-label="${esc(rd.title)}: ${keys.filter((k) => figs[k]).map((k) => `${figs[k]} of ${n} ${short(k)}`).join(", ")}">${cells.join("")}</div>
      ${usBar}
      <div class="cv-cz-out" aria-live="polite" data-default="${esc(cap)}">${esc(cap)}</div>
      <div class="cv-cz-legend">${legend}</div>
    </div>`;
  }).join("");

  return `<p class="cv-note">${esc(c.municipality)} municipality</p>
    <div class="cv-cz">${rows}</div>
    <p class="cv-note">Each row divides the municipal population into ten figures, rounded by largest remainder.
    <a href="${esc(c.censusSourceUrl)}" target="_blank" rel="noopener">${c.country === "XK" ? "ASK · Age groups" : "INSTAT · Age, table 7"}</a> ·
    <a href="${esc(c.educationSourceUrl)}" target="_blank" rel="noopener">${c.country === "XK" ? "ASK · Educational attainment" : "Education, table 2.10"}</a></p>`;
}

/** Paint the figure canvases and wire the read-outs. */
export function mountCitizens(host, m, data) {
  if (!host || !data?.cities?.[m.city.id]) return;
  const row0 = data.cities[m.city.id];
  const nat = data.countries?.[m.city.country] || data.national || {};
  const groups = data.countryGroups?.[m.city.country] || data.groups;
  const dpr = Math.min(3, Math.max(1, Math.round((devicePixelRatio || 1) * 2) / 2));
  const paintAll = () => {
    host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
      const rid = rowEl.dataset.row;
      rowEl.querySelectorAll(".cv-fig").forEach((el) => {
        const src = figureCanvas(rid, el.dataset.k, 36, dpr);
        const cv = document.createElement("canvas");
        cv.width = src.width;
        cv.height = src.height;
        cv.getContext("2d").drawImage(src, 0, 0);
        el.replaceChildren(cv);
      });
    });
  };
  paintAll();
  // Once the citizen painter (render/art/people.js) loads, repaint the figures.
  loadPainter().then(() => { if (host.isConnected) paintAll(); });

  host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
    const rid = rowEl.dataset.row;
    const row = row0[rid];
    const out = rowEl.querySelector(".cv-cz-out");
    if (!row || !out) return;
    const show = (k) => {
      rowEl.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("lit", el.dataset.k === k));
      rowEl.classList.toggle("focus", !!k);
      if (!k) {
        out.textContent = out.dataset.default;
        out.classList.remove("on");
        return;
      }
      const sh = row.shares?.[k], us = nat[rid]?.shares?.[k];
      const label = groups[rid].find((g) => g.key === k)?.label || k;
      out.innerHTML = `${esc(label)} · ${int(row.counts[k])} residents<small>${pct(sh, 1)} in ${esc(m.city.municipality)} municipality · ${pct(us, 1)} nationally</small>`;
      out.classList.add("on");
    };
    let pinned = null;
    rowEl.addEventListener("pointerover", (e) => {
      const el = e.target.closest("[data-k]");
      if (el && rowEl.contains(el)) show(el.dataset.k);
    });
    rowEl.addEventListener("pointerleave", () => show(pinned));
    rowEl.addEventListener("focusin", (e) => {
      const el = e.target.closest("[data-k]");
      if (el) show(el.dataset.k);
    });
    rowEl.addEventListener("focusout", () => show(pinned));
    // A tap pins the category (phones have no hover); another tap on it lets go.
    rowEl.addEventListener("click", (e) => {
      const el = e.target.closest("[data-k]");
      if (!el) return;
      pinned = pinned === el.dataset.k ? null : el.dataset.k;
      show(pinned);
    });
  });
}
