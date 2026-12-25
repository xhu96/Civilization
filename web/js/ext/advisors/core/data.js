const LAND_KEYS = ["forest", "crop", "grass", "shrub", "wetland", "developed"];
export const LAND_LABEL = {
  forest: "Forest", crop: "Cropland", pasture: "Pasture & hay", grass: "Grassland", shrub: "Shrubland", wetland: "Wetland", developed: "Built-up",
};
export const LAND_COLOR = {
  forest: "#3f7a3a", crop: "#d2c457", pasture: "#93b852", grass: "#b9b06a", shrub: "#c9a874", wetland: "#4f9a86", developed: "#9a8f9e",
};
export { LAND_KEYS };

// Adapt the original chart/table interface to the reporting geographies in the Albanian files.
export function buildData(app) {
  const {cities, states, counties, nation, resources, sources} = app.data;
  const world = app.w.raw;
  const code = app.country;
  const local = row => (row.country || "AL") === code;
  const xk = code === "XK";
  const regionName = xk ? "District" : "Qark";
  const geoSource = xk ? "osm_kosovo" : "osm_albania";
  const field = (key,label,format,source,unit="",lens=null,description="") =>
    ({key,label,format,source,unit,lens,description,group:format==="text" ? "Geography" : "Indicators"});
  const name = field("name","Name","text",geoSource);
  const pop = field("population","Residents","int",nation.nation.populationSource || "instat_census","residents",null,`Usual residents, Census ${nation.nation.censusYear || 2023}. ${nation.nation.populationNote || ""}`);
  const yieldFields = nation.yields.map(y => field("y_"+y.key,y.label,y.key==="gold"?"money":"int",y.source,y.unit,
    {gold:"gdp",food:"cereals",science:"education",production:"production"}[y.key],y.description));
  const employmentFields = [];
  const employmentValues = survey => {
    const cells = {};
    for (const [year, estimates] of Object.entries(survey || {})) {
      for (const [sector, value] of Object.entries(estimates)) cells[`employed_${sector}_${year}`] = value;
    }
    return cells;
  };
  for (const [year, estimates] of Object.entries(nation.nation.employmentBySector || {})) {
    for (const sector of Object.keys(estimates)) {
      const label = sector === "total" ? "All sectors" : sector[0].toUpperCase() + sector.slice(1);
      employmentFields.push(field(`employed_${sector}_${year}`, `${label} employment · ${year}`,
        "int", "instat_regional_employment", "people", null, `INSTAT Labour Force Survey ${year}. Estimated employed residents aged 15 and over in the qark.`));
    }
  }
  const stateRows = states.map((s,ref) => ({ref,country:s.country,key:s.abbr,name:s.name,sub:regionName,level:"states",v:{
    name:s.name,population:s.population,gdp_pc:s.gdp_per_capita,qark_gross_wage:s.gross_wage,...Object.fromEntries(yieldFields.map(f=>[f.key,s.yields?.[f.key.slice(2)] ?? null])),
    ...Object.fromEntries(LAND_KEYS.map(k=>["land_"+k,s.land?.[k] ?? null])), ...employmentValues(s.employmentBySector),
  }})).filter(local);
  const regionByIndex = new Map(stateRows.map(r => [r.ref, r]));
  const countyRows = (counties?.rows || []).map((r,i) => {
    const v=Object.fromEntries(counties.columns.map((col,j)=>[col,r[j]]));
    return {country:v.country,key:String(v.geoid),ref:i,name:v.name,sub:states.find(s=>s.abbr===v.state)?.name || v.state,level:"counties",v};
  }).filter(local);
  const cityRows = cities.filter(local).map(c=>({ref:c,key:c.id,name:c.name,full:c.full,sub:c.municipality,level:"metros",
    v:{name:c.name,population:c.population,place:c.placeType || "town",municipality:c.municipality,
      seat:c.isMunicipalSeat ? "Yes":"No",elevation:world.elev[c.cell]}}));
  const stateCells = new Map(), countyCells = new Map(), cityAt = new Map();
  for (let i=0;i<world.owner.length;i++) {
    if (world.owner[i]<0) continue;
    for (const [map,key] of [[stateCells,world.owner[i]],[countyCells,world.county[i]]]) {
      if (!map.has(key)) map.set(key,[]);
      map.get(key).push(i);
    }
  }
  cityRows.forEach(r=>cityAt.set(r.ref.cell,r));
  function openSeat(id, section) {
    app.setMode(null);
    if (app.hasMode("city")) app.setMode("city",{id, section});
    else app.selectCity(id);
  }
  const regions=makeLevel({id:"states",label:xk ? "Districts" : "Qarqe",noun:regionName.toLowerCase(),rows:stateRows,fields:[name,pop,...(xk ? [] : [
    field("gdp_pc","GDP per resident","money","instat_gdp","ALL","gdp_pc","Regional GDP per capita, current lek, as published by INSTAT for 2024."),
    field("qark_gross_wage","Mean gross wage","int","instat_municipal_wage","ALL/month",null,"Average gross monthly wage per salaried employee in the qark, 2024."),
  ]),...employmentFields,...yieldFields.filter(f=>stateRows.some(r=>r.v[f.key]!=null)),
    ...LAND_KEYS.map(k=>field("land_"+k,LAND_LABEL[k],"pct","esa_worldcover","share of land",null,"Mean sampled cover share in the region."))],
    cellsOf:r=>stateCells.get(r.ref)||[],rowAtCell:i=>regionByIndex.get(world.owner[i])||null,
    highlight:rows=>({states:new Set(rows.map(r=>r.ref))}),focus:r=>{app.setMode(null);app.selectState(r.ref);}
  });
  const byAdmin=new Map(countyRows.map(r=>[r.key,r]));
  const adminIndex=new Map(world.counties.map((r,i)=>[r.geoid,i]));
  const cellsFor=r=>countyCells.get(adminIndex.get(r.key))||[];
  const municipalities=makeLevel({id:"counties",label:xk ? "Municipalities" : "Bashki",noun:"municipality",rows:countyRows,
    fields:(counties?.fields||[]).filter(f=>!["geoid","cbsa","cell","country","censusYear"].includes(f.key) && countyRows.some(r=>r.v[f.key]!=null)).map(f=>({...f,
      source:f.sourceByCountry?.[code] || (xk && f.key === "population" ? pop.source : f.source),
      description:f.descriptionByCountry?.[code] || f.description, label:f.key==="name"?"Municipality":f.key==="state"?regionName:f.label,
      lens:f.lens || ({crop:"farmland",forest:"forest",density:"density",education:"education",household_internet:"household_internet",production:"production",seniors:"seniors",children:"children",employment_rate:"employment_rate",unemployment:"unemployment",cereals:"cereals",agricultural_land:"agricultural_land",gross_wage:"gross_wage",declared_wage:"declared_wage"})[f.key],
      group:f.format==="text"?"Geography":"Indicators"})),cellsOf:cellsFor,
    highlight:rows=>({cells:new Set(rows.flatMap(cellsFor))}),rowAtCell:i=>byAdmin.get(world.counties[world.county[i]]?.geoid)||null,
    focus:(r, section)=>openSeat(r.key, section)});
  const settlements=makeLevel({id:"metros",label:"Settlements",noun:"settlement",rows:cityRows,
    fields:[name,{...pop,source:xk?"ask_settlements":pop.source,description:xk?"Residents enumerated in the named settlement in 2024. Northern municipal estimates are published separately.":"Residents of the settlement only, where its administrative unit covers the city."},field("place","Place type","text",geoSource),
    field("municipality","Municipality","text",geoSource),field("seat","Municipal seat","text",geoSource),
    field("elevation","Elevation","int","cop_dem","m",null,"Median Copernicus DEM elevation of the settlement hex.")],
    rowAtCell:i=>cityAt.get(i)||null,cellsOf:r=>[r.ref.cell],highlight:rows=>({cells:new Set(rows.map(r=>r.ref.cell)),cities:new Set(rows.map(r=>r.key))}),focus:r=>openSeat(r.key)});
  return {app,nation,nat:nation.nation,vintage:nation.vintage,countyVintage:counties?.vintage,levels:{states:regions,counties:municipalities,metros:settlements},
    items:(resources?.items||[]).filter(local),typeById:new Map((resources?.types||[]).map(t=>[t.id,t])),stateCells,countyCells,source:id=>sources.find(s=>s.id===id)};
}

function makeLevel(def) {
  const fieldByKey = new Map(def.fields.map((f) => [f.key, f]));
  const byKey = new Map(def.rows.map((r) => [r.key, r]));
  return {
    ...def,
    byKey,
    field: (k) => fieldByKey.get(k) || null,
    value: (row, k) => row.v[k] ?? null,
    numericFields: () => def.fields.filter((f) => f.format !== "text"),
    /** Add fields after the fact (optional files that load on demand); a key already present is skipped. */
    addFields(list) {
      for (const f of list) {
        if (fieldByKey.has(f.key)) continue;
        def.fields.push(f);
        fieldByKey.set(f.key, f);
      }
    },
  };
}

/** The highlight for a set of rows of one level, with defaults (gold outline, other land dimmed when asked). */
export function rowsHighlight(level, rows, opts = {}) {
  if (!level || !rows || !rows.length) return null;
  const one = rows.length === 1 ? rows[0] : null;
  const label = opts.label ?? (one ? (one.level === "states" ? one.name : `${one.full || one.name}${one.sub ? `, ${one.sub}` : ""}`) : "");
  return { ...level.highlight(rows, opts), dimOthers: !!opts.dim, color: opts.color, label };
}
