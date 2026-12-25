// The original English UI is the message catalogue's key. Published data, IDs and hashes keep their original values.
const preference = "albciv.language.v1";
export const languages = Object.freeze(["en", "sq-AL", "sq-XK", "it"]);
const allowed = language => languages.includes(language) ? language : "en";
function saved() {
  try { return allowed(localStorage.getItem(preference)); } catch { return "en"; }
}
let language = saved();
let base = Object.create(null), editorial = Object.create(null), templates = [];
let dictionaries;
const originals = new WeakMap(), memo = new Map();
const attrs = ["title", "aria-label", "aria-valuetext", "placeholder", "alt", "label"];
const ignored = 'script,style,code,pre,[translate="no"],[data-original-language]';
const kosovo = {
  "Census": "Regjistrimi i popullsisë", "Census {year}": "Regjistrimi i popullsisë {year}",
  "Census 2023": "Regjistrimi i popullsisë 2023", "Census 2024": "Regjistrimi i popullsisë 2024",
  "Municipal census": "Regjistrimi sipas komunave", "Household internet access": "Qasja e ekonomive familjare në internet",
  "Households": "Ekonomitë familjare", "households": "ekonomi familjare", "{n} households": "{n} ekonomi familjare",
  "Households with internet": "Ekonomitë familjare me internet",
  "Households with a connection": "Ekonomitë familjare me lidhje interneti",
  "Household totals": "Numri i përgjithshëm i ekonomive familjare",
  "Household internet connections": "Lidhjet e ekonomive familjare në internet",
  "Your choice is saved in this browser.": "Zgjedhja jote ruhet në këtë shfletues.",
};
const adminWords = {
  "Municipal seat": ["Qendër bashkie", "Qendër komune"], "Municipalities": ["Bashkitë", "Komunat"],
  "Municipality": ["Bashki", "Komunë"], "{place} municipality": ["Bashkia {place}", "Komuna {place}"],
  "{place} Municipality": ["Bashkia {place}", "Komuna {place}"],
  "Indicators for {place} Municipality": ["Treguesit e bashkisë {place}", "Treguesit e komunës {place}"],
  "Specialisation in {place} Municipality": ["Specializimi në bashkinë {place}", "Specializimi në komunën {place}"],
  "Compare {place} Municipality ›": ["Krahaso bashkinë {place} ›", "Krahaso komunën {place} ›"],
  "{n} of {total} municipalities": ["{n} nga {total} bashki", "{n} nga {total} komuna"],
  "Municipal residents": ["Banorët e bashkisë", "Banorët e komunës"],
  "Municipal population": ["Popullsia e bashkisë", "Popullsia e komunës"],
  "Municipal area": ["Sipërfaqja e bashkisë", "Sipërfaqja e komunës"],
  "Find a municipality": ["Gjej një bashki", "Gjej një komunë"],
  "all municipal residents": ["të gjithë banorët e bashkisë", "të gjithë banorët e komunës"],
  "municipalities": ["bashki", "komuna"],
};
const num = /^\d[\d,]*(?:\.\d+)?$/;
const clean = s => s.replace(/\u00ad/g,"").replace(/\s+/g, " ").trim();
const escapeRE = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const months = ["January","February","March","April","May","June","July","August","September","October","November","December"];
const albanianMonths = ["janar","shkurt","mars","prill","maj","qershor","korrik","gusht","shtator","tetor","nëntor","dhjetor"];
const hasAlbanianNumbers = Intl.NumberFormat.supportedLocalesOf(["sq"]).length > 0;
const hasAlbanianDates = Intl.DateTimeFormat.supportedLocalesOf(["sq"]).length > 0;
const numericSlot = name => /^(?:n\d*|total|year|ratio)$/.test(name);
const englishDay = new RegExp("^(\\d{1,2}) ("+months.join("|")+") (\\d{4})$");
const yieldTitle = /^(Population|Food|Production|Gold \(GDP\)|Science|Culture): (.+)$/;
export const currentLanguage = () => language;
export const numberLocale = () => language === "en" ? "en-GB" : language;
export function numberSeparators(locale) {
  // Some desktop Chromium builds ship without Albanian ICU tables.
  if (locale.startsWith("sq") && !hasAlbanianNumbers) return {group:"\u00a0",decimal:","};
  const parts = new Intl.NumberFormat(locale).formatToParts(12345.6);
  return {group:parts.find(p=>p.type==="group")?.value,decimal:parts.find(p=>p.type==="decimal")?.value};
}

