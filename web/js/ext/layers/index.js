// Map-art extension: tile improvements (Interstates and major highways, railroads, ports, airports),
// military forts and restricted ground, wonders and protected land, and freight trade routes, each as a static layer
// drawn into the cached map (nothing animates; an idle map draws no frames), with a switch in the "Map" menu.
//
// Data: infrastructure.json, military.json, wonders.json and trade.json (loaded eagerly by main.js right after the
// first frame; app.loadData returns the same promise). A missing file (null) leaves its layers off and their switches
// harmless. Defaults: roads, rail, ports & airports, military and wonders on (roads, rail and hubs only from the region
// view in: see each layer's minRpx), trade routes off.
import { createModel } from "./model.js";
import { makeLayers } from "./layers.js";
import { tips } from "./tips.js";
import { openSitePanel, siteKey } from "./details.js";

const TOGGLES = [
  { id: "roads", label: "Roads", icon: "t-road", def: true, title: "Mapped trunk roads, primary roads and connections between municipal centres", layers: ["roads"] },
  { id: "rail", label: "Railroads", icon: "t-rail", def: true, title: "Mapped railway infrastructure · OpenStreetMap", layers: ["rail"] },
  { id: "hubs", label: "Ports & airports", icon: "d-harbor", def: true, title: "INSTAT freight ports and mapped civil airports", layers: ["hubs"] },
  { id: "wonders", label: "Wonders", icon: "w-landmark", def: true, title: "Selected UNESCO World Heritage locations", layers: ["wonders", "protected", "plates"] },
  { id: "trade", label: "Trade routes", icon: "t-trade", def: false, title: "Documented passenger services and measured freight", layers: ["trade"] },
];
const FLIGHTS = {id:"passenger-flights", label:"Air passengers · 2024", icon:"t-airport", def:false,
  title:"Five leading airport pairs in the selected country. Choose any other pair in Commerce."};

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((t) => [t.id, t.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  function addToggle(t) {
    app.ui.addMapToggle({
      id: t.id, label: t.label, icon: t.icon, title: t.title, default: t.def,
      get: () => on[t.id],
      set: (v) => {
        on[t.id] = !!v;
        if (t.id === FLIGHTS.id && !v) model.focusedFlight = null;
        app.requestDraw();
      },
    });
  }
  TOGGLES.forEach(addToggle);
  function focusPassenger(route) {
    model.focusedFlight = route ? model.passengerRoutes.find(rt => rt.route.a === route.a && rt.route.b === route.b) : null;
    app.requestDraw();
  }
  app.on("country", () => focusPassenger(null));

  // Restore a shared site after its optional data file has arrived. A hash with no
  // camera position focuses its record; a full shared view keeps its exact framing.
  let pendingSite = null;
  const restoreSite = () => {
    if (!pendingSite) return;
    const resources = app.data.resources?.items || [];
    const sites = [...model.ports, ...model.airports, ...model.wonders,
      ...model.routes.map(data => ({kind:"route",data})),
      ...resources.map(data => ({kind:"resource",data}))];
    const item = sites.find(it => siteKey(it) === pendingSite);
    if (!item) return;
    pendingSite = null;
    const switchId = {port:"hubs",airport:"hubs",wonder:"wonders",route:item.data.route?.kind === "passengers" ? FLIGHTS.id : "trade"}[item.kind];
    if (switchId) app.ui.setMapToggle(switchId, true);
    if (item.kind === "resource") app.setShowResources(true);
    openSitePanel(app, item);
    if (!new URLSearchParams(location.hash.slice(1)).has("at")) {
      const at = item.kind === "route" ? item.data.a.anchor : item.data;
      app.flyTo(at.x,at.y,1.5,400);
    }
  };
  app.hash.register("site",{
    get: () => {
      const p=app.panels.element;
      return (!p.hidden && p.dataset.kind === "site" ? p.dataset.siteKey : null) || pendingSite;
    },
    set: key => {
      pendingSite = key;
      if (key) restoreSite();
      else if (app.panels.element.dataset.kind === "site") app.panels.close();
    },
  });

  const apply = (name, data) => {
    model.setData(name, data);
    if (name === "trade" && model.passengerRoutes.length) addToggle(FLIGHTS);
    restoreSite();
    app.requestDraw();
  };
  for (const name of ["infrastructure", "military", "wonders", "trade"]) {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  }

  app.on("mapclick", (event) => {
    if (!app.mode && !event.city && !event.item && event.resource) {
      return openSitePanel(app, {kind: "resource", data: event.resource});
    }
    return false;
  });
  document.addEventListener("keydown", (event) => {
    const panel = app.panels.element;
    if (event.key === "Escape" && !panel.hidden && panel.dataset.kind === "site") {
      app.panels.close();
      app.hash.update();
    }
  });

  // For debugging and the gallery: the model and switches.
  app.mapArt = { model, on, layers, focusPassenger };
}
