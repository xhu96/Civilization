# Terrain, confini e idrografia di AlvaCiv

Il browser apre i JSON statici in `web/data/`. I comandi seguenti servono solo per rigenerare i dati dalla directory principale del progetto.

```sh
python3 -m pipeline.albania.terrain_inputs
uv run --script pipeline/albania/municipalities.py
uv run --python 3.14 --no-project --with 'osmium==4.3.1' --with 'shapely==2.2.0' --with 'pyproj==3.7.2' python -m pipeline.albania.kosovo_municipalities
uv run --python 3.14 --no-project --with 'numpy==2.5.5' --with 'rasterio==1.5.2' --with 'shapely==2.2.0' --with 'osmium==4.3.1' python -m pipeline.albania.world
python3 -m pipeline.albania.terrain_catalog
python3 -m pipeline.albania.terrain_checks
```

Il primo comando richiede Python 3.11+, scarica i file mancanti in `data/raw/albanian-terrain/` e verifica gli SHA-256 in `input/terrain-manifest.json`. Per un'edizione basata su una nuova revisione dei dati il maintainer può usare `--record` dopo averne verificato la provenienza. I due builder comunali ricostruiscono i rispettivi poligoni, le sedi e l'appartenenza regionale. I due GeoJSON inclusi permettono anche di costruire direttamente il mondo. Il catalogo genera `input/terrain-sources.json`, nel formato del catalogo di fonti dell'Almanacco.

## Griglia e resa delle tessere

La proiezione è equirettangolare con parallelo di riferimento a 41,15° N. Un chilometro corrisponde a 16 unità della mappa. Il raggio di ogni esagono è 1,5625 km sul parallelo di riferimento. Le distanze lette da questa proiezione sono approssimate. La griglia conserva la disposizione odd-r del renderer originale. Include 48.384 celle, in 256 colonne e 189 righe, per l'Albania, il Kosovo e il contesto adriatico e balcanico. Le 24 righe aggiunte a nord mantengono la griglia già usata in Albania. Per le coordinate storiche dei link si applica uno scarto verticale di 900 unità.

1. Il builder legge le categorie ESA WorldCover 2021 v200 a 10 m, ricampiona a vicino più prossimo su una griglia di 3 secondi d'arco e osserva questa griglia su un reticolo con passo di 150 m entro ogni esagono. Le percentuali di bosco, coltivo, vegetazione erbacea, arbusti, zone edificate e umide hanno come denominatore i campioni terrestri classificati. Per un esagono con almeno il 30% dei campioni edificati prevale la classe urbana. La classe di alberi non distingue specie e il prodotto non distingue i pascoli dagli altri terreni erbosi.
2. Dagli stessi punti il builder legge il modello di superficie Copernicus GLO-90. La mediana dà l'elevazione. Il 95° percentile meno il 5° dà il dislivello locale. Le soglie per colline, montagne e cime sono presenti in `world.py` e nell'Almanacco. Un bosco può sorgere su terreno pianeggiante o montuoso.
3. ETOPO1 fornisce la profondità del mare al centro della cella. Natural Earth 1:10m identifica il mare aperto, anche dove WorldCover termina al largo. La maggioranza di acqua permanente definisce una cella d'acqua. Se il centro è acqua, il 28% è sufficiente a conservare tratti stretti. I tre bacini del Drin e cinque bacini cartografati nel Kosovo seguono i contorni vettoriali OSM a tutte le scale. Nelle celle miste che intersecano questi bacini, i campioni asciutti forniscono lo sfondo terrestre e il poligono individua l’acqua. Le celle d’acqua contigue al mare e con quota ETOPO negativa sono incluse nella costa. Il livello zero nella rappresentazione dei laghi è una convenzione del renderer. La profondità dei laghi resta sconosciuta.
4. I poligoni OSM generalizzati, associati ai codici INSTAT o ASK, assegnano ogni centro di cella terrestre al comune e alla regione di appartenenza. Per l’Albania sono rappresentati 61 comuni, 12 qarqe e 4.444 esagoni terrestri. Per il Kosovo figurano 38 comuni, 7 distretti e 1.753 esagoni terrestri. I contorni comunali seguono le celle e appaiono con lo zoom. Le geometrie generalizzate sono in `input/municipalities.geojson` e `input/kosovo-municipalities.geojson`. Le aree in km² sono calcolate sulle geometrie integrali prima della semplificazione. Gli assi fluviali OSM sono semplificati e riuniti per nome. La loro gerarchia grafica indica la lunghezza cartografica del tratto.
5. `world.py` scrive gli array `cover`, `pct`, `elev`, `elev_max`, `water`, `relief`, `owner` e `county` nel contratto v2. `web/js/world.js` ne prepara i colori e l'ombreggiatura. `web/js/render/map.js` richiama l'arte originale in `render/art/terrain.js`: un esagono della Myzeqe con `cover=7` e `relief=0` attiva il disegno dei campi. Un esagono delle Alpi con `relief=3` attiva la cima alpina. La mappa non carica immagini di rilievo.

## Riscontri del build

