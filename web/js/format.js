export function compact(n) {
  if (n == null || Number.isNaN(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e12) return (n / 1e12).toFixed(a >= 1e13 ? 1 : 2) + "T";
  if (a >= 1e9) return (n / 1e9).toFixed(a >= 1e11 ? 0 : 1) + "B";
  if (a >= 1e6) return (n / 1e6).toFixed(a >= 1e8 ? 0 : 1) + "M";
  if (a >= 1e3) return (n / 1e3).toFixed(a >= 1e5 ? 0 : 1).replace(/\.0$/, "") + "K";
  return String(Math.round(n));
}

const currencyText = (value, currency) => currency === "EUR"
  ? (value.startsWith("-") ? "−€" + value.slice(1) : "€" + value)
  : value + " " + currency;
export const money = (n, currency = "ALL") => Number.isFinite(n) ? currencyText(compact(n), currency) : "–";
export const dollars = (n) => (n == null ? "–" : currencyText(int(n), "ALL"));
export const int = (n) => (n == null ? "–" : Math.round(n).toLocaleString("en-US"));
export const tonnes = (n) => Number.isFinite(n) ? n.toLocaleString("en-GB", {maximumFractionDigits:2})+" t" : "Unknown";
export const moneyAmount = (n, currency) => Number.isFinite(n)
  ? currencyText(n.toLocaleString("en-GB", {maximumFractionDigits:2}), currency) : "Unknown";
export const pct = (x, d = 1) => (x == null ? "–" : (x * 100).toFixed(d) + "%");

export function yieldValue(y, v) {
  return y.key === "gold" ? money(v) : compact(v);
}

export function popShort(n) {
  if (!Number.isFinite(n)) return "–";
  if (n < 1000) return String(n);
  if (n >= 1e7) return Math.round(n / 1e6) + "M";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
  return Math.round(n / 1e3) + "K";
}

export const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