function prepareTemplates() {
  templates = [...Object.keys(base),...Object.keys(editorial)].filter(key => /\{\w+\}/.test(key)).map(key => {
    const names = [];
    const rx = key.split(/(\{\w+\})/).map(part => {
      if (!part.startsWith("{")) return escapeRE(part);
      const name = part.slice(1,-1);
      names.push(name);
      return numericSlot(name) ? "([0-9][0-9,.]*)" : "([^·\\n]{1,180}?)";
    }).join("");
    return {key, names, rx:new RegExp("^"+rx+"$")};
  }).sort((a,b) => b.key.replace(/\{\w+\}/g,"").length - a.key.replace(/\{\w+\}/g,"").length);
}

async function load() {
  if (!dictionaries) {
    const get = async name => {
      const response = await fetch(new URL(name, import.meta.url));
      if (!response.ok) throw new Error("Language catalogue: HTTP "+response.status);
      return response.json();
    };
    dictionaries = Promise.all([get("interface.json"),get("atlas.json"),get("notes.json")]).then(([ui,descriptions,notes])=>{
      base=ui; editorial={...descriptions,...notes}; prepareTemplates(); memo.clear();
    }).catch(error=>{dictionaries=null; throw error;});
  }
  await dictionaries;
}

function translated(key, country) {
  if (language.startsWith("sq")) {
    if (Object.hasOwn(adminWords,key)) return adminWords[key][country === "XK" ? 1 : 0];
    if (language === "sq-XK" && Object.hasOwn(kosovo,key)) return kosovo[key];
  }
  const pair = Object.hasOwn(base,key) ? base[key] : Object.hasOwn(editorial,key) ? editorial[key] : null;
  return pair?.[language === "it" ? 1 : 0] ?? null;
}

function numeral(raw) {
  const n = Number(raw.replaceAll(",",""));
  if (!Number.isFinite(n) || !num.test(raw) || /^0\d/.test(raw)) return raw;
  if (language.startsWith("sq") && !hasAlbanianNumbers) return raw.replaceAll(",","\u00a0").replace(".",",");
  const digits = (raw.split(".")[1] || "").length;
  return n.toLocaleString(numberLocale(),{useGrouping:raw.includes(","), minimumFractionDigits:digits, maximumFractionDigits:digits});
}

function piece(s, country) {
  if (!s) return s;
  const exact = translated(s,country);
  if (exact !== null) return exact;
  const day = englishDay.exec(s);
  if (day || /^\d{4}-\d{2}-\d{2}$/.test(s)) {
    const date = day ? new Date(Date.UTC(Number(day[3]),months.indexOf(day[2]),Number(day[1]))) : new Date(s+"T12:00:00Z");
    if (Number.isFinite(+date)) {
      if (language.startsWith("sq") && !hasAlbanianDates) return date.getUTCDate()+" "+albanianMonths[date.getUTCMonth()]+" "+date.getUTCFullYear();
      return date.toLocaleDateString(numberLocale(),{year:"numeric",month:"long",day:"numeric",timeZone:"UTC"});
    }
  }
  if (s.startsWith(": ")) return ": "+piece(s.slice(2),country);
  const reportSuffix = " Click for the report.";
  if (s.endsWith(reportSuffix)) return piece(s.slice(0,-reportSuffix.length),country)+" "+piece(reportSuffix.trim(),country);
  const yieldParts=yieldTitle.exec(s);
  if (yieldParts && !s.endsWith(". Open the report")) return piece(yieldParts[1],country)+": "+piece(yieldParts[2],country);
  if (s.startsWith("· ")) return "· " + piece(s.slice(2),country);
  if (s.endsWith(" ·")) return piece(s.slice(0,-2),country) + " ·";
  if (s.endsWith(" ↗")) return piece(s.slice(0,-2),country)+" ↗";
  if (s.includes(" / ") && /^[\d,.]+ \/ [\d,.]+$/.test(s)) return s.split(" / ").map(numeral).join(" / ");
  const euro = /^(−?€)(\d[\d,]*(?:\.\d+)?)([KMBT]?)$/.exec(s);
  if (euro) return euro[1]+numeral(euro[2])+euro[3];
  const numeric = /^(≈\s*|[×±+−–-]?)(\d[\d,]*(?:\.\d+)?)(\s*(?:%|[KMBT](?: (?:ALL|EUR))?|km²|km|MW|MWh|GWh|EUR|ALL|ha|s|t|°|×)?)$/.exec(s);
  if (numeric) return numeric[1]+numeral(numeric[2])+numeric[3];
  // Explorer chips and remove buttons use the same expression. Keep typed names literal.
  const filter = /^(.+?) (≥|≤|=|>|<|≠|contains) (.+)$/.exec(s);
  if (filter && translated(filter[1],country) !== null) {
    const [,label,op,value] = filter;
    const literal = ["Name","Municipality","District","Qark"].includes(label);
    return piece(label,country)+" "+piece(op,country)+" "+(literal ? value : piece(value,country));
  }
  for (const {key,names,rx} of templates) {
    const m = rx.exec(s);
    if (!m) continue;
    const form = translated(key,country);
    return form.replace(/\{(\w+)\}/g,(_,name)=>{
      const v = m[names.indexOf(name)+1];
      if (numericSlot(name)) return name === "year" ? v : numeral(v);
      if (["label","unit","measure"].includes(name)) return piece(v,country);
      return v;
    });
  }
  if (s.includes(" · ")) return s.split(" · ").map(p=>piece(p,country)).join(" · ");
  // Cards compose independent notes from several records. Keep identifiers such as table 2.10 intact.
  if (s.includes(". ")) {
    const sentences = s.match(/.+?(?:\.(?=\s|$)|$)/g);
    if (sentences?.length > 1) return sentences.map(sentence=>piece(sentence.trim(),country)).join(" ");
  }
  return s;
}

