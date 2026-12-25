// An airport pair can have multiple Eurostat reporting countries.
const names = new Intl.DisplayNames(["en"], {type:"region"});

export function reportingCountry(code) {
  return names.of(code === "EL" ? "GR" : code);
}

export function reportsFor(measurement) {
  return measurement.reports || [measurement];
}
