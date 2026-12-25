# Contratti dati di AlvaCiv

Il frontend legge i file statici in `web/data/`. I nomi ereditati da [USciv](https://karpathy.ai/usaciv/) mantengono compatibili il renderer Canvas, gli stendardi, la City View e gli Advisor. In Albania `state` indica un qark e `county` una bashki. In Kosovo gli stessi campi indicano il distretto e il comune. Chi conserva una copia locale del progetto USA in `reference/usaciv/` trova il contratto originale in `docs/DATA_CONTRACTS.md` di quella copia.

## Paese selezionato e inquadratura

Il parametro `country=XK` seleziona le statistiche del Kosovo e, da solo, inquadra il Kosovo. `overview=1` indica la vista completa di entrambi i paesi. Il pulsante con l’aquila usa questa distinzione per condividere una vista come `#country=XK&lens=employment_rate&overview=1`. Il browser adatta lo zoom allo spazio disponibile, includendo la legenda mobile. Quando è presente, `at` mantiene la precedenza per le inquadrature scelte manualmente.

## Densità storica e sfida quotidiana

La lente temporale legge `web/data/density-history.json`. `cells` contiene gli indici degli esagoni dei due paesi nell’ordine di `world.json`. Per ogni elemento di `years`, il vettore corrispondente di `frames` contiene la densità stimata in abitanti/km². La fonte è il raster GHS-POP R2023A a 1 km in proiezione Mollweide equivalente. Su ciascun esagono si calcola la media delle celle raster pesata per la superficie di intersezione con il territorio del paese. Un pixel a zero rappresenta zero residenti stimati. Si escludono dal denominatore le aree senza dato. Le dieci date usano gli stessi limiti di colore. Le schede di censimento mantengono anno e scala propri. Il catalogo elenca i venti archivi originali con checksum e licenza CC BY 4.0. `python3 -m pipeline.albania.population_density --refresh` aggiorna l’estratto locale usando le dipendenze geografiche dell’ambiente di build. [Scheda dati del Joint Research Centre](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php)

`web/data/challenge-places.json` contiene i punti con coordinate WGS84, fonte, nome, comune, regione, paese e destinazione nell’atlante. Il catalogo esclude corrispondenze ambigue tra nomi e alias nello stesso comune. Per gli omonimi in comuni diversi l’indizio specifica il comune. Il calendario alterna i paesi e le categorie, con cinque obiettivi al giorno e almeno 120 giorni fra due apparizioni dello stesso punto. La distanza si misura sul grande cerchio. Entro 3 km si ottengono 1.000 punti, oltre questa distanza il punteggio decresce esponenzialmente con scala di 45 km. Dopo 30 secondi una risposta mancante vale zero. Il servizio locale conserva la partita del giorno per un identificatore casuale di browser. La versione statica conserva una partita di allenamento sul dispositivo. `#challenge=daily` apre la sfida del giorno.

## Coordinate e chiavi geografiche

La proiezione equirettangolare di `pipeline/albania/geo.py` usa longitudine e latitudine WGS84 in gradi. L'origine della mappa si trova a 15,96° E, 43,385868° N, con asse verticale verso sud. Il parallelo di riferimento è a 41,15° N. Un chilometro su quel parallelo corrisponde a 16 unità del renderer.

```text
km_lat = 111.195
km_lon = km_lat × cos(41.15°)
x = (lon − 15.96) × km_lon × 16
y = (42.88 − lat) × km_lat × 16 + 900
```

`world.json` versione 2 descrive una finestra di 11.000 × 7.050 unità e una griglia odd-r di 256 colonne × 189 righe, con esagoni a punta e raggio di 25 unità, pari a 1,5625 km. La posizione lineare è `cell = row * grid.cols + col`. Le righe dispari sono spostate di mezzo esagono verso destra. Tutti gli array per cella condividono gli stessi 48.384 indici.

| Campo | Significato |
| --- | --- |
| `world.owner[cell]` | Indice in `world.states`, da 0 a 11 per i qarqe albanesi, da 12 a 18 per i distretti del Kosovo. Il valore −1 indica acqua e −2 terra di contesto estera. |
| `world.county[cell]` | Indice in `world.counties`, da 0 a 60 per i comuni albanesi e da 61 a 98 per quelli del Kosovo. Il valore −1 indica assenza di appartenenza comunale. |
| `world.states[index].fips`, `.abbr` | Codice INSTAT del qark da `"01"` a `"12"` o chiave del distretto kosovaro da `"KS01"` a `"KS07"`. Il campo `country` vale `AL` o `XK`. I record di `states.json` seguono lo stesso ordine. |
| `world.counties[index].geoid` | Codice INSTAT del comune da `"1"` a `"61"` o codice ASK con prefisso da `"XK-01"` a `"XK-38"`. Identifica la riga di Explorer anche quando l'ordinamento a video cambia. |
| `cities[].id` | Codice del comune per la sua sede. Per gli altri abitati usa `osm-<id nodo>`. `municipality_id` collega ciascun abitato al proprio comune. |
| `x`, `y`, `cell` | Le prime due coordinate rappresentano il punto proiettato. `cell` è l'esagono di disegno o selezione. Una sede può usare l'esagono terrestre libero più vicino del proprio comune. |

## Dal raster all'esagono illustrato

`terrain_inputs.py` verifica i checksum degli input e `world.py` produce `web/data/world.json`. Per i confini, il centro delle celle terrestri è associato ai poligoni comunali OSM del 1° gennaio 2026. Il file conserva 4.444 celle terrestri albanesi e 1.753 celle terrestri del Kosovo. In Kosovo i distretti sono identificati dalle relazioni OSM e i codici comunali seguono la classificazione ASK 2024. [Input, licenze e rigenerazione del terreno](../pipeline/albania/TERRAIN.md)

| Dato del mondo | Unità e impiego |
| --- | --- |
| `cover`, `pct` | ESA WorldCover 2021 v200 fornisce la classe dominante e le quote `forest`, `crop`, `grass`, `shrub`, `wetland`, `developed` in percentuale intera 0–100 dei campioni terrestri classificati. La classe urbana ha priorità dal 30% di edificato. Le specie arboree e l'uso a pascolo sono sconosciuti. |
| `elev`, `elev_max`, `relief` | Sulla terra, mediana e massimo dei campioni del modello di superficie Copernicus GLO-90, in metri. Dislivello locale e quota determinano pianura, collina, montagna o cima. |
| `water` | 0 terra, 1 mare aperto, 2 costa, 3 lago. WorldCover e Natural Earth distinguono mare e acqua interna. `elev` marino deriva da ETOPO1. Lo zero usato dal renderer nei laghi lascia sconosciuta la profondità. |
| `tables`, `rivers` | Dizionari delle classi e segmenti OSM. Ogni fiume ha `name`, gerarchia grafica `rank` e polilinea proiettata piatta `pts`. |
| `geographicLabels`, `municipalBoundaries` | Posizioni degli idronimi e dei nomi dei paesi circostanti e abilitazione dei limiti comunali. Lo zoom regola la visibilità. |

`web/js/world.js` associa classi, colori e ombre agli indici. `web/js/render/map.js` disegna acqua, terra, arte procedurale, confini, città e siti. Un esagono della Myzeqe con `cover=7` e `relief=0` attiva i campi in `render/art/terrain.js`. Per i tre bacini del Drin il livello di dettaglio usa i perimetri OSM in `infrastructure.outlines`, conservando lo sfondo delle sponde nelle celle miste. `world.reservoirOutlines` applica lo stesso principio ai cinque bacini kosovari, compreso il perimetro transfrontaliero di Ujman/Gazivoda.

## Dal censimento alla City View e alle rese

I builder `statistics.py`, `stat_layers.py` e `kosovo_statistics.py` collegano le tavole pubblicate da INSTAT e ASK a confini e punti degli abitati. `cities.json` comprende 230 abitati albanesi e 130 kosovari, tra cui le 99 sedi comunali. Un valore individuale di `population` è documentato per 33 abitati albanesi e 123 kosovari. In Albania la corrispondenza richiede un’unità puramente urbana. In Kosovo la fonte è la riga del singolo abitato nella relativa tavola comunale ASK. Per gli abbinamenti verificati fra grafie si registrano `populationCensusName` e `populationMatchUrl`. La scheda di Tuxhec conserva il proprio ID pubblico e usa ora il nodo OSM nella zona catastale Tugjec. `historicalPopulation` contiene anno, residenti e fonte di un conteggio d’archivio. Le classifiche leggono `population`.

La City View legge i due campi `population` e `municipal_population` separatamente. Il primo alimenta lo stendardo della città. Per Tiranë (`50`) i due valori sono 389.323 e 598.176 nel 2023. Per Prishtinë (`XK-19`) sono 143.469 e 227.466 nel 2024. Le due osservazioni rimandano rispettivamente a `populationSourceUrl` e `censusSourceUrl`. Per quattro comuni settentrionali `estimated` e `populationNote` indicano la stima ASK inclusa nel totale comunale. Il dato per abitato e l’istruzione seguono il censimento ordinario. Il denominatore dell’istruzione è quello pubblicato insieme al relativo numeratore.

Su 83 record in `cities.json` e `gazetteer.json` il campo `populationReview` collega le fonti del 2024. Per `aligned` il dato è confermato da PopEF, PopMosha e PDF, mentre `sexTotal` conserva il valore diverso di PopSex. Per `enumerated` lo zero è un conteggio di persone censite, il PDF indica indisponibilità e la popolazione reale resta ignota. Le classifiche distinguono questi zeri. Il calendario della sfida mantiene la selezione dei luoghi della prima edizione per evitare che una correzione censuaria cambi partite già iniziate.

Quando manca un conteggio separato, `missingPopulationNote` può spiegare il limite nelle due schede dell’abitato. Il campo contiene il testo e una lista di fonti con etichetta e URL. La popolazione dell’abitato resta `null` e la nota non entra nelle classifiche.

`seatGeography` documenta il ruolo di alcune sedi nelle due schede del luogo. Il campo contiene `role`, `label`, `note` e `sources` con etichetta e URL. L’ID comunale `32` apre Jorgucat. Sofratikë ha una scheda di abitato distinta. L’ID `60` apre Finiq, sede provvisoria indicata dal comune. Una scheda separata documenta Dermish e l’allegato alla legge 100/2026. [Fonti sulle sedi e sulla popolazione](ALBANIAN_SETTLEMENT_POPULATION.md)

Le sedi comunali presentano età, abitazioni, istruzione e le eventuali specializzazioni del comune. Per la sede `footprint` contiene le sue celle amministrative. Per gli altri abitati identifica l’ancora cartografica. `citizens.json` fornisce i conteggi e i denominatori delle figure, e `districts.json` le specializzazioni misurabili. `null` indica un’osservazione sconosciuta o inapplicabile.

Le tavole ReKos 2024 `lc02`, `lc03` e `lc13` riportano dati sui residenti enumerati di 15–64 anni. Il builder verifica che i totali dei 38 comuni sommino al dato nazionale e che sezioni NACE, professioni ISCO-08 e tipi di luogo di lavoro sommino separatamente agli occupati, includendo le categorie sconosciute. Le occupazioni vengono dalla tavola 13 del rapporto ASK, con la riga dei dirigenti di Deçan dalla tavola 12. I luoghi di lavoro vengono dalla tavola 14. `municipalLabour` nelle schede delle sedi è un profilo dell’intero comune. La disoccupazione divide i disoccupati per la forza lavoro. Occupazione e partecipazione dividono rispettivamente gli occupati e la forza lavoro per i residenti enumerati di 15–64 anni. Le stime demografiche dei quattro comuni settentrionali sono fuori dal perimetro di queste tavole. I JSON sorgente e i metadati con checksum si possono aggiornare con `python3 -m pipeline.albania.extract_kosovo_statistics --labour` e `python3 -m pipeline.albania.extract_kosovo_labour_report` (richiede `pdftotext`). [Tavole ReKos sul mercato del lavoro](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__4_Labour%20market/) · [Rapporto comunale ASK](https://askapi.rks-gov.net/Custom/cbf4dd9d-388b-4995-a05c-fc186921ad6e.pdf#page=183)

`nation.countries.AL` e `nation.countries.XK` mantengono separati i profili nazionali. `countryYields` espone le cinque definizioni per paese con unità, periodo e fonte. `states.json` comprende i 12 qarqe e i 7 distretti. Le classifiche confrontano luoghi dello stesso paese.

| Resa | Albania | Kosovo |
|---|---|---|
| Cibo | Cereali raccolti in tonnellate nel 2025, comune, qark e paese | Somma delle tonnellate di sei cereali nel 2025, paese |
| Produzione | Imprese attive produttrici di beni nel registro INSTAT 2024, anche comunali salvo segreto statistico | 12.837 imprese attive nelle sezioni NACE B–F nel 2024, paese |
| Oro | PIL 2024 in lek correnti, paese e qark | PIL 2024 in euro correnti, paese |
| Scienza | Residenti di almeno 15 anni con titolo terziario nel 2023, dal comune | Residenti enumerati con titolo terziario nel 2024, dal comune |
| Cultura | Visite alle istituzioni del patrimonio coperte da INSTAT nel 2025, paese | Totale nazionale ASK di 40.500 visite nella tavola 2024. Due delle quattro gallerie hanno un conteggio numerico |

Per la Cultura in Kosovo, la tavola `cultura02` di ASK riporta 35.000 visite alla Galleria nazionale e 5.500 alla Galleria di Ferizaj. Le righe della Galleria del Ministero della Cultura e della Galleria di Pejë riportano il trattino che la fonte definisce «No event», senza conteggio numerico. Il rapporto ASK del 2025 amplia la copertura del 2024 a due altre gallerie e riporta 42.600 visite. La resa usa la tavola 2024. [ASK, tavola 2024](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Culture%20and%20sport__Culture%20Statistics/cultura02.px/) · [ASK, rapporto 2025, tavola 2](https://askapi.rks-gov.net/Custom/b1f3e631-903b-4533-aded-76be97b757d0.pdf#page=11)

## Lenti, classifiche e fonti

### Salari, redditi e affitti

`municipalWage` nelle City View delle sedi riporta due serie con coperture diverse. Per l’Albania sono le paghe medie mensili lorde INSTAT 2024 per i 61 comuni. I valori pubblicati per i 12 qarqe vanno in `states[].gross_wage`. Per il Kosovo sono le paghe dichiarate al fisco nel 2025 per comune di registrazione del datore. Il builder pesa le medie pubblicate per numero di record di dipendenti in ogni cella mensile di settore e forma giuridica. `observed` e `total` conservano la copertura. I gruppi senza paga pubblicata sono esclusi dalla media. Un dipendente può comparire in più mesi e il settore pubblico è registrato a Prishtinë. [INSTAT · Annuario 2025, tabelle per qark e comune](https://www.instat.gov.al/media/hj4bq120/vjetari-statistikor-rajonal-2025.pdf#page=6) · [ATK · Employment 2025 e glossario](https://www.atk-ks.org/open-data/)

`incomeAndPay` è un elenco di osservazioni nazionali con periodo, unità e fonte. Include il reddito disponibile equivalente medio mensile dell’Albania per il 2024 (SILC 2025) e il reddito disponibile equivalente mediano annuo del Kosovo nell’osservazione Eurostat 2018. I redditi comunali restano sconosciuti. [INSTAT · SILC 2025](https://instat.gov.al/en/themes/social-condition/income-and-living-conditions-in-albania/publications/2026/income-and-living-conditions-in-albania-2025/) · [Eurostat · ilc_di03](https://ec.europa.eu/eurostat/databrowser/view/ilc_di03/default/table?lang=en)

`referenceRent` appartiene ai soli centri di Tiranë e Prishtinë. I suoi cinque valori sono canoni mensili 2025 in valuta locale, nell’ordine del prospetto Eurostat. Il campione copre tipi abitativi e quartieri scelti per confrontare il costo della vita dei funzionari internazionali. Le celle senza importo, le mediane comunali e gli affitti degli altri centri restano sconosciuti. [Eurostat · Rent prices 2025, tabella per città](https://ec.europa.eu/eurostat/documents/6939681/0/Booklet_2026_rents_2025_e_Final.pdf/d2cd0065-f017-16a7-dfa2-7dad9d6fa84b?t=1766065004758#page=6)

L’estratto offline `input/statistics/household-economy.json` si rigenera con `python -m pipeline.albania.household_economy <cartella dei file originali>`. Il modulo elenca i nomi, gli URL e le impronte dei quattro documenti richiesti.

`stat_layers.py` produce `lenses.json` e la tabella comunale `counties.json`. Ogni lente definisce `id`, `group`, `unit`, `format`, `scale`, `domain`, `ramp`, `source`, `description`, `note` e `values[cell]`. Il formato `pct` usa frazioni da 0 a 1. La quota di coltivi per cella, per esempio, passa da `world.pct.crop[cell] = 57` a `values[cell] = 0.57`. Le celle estranee al territorio osservato ricevono `null`.

Le lenti comunali ripetono l’osservazione su tutte le celle del comune. La lente albanese `cereals` segue i comuni e la lente `gdp` segue i qarqe. `sourceByCountry` e `descriptionByCountry` documentano fonti e copertura. Il PIL albanese in `nation.countries.AL.gdp` e `states[].gdp` è in ALL. La lente `gdp` è in milioni di ALL, mentre `gdp_pc` usa il dato pro capite INSTAT 2024.

Per l’Albania, `municipalAgriculture` nelle schede delle sedi comunali contiene le tonnellate di cereali, ortaggi, olive e uva da vigneto del 2025. L’Advisor Land e l’Explorer usano le stesse misure. L’estrazione legge i fogli `Prodhimi bime arash` e `Prodhimi_drufrutore`. Le somme comunali sono state verificate sui totali ufficiali per qark e paese. Da una copia del foglio originale, `python -m pipeline.albania.crop_yearbook <file.xlsx>` rigenera l’estratto. Fonte INSTAT e Ministero dell’Agricoltura e dello Sviluppo rurale. Elaborazione e visualizzazione AlvaCiv. [Agriculture Statistical Yearbook, 2025](https://www.instat.gov.al/media/bcdfoosw/vjetari-statistikor-ne-bujqesi-_2025_final_20260612_4.xlsx)

Per il Kosovo, `municipalAgriculture.agricultural_land` indica ettari agricoli a disposizione delle famiglie censite per proprietà o affitto. `households_with_land_share` divide le famiglie che possiedono o usano terra per il totale delle famiglie enumerate. La tabella ASK esclude le stime per i quattro comuni settentrionali. I valori si consultano in Land, Explorer e City View. `python -m pipeline.albania.extract_kosovo_statistics --agriculture` aggiorna il JSON sorgente. [ASK ReKos 2024, tabella agri02](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__Agriculture/agri02.px/)

Per il Kosovo `lenses.askRegionalGDP` contiene le stime sperimentali 2018–2021 in migliaia di euro correnti. `regionByCounty` collega gli indici comunali agli indici regionali secondo le tabelle 1–2 di ASK. Le quattro varianti della lente `xk-gdp-<anno>` usano la stessa scala di colore in milioni di euro e ridisegnano i confini sulla griglia. `differenceThousands` registra lo scarto fra somma delle regioni e totale nazionale pubblicato nella tabella 5. Le righe dei distretti amministrativi in `states.json` conservano il PIL a `null`. Il totale del 2024 proviene dalla pubblicazione nazionale già usata per la resa Oro.

In `counties.json`, `columns` definisce la posizione dei campi di ogni array in `rows`, e `fields` ne descrive unità e provenienza. `land_km2` misura l'area geodetica del comune, incluse le acque interne. `geoid`, `state`, `cbsa` e `cell` collegano la classifica al comune, al qark, alla sede e alla mappa. Il nome storico `cbsa` conserva qui l'identificatore della sede. Per gli indicatori, le rese e le lenti la chiave `source` rimanda al catalogo assemblato da `catalog.py` in `sources.json`. L'Almanacco espone titolo, editore, annata, licenza e collegamenti disponibili. I record di sito possono rimandare direttamente alla pagina o al rapporto specifico.

### Internet e occupazione

`household_internet` è il rapporto fra `connected_households` e `internet_households` per il comune. L’Albania usa la voce «Physical internet connection» della tavola 2.18 e le famiglie della tavola 3.7 dei fascicoli INSTAT 2023. Il layer percentuale CC BY-NC-ND dei 61 comuni è servito da riscontro indipendente. Le osservazioni distribuite derivano dai conteggi delle tavole INSTAT. Per il Kosovo, ASK ReKos 2024 misura la connessione con tecnologia e velocità non specificate. Il numeratore è la voce «Total / Internet connection» della tavola `tik02census` e il denominatore sono le famiglie enumerate di `agri02`, anche nei quattro comuni settentrionali. La scheda della sede indica la scala comunale con anno e fonti. [INSTAT, fascicoli dei qarqe](https://www.instat.gov.al/en/themes/censuses/census-of-population-and-housing/publications/2023/main-results-of-the-population-and-housing-census-2023) · [Riscontro INSTAT ArcGIS](https://www.arcgis.com/home/item.html?id=ee11f7ce1ded40138479151b38272c90) · [ASK, connessioni](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__Qasja%20n%C3%AB%20ICT/tik02census.px/) · [ASK, famiglie enumerate](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__Agriculture/agri02.px/)

I conteggi INSTAT degli occupati del 2024 e 2025 coprono agricoltura, industria e servizi per qark e paese. Sono stime annuali della Labour Force Survey. Gli arrotondamenti possono differire fra subtotali e totale. La resa Produzione del Kosovo somma le cinque sezioni NACE B–F dalla tavola nazionale ASK. [INSTAT, tavola 3.3](https://instat.gov.al/media/z2spcnzy/tregu-i-punes-2025____.pdf#page=51) · [ASK, tavola 1](https://askapi.rks-gov.net/Custom/e56df7b5-fe59-4973-b2bd-9f7f47e63648.pdf#page=10)

### Ricerca e geografia amministrativa

`gazetteer.json` contiene i toponimi OSM, eventuali alias, le coordinate originali e l’ID del comune. Gli abitati con una City View esistente usano il campo `city` per aprirla, mentre gli altri usano `place=osm-…`. Gli omonimi geografici restano punti distinti. Il file è caricato alla prima ricerca o all’apertura di un link a un nuovo abitato.

Per i punti del Kosovo, `settlementPopulation` conserva nome e residenti della riga ASK. `settlementCensus.tables` contiene gli URL delle 38 tavole comunali del 2024. Si confrontano nome e alias normalizzati con le righe per abitato dello stesso comune e si accettano soltanto corrispondenze univoche in entrambe le direzioni. Le righe già usate nelle City View, comprese quelle curate, sono riservate. Uno zero rappresenta un valore pubblicato. Le celle ASK mancanti e i punti non abbinati restano sconosciuti. I conteggi dei quattro comuni settentrionali riguardano i residenti enumerati. Le condizioni ODbL riguardano la geografia OSM. L’attribuzione e le condizioni delle tavole ASK sono riportate sotto Sources. [ASK, tavole per abitato](https://ask.rks-gov.net/Releases/Details/8471)

Una riconciliazione successiva aggiunge `settlementPopulation.identity` per i punti confermati dalle fonti geografiche, con collegamenti alla prova di identità. Il nome della riga ASK diventa cercabile. In Albania `populationHistory` conserva osservazioni per abitato antecedenti al 2023, attribuite a ciascuna City View o, se il luogo è presente solo nella ricerca, a `gazetteer.json`. Il campo specifica anno, metodo, scala, nome nella fonte, valore e URL. Per valori arrotondati la scheda mostra il simbolo ≈. Le serie storiche sono consultabili nelle schede e il campo censuario attuale conserva la propria definizione. [Metodologia e registri di verifica](SETTLEMENT_POPULATION_REVIEW.md)

`admin-2027.json` confronta gli allegati delle leggi 115/2014 e 100/2026 per tutti i 61 e 46 comuni. Le pagine PDF documentano il collegamento alla scala dell’unità e i trasferimenti di Rinas e Domje alla scala di villaggio. L’omologia delle suddivisioni urbane di Tiranë attende i limiti di dettaglio. Gli indicatori censuari continuano a usare l’assetto 2023. [Legge 115/2014](https://qeverisjavendore.gov.al/wp-content/uploads/2025/04/Ligj-115_2014-Per-ndarjen-administrativo-territoriale-te-njesive-te-qeverisjes-vendore-ne-RSH.pdf) · [Legge 100/2026](https://www.qbz.gov.al/pdf/491983b5a5b7102b5739d8a0a141cbc3b2e3d5004eac9f8ea63d648de1ec4888.pdf)

## Infrastrutture, risorse e commercio

| File | Contenuto e significato |
| --- | --- |
| `infrastructure.json` | `roads` e `rail` collegano indici di esagoni adiacenti. `corridors` conserva i percorsi stradali fra sedi, con distanza in km. `ports[].metric_tonnes` misura il tonnellaggio annuo del porto nell'anno indicato. Il totale di Durrës include MBM a Porto Romano. `airports` identifica strutture mappate. |
| `resources.json` | `types` definisce categorie, icone e unità. `value` indica MW installati quando disponibili. `generation[]` conserva anno, unità pubblicata, fonte, base della misura e valore normalizzato in MWh. Gli impianti senza misura propria restano privi di produzione attribuita. |
| `wonders.json` | Sei siti o componenti UNESCO in Albania e quattro componenti del bene «Medieval Monuments in Kosovo». Per Ohrid, Lumi i Gashit e Rrajcë, `representation="reference-point"` identifica un solo esagono e le coordinate ufficiali. La fonte UNESCO contiene le superfici. |
| `trade.json` | `zones[].id` identifica un terminale o un aeroporto e `anchor` il suo punto proiettato. `routes[].a` e `.b` identificano gli estremi. I sette servizi passeggeri (`kind="service"`) hanno archi di larghezza uniforme e `tons_k` a `null`. Le tratte misurate (`kind="freight"`) hanno due aeroporti identificati da codici ICAO. `measurement.tonnes` conserva il totale ufficiale pubblicato per `measurement.year`. `tons_k` esprime la stessa misura in migliaia di tonnellate metriche. |

Lo zoom regola la densità delle strade e dei binari. La selezione di un sito o di un arco commerciale apre la scheda con la fonte e le misure pertinenti. [Dettagli e fonti delle reti](ALBANIA_NETWORKS.md)

`measurement.ab_tonnes` e `measurement.ba_tonnes` seguono l’ordine degli estremi. Zero è uno zero pubblicato. `null` indica dato assente. Il totale è l’osservazione Eurostat, che può differire dalla somma delle direzioni per arrotondamento. L’arco rappresenta una coppia di aeroporti e l’anno mostrato nella scheda.

`trade.freight[]` contiene i totali merci pubblicati per periodo, fonte, unità e scala. `country-pair` indica il paese d’origine e quello di destinazione. `operator` indica il totale attribuito a un operatore. L’Advisor Commerce mostra queste osservazioni alla scala della fonte.

Le rotte `kind="passengers"` hanno `measurement.scope="airport-pair"` e un totale in `measurement.passengers` quando il dataset contiene un solo valore. Per Basilea/Mulhouse–Prishtinë `measurement.passengers` è `null` e `measurement.reports[]` conserva separatamente le due osservazioni. Le 70 osservazioni dei 16 dichiaranti identificano 69 coppie fisiche. I dati Trainkos restano in `trade.line_passengers[]` alla scala di linea, i totali aeroportuali in `infrastructure.airports[].passengers_total`. [Dati e fonti dei trasporti](ALBANIA_NETWORKS.md)

## Ripristino della vista e verifica

Il frammento URL conserva identificatori dei dati. Il nucleo dell'applicazione riconosce `country`, `lens`, `city`, `state` e `at=x,y,z`. Le prime due coordinate identificano il punto in unità della mappa, con lo scarto verticale storico `projection.shareOffsetY` applicato in lettura e `z = log2(scala / scala di inquadratura dell’Albania)`. Le estensioni registrano `view=city`, `advisor` e `site`. La ricerca, Explorer e le classifiche riutilizzano le chiavi di selezione del luogo. Esempi validi sono `#city=50&view=city`, `#lens=gdp&state=11`, `#advisor=explorer` e `#site=wonder:butrint`.

I link condivisi dall’Explorer includono `explore`, un oggetto JSON codificato nel frammento URL. Conserva il livello geografico, i filtri, le colonne visibili e le impostazioni degli assi del grafico. Queste impostazioni prevalgono sulle preferenze locali per la vista condivisa. I link precedenti con `advisor=explorer` aprono l’Explorer con le normali preferenze locali.

Dalla directory principale, `python3 -m pipeline.albania.validate` controlla copertura geografica, riconciliazione censuaria, dimensioni degli array e integrità dei collegamenti tra fonti, siti, terminali e rotte.
