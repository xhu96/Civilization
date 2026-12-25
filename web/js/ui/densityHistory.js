// Shared colour scale across all ten JRC epochs. Outside the two countries the atlas has no reading.
export function densityHistoryLenses(data, size) {
  if (!data?.years?.length) return [];
  const series = data.years.map(year => ({ year, id: "density-" + year }));
  const latest = series.at(-1).id;
  let maximum = 1;
  for (const frame of data.frames) {
    for (const value of frame) if (value != null && value > maximum) maximum = value;
  }
  return series.map(({ id, year }, index) => {
    const values = new Array(size).fill(null);
    data.cells.forEach((cell, pos) => { values[cell] = data.frames[index][pos]; });
    return {
      id, year, series, variantOf: id === latest ? null : latest,
      name: "Population density since 1975", group: "people", icon: "pop", emoji: "♟",
      unit: "residents/km²", format: "float", scale: "log1p", domain: [0, maximum],
      ramp: ["#28343a", "#46595a", "#778769", "#b5aa6a", "#f0cf85", "#ffe6a5"],
      source: "jrc_ghs_pop", yearLabel: "Population density year", timeline: true,
      note: year + " · JRC gridded estimate · residents/km²",
      description: "Estimated residents per square kilometre in each hex. The colours use one scale across all ten dates. National totals and city profiles keep their own reporting years.",
      values,
    };
  });
}