- Myzeqe, finestra 19,52–19,70° E e 40,77–40,97° N. Cinquantacinque esagoni terrestri albanesi, mediana del 57% di coltivi e quota mediana di 9 m.
- Alpi Albanesi, finestra 19,70–19,98° E e 42,35–42,51° N. Sessantadue esagoni terrestri albanesi, mediana di 1.573 m e classe mediana di cima alpina.
- Porto di Durrës, 19,45° E e 41,30987° N. Il centro del porto cade in un esagono urbano pianeggiante accanto all'Adriatico.
- Bacini del Drin. Senza il dettaglio vettoriale, quattro centri di celle-lago ricadrebbero nel poligono di Fierzë, uno in Vau i Dejës e nessuno in Koman. I tre perimetri OSM mantengono visibile anche il tratto stretto di Koman.
- I 61 poligoni e il relativo file GeoJSON sono stati rigenerati dal PBF datato e dalle tavole INSTAT. Lo SHA-256 del risultato è `e4a01db499a3cc0b2815205db4675e9014174d3504272858526ae7761c7ca5c3`.

- I 38 comuni del Kosovo hanno un codice ASK, un poligono OSM e una sede amministrativa presente nel ruolo `admin_centre`. Le relazioni `subarea` associano ciascuno a uno dei sette distretti. I codici `KS01`–`KS07` sono chiavi dell’atlante. Lo SHA-256 del GeoJSON è `f0e294ab460bb8937a60b809d4d6bbaf743cdc58ab1fc9b839af17dd44cfa910`.
- Bjeshkët e Nemuna, finestra di Rugova 20,03–20,22° E e 42,65–42,78° N. Nelle 26 celle terrestri del Kosovo la quota mediana è 1.555 m, la mediana della copertura arborea è 72,5% e il rilievo mediano è montano. Nella finestra ricade il Lumbardhi i Pejës, tributario del Drini i Bardhë.
- Pianura di Fushë Kosovë, 21,00–21,10° E e 42,54–42,65° N. Nelle 21 celle terrestri la quota mediana è 545 m, la quota mediana di coltivi è 70% e il rilievo mediano è pianeggiante. La Sitnica attraversa l'area e appartiene al bacino dell'Ibër.
- Il perimetro di Ujman/Gazivoda attraversa la frontiera con la Serbia. I contorni di Batllavë, Badoc, Radoniq e Përlepnicë seguono anch’essi le sagome OSM. Nel JSON, `reservoirOutlines` conserva anelli proiettati, nome e URL di ciascuna entità OSM. Le finestre di confronto, gli assi fluviali e gli estremi di Ujman sono verificabili con `python3 -m pipeline.albania.terrain_checks`.

## Fonti e diritti

- © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. Zanaga et al. (2022). [Dataset v200](https://doi.org/10.5281/zenodo.7254221) · [CC BY 4.0](../../docs/licenses/CC-BY-4.0.txt).
- Produced using Copernicus WorldDEM-90 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. [Distribuzione AWS, release 2021](https://registry.opendata.aws/copernicus-dem/) · [Licenza Copernicus DEM](../../docs/licenses/Copernicus-DEM-license.pdf).
- Amante e Eakins (2009), NOAA NCEI. Modello ETOPO1 a un minuto d'arco, opera del governo degli Stati Uniti. [Dataset e citazione](https://doi.org/10.7289/V5C8276M).
- Made with Natural Earth. Poligoni oceanici Natural Earth v5.1.2 in pubblico dominio. [Dati e condizioni](https://www.naturalearthdata.com/about/terms-of-use/).
- © OpenStreetMap contributors. Confini, identificativi e tracciati idrografici derivati dall'estratto Albania di Geofabrik del 1° gennaio 2026. I dati derivati da OSM sono distribuiti con licenza ODbL 1.0. [Estratto](https://download.geofabrik.de/europe/albania/albania-260101.osm.pbf) · [Attribuzione](https://www.openstreetmap.org/copyright) · [Licenza ODbL](../../docs/licenses/ODbL-1.0.txt).
- © INSTAT – Institute of Statistics. Codici comunali, raggruppamento nei qarqe e conteggi disponibili nel file dei confini. [Classificazione amministrativa](https://www.instat.gov.al/en/documentation/classifications/version/?verId=3488) · [Politica di diffusione](https://www.instat.gov.al/media/nvfpwhqj/dissemination-policy-guideline.pdf).

- © OpenStreetMap contributors. Distretti, comuni, sedi, fiumi e bacini del Kosovo provengono dall'estratto Geofabrik del 1° gennaio 2026. [Estratto Kosovo](https://download.geofabrik.de/europe/kosovo/kosovo-260101.osm.pbf) · [Licenza ODbL](../../docs/licenses/ODbL-1.0.txt).
- Agjencia e Statistikave të Kosovës (ASK). I codici e i nomi comunali provengono dalla dimensione comunale del censimento 2024. [ASKdata, codebook della tavola censuaria](https://askdata.rks-gov.net/api/v1/en/ASKdata/Census%20population/1_Demographic_Characteristics/tab04census.px).
- Kosovo Environmental Protection Agency. Riferimento per nomi dei bacini e drenaggio in Rugova e nella pianura del Kosovo, figura 11 e tavola 4 del rapporto sulle acque. [Rapporto KEPA, 2020](https://ammk-rks.net/assets/cms/uploads/files/Publikime-raporte/ANGLISHT_WEB.pdf).
