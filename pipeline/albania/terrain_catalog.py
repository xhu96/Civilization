"""Produce the Albanian terrain source records in the upstream Almanac format."""

import json
from .terrain_inputs import INPUT, RAW

RECORDS = [
    (
        "esa_worldcover",
        "ESA WorldCover 10 m 2021 v200",
        "ESA WorldCover Consortium",
        "https://doi.org/10.5281/zenodo.7254221",
        "CC BY 4.0",
        "2021 · v200",
        "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. "
        "Zanaga et al. (2022). Each hex has a radius of 1.5625 km. Native land-cover classes are sampled on a 3 arc-second mosaic (1/1200°) and a 150 m lattice inside each hex. "
        "Fractions count land samples only. Tree cover includes all tree types. Built-up land takes priority at 30%. "
        "A 50% water majority, or water at the centre and ≥28% water, identifies water hexes. Three narrow Drin reservoirs use the surveyed OSM polygons at all scales, over the observed land samples in mixed shoreline hexes. Wetlands are distinct from permanent water. Species, plantation type and pasture use are unavailable.",
        [
            "Terrain illustrations",
            "Crop, tree and built-up shares",
            "Lake and reservoir surfaces",
        ],
        "ESA_WorldCover",
    ),
    (
        "cop_dem",
        "Copernicus DEM GLO-90",
        "European Union and ESA",
        "https://registry.opendata.aws/copernicus-dem/",
        "Copernicus DEM instance licence, free and open GLO-90",
        "2021 AWS release · 90 m",
        "Produced using Copernicus WorldDEM-90 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. "
        "Median surface elevation and highest land sample (metres). Local relief is the difference between the 95th and 5th percentiles, sampled on a 150 m lattice. "
        "Hills begin at 85 m local relief. Mountain hexes have ≥340 m relief, or a median ≥1,450 m and ≥160 m relief. A peak must reach 2,050 m with a median ≥1,500 m and ≥250 m relief.",
        ["Hill shading", "Relief classes", "Alpine peaks"],
        "Copernicus",
    ),
    (
        "etopo",
        "ETOPO1 global relief model",
        "NOAA National Centers for Environmental Information",
        "https://doi.org/10.7289/V5C8276M",
        "Public domain (U.S. Government work)",
        "2009 · 1 arc-minute",
        "Amante and Eakins (2009). Marine depths are sampled at hex centres from the ETOPO1 ice-surface model. Coastal cells adjoin land or have a measured bottom above −200 m. Lake depths are unknown.",
        ["Marine depth", "Coastal water"],
        "bathymetry",
    ),
    (
        "natural_earth",
        "Natural Earth · ocean, 1:10 million",
        "Natural Earth",
        "https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-ocean/",
        "Public domain",
        "v5.1.2",
        "Made with Natural Earth. Marine polygons distinguish ocean cells from inland permanent water and fill areas outside the WorldCover offshore mask.",
        ["Marine and inland water distinction"],
        "ne_10m_ocean",
    ),
    (
        "osm_hydro",
        "Albanian municipal boundaries and river courses",
        "© OpenStreetMap contributors, Geofabrik",
        "https://www.openstreetmap.org/copyright",
        "Open Database License 1.0 (ODbL)",
        "1 January 2026",
        "Mapped municipal relations are joined to INSTAT administrative codes. Municipalities grouped by qark define the 12 qark territories. Hex ownership uses land cell centres. River lines come from waterway=river in the same Albania extract, merged by name and simplified. "
        "The display hierarchy follows segment length. Short unnamed reaches and reaches inside lake hexes are omitted. OSM-derived data are available under ODbL.",
        ["Qark and municipality ownership", "River courses"],
        "albania-",
    ),
    (
        "osm_kosovo_admin",
        "Kosovo districts, municipalities and rivers",
        "© OpenStreetMap contributors, Geofabrik",
        "https://download.geofabrik.de/europe/kosovo.html",
        "Open Database License 1.0 (ODbL)",
        "1 January 2026",
        "All 38 municipal relations and their administrative centres were extracted from the dated Kosovo PBF. "
        "Membership in seven districts is taken from the subarea roles of the corresponding district relations. "
        "County areas are geodesic areas of the full polygons. Rivers are joined by name and deduplicated by OSM way identifier across both extracts.",
        [
            "Municipal territories",
            "Districts",
            "Administrative centres",
            "River courses",
        ],
        "kosovo-",
    ),
    (
        "ask_geo_codes",
        "Kosovo census municipal identifiers",
        "Kosovo Agency of Statistics (ASK)",
        "https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/tab04census.px",
        "© Kosovo Agency of Statistics · official census classifications",
        "2024 census",
        "The municipality dimension of ASKdata's demographic census table gives codes 1–38 and the Albanian municipality names, "
        "including separate southern and northern Mitrovicë municipalities. Atlas identifiers retain the code with a two-digit XK- prefix.",
        ["Administrative identifiers", "Municipal joins"],
        "ask-municipality-codebook",
    ),
    (
        "kepa_water",
        "Status report of water in Kosovo 2020",
        "Kosovo Environmental Protection Agency (KEPA)",
        "https://ammk-rks.net/assets/cms/uploads/files/Publikime-raporte/ANGLISHT_WEB.pdf",
        "Published report, © KEPA. Citation of hydrological facts.",
        "2020",
        "Figure 11 and table 4 identify the drainage basins, including Sitnica and Ibër, and the tributaries of Drini i Bardhë. "
        "The reservoir inventory includes Ujmani/Gazivoda, Batllava, Badovc, Radoniq and Përlepnica. The map uses the geometry observed in OpenStreetMap, "
        "without imputing lake depths, reservoir volumes or river discharge to individual cells.",
        ["River basins", "Reservoir identification"],
        "kepa-status-of-water",
    ),
]


def main():
    files = json.loads((INPUT / "terrain-manifest.json").read_text())
    sources = []
    for (
        ident,
        title,
        publisher,
        home,
        license,
        vintage,
        descrip,
        uses,
        prefix,
    ) in RECORDS:
        parts = [
            {
                "file": k,
                "url": v["url"],
                "sha256": v["sha256"],
                "bytes": (RAW / k).stat().st_size,
            }
            for k, v in files.items()
            if k.startswith(prefix)
        ]
        sources.append(
            {
                "id": ident,
                "title": title,
                "publisher": publisher,
                "homepage": home,
                "license": license,
                "vintage": vintage,
                "description": descrip,
                "used_for": uses,
                "files": parts,
            }
        )
    (INPUT / "terrain-sources.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
