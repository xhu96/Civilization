// Capacity belongs to the plant. Each energy observation carries its own year, scope and unit.
export function generationSeries(site) {
  if (Array.isArray(site.generation)) return site.generation;
  if (!Number.isFinite(site.generation_mwh)) return [];
  return [{year:site.generation_year || site.year, value:site.generation_mwh, unit:"MWh",
    mwh:site.generation_mwh, basis:"ASK annual energy balance", publisher:"ASK", table:"Table 26",
    url:site.generation_url}];
}

export function energyAmount(observation) {
  return observation.value.toLocaleString("en-US", {maximumFractionDigits:2}) + " " + observation.unit;
}
