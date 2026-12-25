import { esc, int } from "../format.js";

export function settlementLabel(review) {
  return review?.kind === "enumerated" ? "Residents enumerated" : "Settlement residents";
}

// Keep the qualification and the source used for the count together in all three panels.
export function populationReviewHtml(review) {
  if (!review) return "";
  const aligned = review.kind === "aligned";
  const note = aligned
    ? `Three ASK tables give the same count for ${esc(review.name)}. The table by sex (PopSex) reports ${int(review.sexTotal)}. No official correction found.`
    : "The sex and household tables show 0 enumerated residents. In the PDF, «:» means unavailable. Municipal estimates are excluded. The actual population is unknown.";
  const households = [review.householdsUrl, "Population and households"];
  const sex = [review.sexUrl, "By sex"];
  const tables = aligned ? [households, [review.ageUrl, "By age"], sex] : [sex, households];
  tables.push([review.pdfUrl, "Report (PDF)"]);
  const links = tables.map(([url, label], i) => {
    const source = i === 0 ? `ASK ${esc(review.year)} · ${label}` : label;
    const link = `<a href="${esc(url)}" target="_blank" rel="noopener">${source} ↗</a>`;
    return i === 0 ? `<span data-place-census>${link}</span>` : link;
  });
  return `<div data-population-review="${esc(review.kind)}">
    <p>${note}</p>
    <div class="population-links">${links.join("")}</div>
  </div>`;
}