export function translate(source, country = document.getElementById("country")?.value || "AL") {
  if (language === "en" || typeof source !== "string" || !source.trim()) return source;
  const key = country+"|"+source;
  if (memo.has(key)) return memo.get(key);
  const text = clean(source);
  const cooked = piece(text,country);
  const result = cooked === text ? source : source.match(/^\s*/)[0]+cooked+source.match(/\s*$/)[0];
  if (memo.size >= 12000) memo.clear();
  memo.set(key,result);
  return result;
}

function field(node,key,value,set,country,messageKey) {
  let fields=originals.get(node);
  const previous=fields?.get(key);
  const source=previous?.shown===value ? previous.source : value;
  const next=translate(messageKey && language!=="en" ? messageKey : source,country);
  if (next!==value) set(next);
  if (!fields && next!==source) {fields=new Map(); originals.set(node,fields);}
  if (fields) fields.set(key,{source,shown:next});
}

function localize(node,country) {
  if (node.nodeType===Node.TEXT_NODE) {
    const el=node.parentElement;
    if (!el || !node.nodeValue.trim()) return;
    // The value of an option without a value attribute would otherwise change with its caption.
    if (el.tagName==="OPTION" && !el.hasAttribute("value")) el.value=el.textContent;
    field(node,"text",node.nodeValue,v=>{node.nodeValue=v;},country,el.dataset.i18nKey);
    return;
  }
  if (node.nodeType!==Node.ELEMENT_NODE || node.matches(ignored)) return;
  country=node.dataset?.i18nCountry || country;
  for (const key of attrs) if (node.hasAttribute(key)) field(node,key,node.getAttribute(key),v=>node.setAttribute(key,v),country);
  for (const child of node.childNodes) localize(child,country);
}

function walk(node) {
  const el=node.nodeType===Node.ELEMENT_NODE ? node : node.parentElement;
  if (!el || el.closest(ignored)) return;
  const country = el.closest("[data-i18n-country]")?.dataset.i18nCountry || document.getElementById("country")?.value || "AL";
  localize(node,country);
}
let observer;
function refresh() {
  document.documentElement.lang=language;
  walk(document.body);
  const title=document.querySelector("title");
  if (title) walk(title);
  document.dispatchEvent(new CustomEvent("albciv:language",{detail:language}));
}
let requested = 0;
export async function setLanguage(value,{persist=true}={}) {
  const next=allowed(value),request=++requested;
  if (next!=="en") await load();
  if (request!==requested) return;
  language=next;
  if (persist) try { localStorage.setItem(preference,language); } catch { /* this tab keeps its choice */ }
  memo.clear();
  refresh();
}
export async function initLanguages() {
  observer=new MutationObserver(records=>{
    if (language==="en") return;
    const roots=new Set();
    for (const r of records) {
      if (r.type==="childList") {for (const n of r.addedNodes) roots.add(n);}
      else roots.add(r.target);
    }
    for (const n of roots) if (n.isConnected && !roots.has(n.parentNode)) walk(n);
  });
  observer.observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:attrs});
  window.addEventListener("storage",event=>{
    if (event.key===preference || event.key===null) setLanguage(saved(),{persist:false}).catch(()=>{});
  });
  // A changed geographic selection can change which Albanian administrative term applies.
  document.getElementById("country")?.addEventListener("change",()=>{if(language!=="en") queueMicrotask(()=>walk(document.body));});
  await setLanguage(language,{persist:false});
}
