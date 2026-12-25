# Note sull’atlante

I collegamenti aprono le singole viste di [AlvaCiv online](https://xhu96.github.io/Civilization/). Per la classifica condivisa consulta le [istruzioni per il server locale](DEVELOPMENT.md#run-locally).

## Giocare ed esplorare nel tempo

Con **Play** trovi cinque luoghi al giorno tra Albania e Kosovo. Hai 30 secondi per ciascuno. Tocca la mappa per posizionare il segnaposto e conferma la scelta. Dopo la risposta puoi aprire la scheda del luogo e la sua fonte. Il giorno cambia a mezzanotte nel fuso di Tirana. Il comando di avvio include una classifica giornaliera condivisa tra i profili che raggiungono la stessa istanza, salvata in `data/local/daily-challenge.sqlite3`. Su un hosting esclusivamente statico il gioco salva la partita di allenamento nel browser. [Sfida di oggi](https://xhu96.github.io/Civilization/#challenge=daily)

La lente **Population density since 1975** usa le stime del Joint Research Centre per dieci date a intervalli di cinque anni. Seleziona un anno, sposta il cursore o premi **Play** nella legenda. Il collegamento conserva l'anno scelto. I colori rappresentano abitanti stimati per km² e hanno la stessa scala dal 1975 al 2020. I censimenti conservano le loro date nelle schede degli abitati e dei comuni. [Densità nel 1975](https://xhu96.github.io/Civilization/#lens=density-1975) · [GHS-POP R2023A](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php)

## Kosovo

Sono presenti 7 distretti, 38 comuni e 130 centri abitati. Per 123 centri la mappa riporta il conteggio per insediamento del censimento ASK 2024, compresi nove abbinamenti verificati fra grafie censuarie e cartografiche. Gli zeri del nord indicano solo le persone enumerate. Per 78 schede la fonte PDF marca il dato come indisponibile. [Confronto fra le tavole ASK](SETTLEMENT_POPULATION_REVIEW.md#un-secondo-controllo-su-83-schede). Nel totale nazionale di 1.602.515 residenti rientrano le stime ASK per Leposaviq, Zveçan, Zubin Potok e Mitrovica del Nord. [Tavole ASK per insediamento](https://ask.rks-gov.net/Releases/Details/8471) · [Tavola ASK per comune, con stime](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__1_Demographic_Characteristics/tab04census.px/)

La scheda di Tuxhec riporta 31 residenti enumerati nel 2024 con il nome Tugjec. Il segnaposto è stato corretto dal punto nella zona catastale di Sfircë a quello nella zona Tugjec (71107076), verificata presso l’Agenzia catastale del Kosovo. Vukosavljeviće ha un conteggio storico di 53 residenti nel 1981. La sua popolazione 2024 rimane sconosciuta. [Tugjec nel censimento ASK](https://askapi.rks-gov.net/Custom/e4183cd5-1a95-4dfc-a87c-4627e7d3396b.pdf) · [Geoportale catastale](https://geoportal.rks-gov.net/portal/main) · [Censimento 1981](https://publikacije.stat.gov.rs/G1981/Pdf/G19814001.pdf#page=406)

La griglia di 48.384 esagoni comprende 4.444 celle terrestri albanesi e 1.753 kosovare. Nella finestra di Rugova il bosco occupa una quota mediana del 72,5% e l’altitudine mediana è di 1.555 m. Nella finestra della Piana del Kosovo i coltivi raggiungono il 70% e la quota mediana è di 545 m. Cinque laghi artificiali kosovari hanno anche il contorno vettoriale. [Valle di Rugova](https://xhu96.github.io/Civilization/#country=XK&at=5580,294,3) · [Piana del Kosovo](https://xhu96.github.io/Civilization/#country=XK&at=6819,507,3) · [Bacino di Ujman](https://xhu96.github.io/Civilization/#country=XK&at=6162,-125,3)

Nel Kosovo sono mostrati 80 collegamenti stradali fra sedi comunali, ferrovie, aeroporto di Prishtinë, 60 siti economici e le quattro componenti del bene UNESCO «Medieval Monuments in Kosovo». L’Advisor Commerce mostra le tonnellate annue di merci e posta per tre coppie di aeroporti con Prishtinë. Mostra anche le esportazioni 2025 dall’Albania al Kosovo alla scala dei paesi e i totali merci Trainkos 2024 e 2025 alla scala dell’operatore. Il treno Prishtinë–Pejë e l’autobus Tiranë–Prishtinë hanno volumi merci sconosciuti. [Advisor Commerce](https://xhu96.github.io/Civilization/#country=XK&advisor=commerce)

| Resa kosovara | Osservazione ASK | Copertura |
|---|---|---|
| Cibo | Tonnellate raccolte di sei cereali nel 2025 | Nazionale |
| Produzione | 12.837 imprese attive nei settori NACE B–F nel 2024 | Nazionale |
| Oro | PIL a prezzi correnti in euro nel 2024 | Nazionale |
| Scienza | Residenti enumerati con istruzione terziaria nel censimento 2024 | Comunale, aggregata al distretto e al paese |
| Cultura | 40.500 visite nella tavola ASK 2024, di cui 35.000 alla Galleria nazionale e 5.500 a Ferizaj | Nazionale, due gallerie con conteggio su quattro elencate |

Per la galleria del Ministero della Cultura e quella di Peja la tavola 2024 riporta un trattino («nessun evento») e lascia il conteggio numerico vuoto. Il rapporto ASK 2025 amplia la copertura del 2024 a Hani i 2 Robertëve (1.000 visite) e Qahili (1.100), pubblicando 42.600 visite per quell’anno. La resa conserva la serie della tavola 2024. [Tavola ASK 2024](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Culture%20and%20sport__Culture%20Statistics/cultura02.px/) · [Rapporto ASK 2025, tavola 2](https://askapi.rks-gov.net/Custom/b1f3e631-903b-4533-aded-76be97b757d0.pdf#page=11)

La lente **Kosovo regional GDP** e l’Advisor Economy offrono le stime sperimentali ASK 2018–2021 in euro a prezzi correnti. I perimetri uniscono i comuni secondo la classificazione statistica ASK. Deçan, Malishevë e Novobërdë hanno un’appartenenza diversa rispetto ai distretti usati nella mappa generale. Nel 2020 la somma delle regioni è 522.000 euro sotto il totale nazionale della stessa tabella. Le cifre sono riportate come pubblicate. Il PIL 2024 della resa Oro è nazionale. [Apri il PIL regionale](https://xhu96.github.io/Civilization/#country=XK&lens=xk-gdp-2021&advisor=economy) · [Rapporto ASK](https://askapi.rks-gov.net/Custom/54ab93a9-061e-4b12-b850-dff45dd32637.pdf#page=13)

Le tavole ReKos 2024 sul lavoro coprono tutti i 38 comuni. La City View mostra occupati e disoccupati, tassi, settori NACE, professioni ISCO-08 e tipi di luogo di lavoro. L’Advisor Economy offre classifiche navigabili e l’Explorer espone gli stessi indicatori di partecipazione, occupazione e disoccupazione. Due lenti colorano la mappa per tasso di occupazione o disoccupazione. Le osservazioni si riferiscono ai residenti di 15–64 anni enumerati e lasciano fuori le stime demografiche settentrionali. [Apri il mercato del lavoro](https://xhu96.github.io/Civilization/#country=XK&lens=unemployment&advisor=economy) · [Tavole ASK](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__4_Labour%20market/) · [Rapporto ASK](https://askapi.rks-gov.net/Custom/cbf4dd9d-388b-4995-a05c-fc186921ad6e.pdf#page=183)

I dati immobiliari kosovari distinguono anche le abitazioni occasionali o secondarie e quelle usate da persone fuori dal campo di osservazione del censimento. L’atlante conta 99 comuni, 360 centri con stendardo o scheda città e 23 lenti. PIL, raccolti e imprese dei settori B–F per singolo comune kosovaro rimangono sconosciuti.

L’Advisor Land, l’Explorer e le schede delle sedi comunali mostrano gli ettari agricoli a disposizione delle famiglie del Kosovo e la quota di famiglie che possiedono o usano terra. I dati ReKos 2024 coprono i 38 comuni e si riferiscono alle famiglie enumerate. [Lente dei terreni agricoli](https://xhu96.github.io/Civilization/#country=XK&lens=agricultural_land) · [Tavola ASK](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__Agriculture/agri02.px/)

## Esplorazione e statistiche locali

- La ricerca dei luoghi aggiunge 4.218 località OSM. Selezionando un punto si apre il collegamento al suo comune. Le due località Hamallaj si distinguono per unità amministrativa. In Kosovo, 1.248 schede della ricerca riportano un conteggio ASK 2024 per abitato. La revisione delle località senza cifra ha aggiunto 88 conteggi in due fasi e corretto l’assegnazione dei due Vrellë. [Hamallaj](https://xhu96.github.io/Civilization/#country=AL&place=osm-728424913) · [Lubishtë](https://xhu96.github.io/Civilization/#country=XK&place=osm-2401263785) · [Livaxhë](https://xhu96.github.io/Civilization/#country=XK&place=osm-371547352)
- Culture include la sponda albanese di Ohrid, Lumi i Gashit e Rrajcë. Le schede espongono i punti di riferimento UNESCO. Le mappe ufficiali descrivono le superfici dei beni e le zone tampone. [Ohrid](https://xhu96.github.io/Civilization/#country=AL&site=wonder:ohrid-albania) · [Lumi i Gashit](https://xhu96.github.io/Civilization/#country=AL&site=wonder:lumi-i-gashit) · [Rrajcë](https://xhu96.github.io/Civilization/#country=AL&site=wonder:rrajce)
- Commerce mostra 70 osservazioni passeggeri Eurostat su 69 coppie fisiche del 2024, 52 per Tiranë e 17 per Prishtinë. Per Basilea/Mulhouse sono visibili separatamente le osservazioni di Francia e Svizzera. I totali 2025 di TIA e della linea Prishtinë–Pejë conservano la scala pubblicata. [Commerce](https://xhu96.github.io/Civilization/#country=XK&advisor=commerce) · [Basilea/Mulhouse](https://xhu96.github.io/Civilization/#country=XK&site=passengers:BKPR:LFSB) · [Fonti e metodologia](ALBANIA_NETWORKS.md)
- Economy ed Explorer confrontano gli occupati INSTAT nei tre macrosettori per i 12 qarqe nel 2024–2025. L’Advisor Energy e le schede degli impianti mostrano i MW installati e le misure di produzione 2025 in MWh o GWh alla scala del sito quando presente. [INSTAT, tavola 3.3](https://instat.gov.al/media/z2spcnzy/tregu-i-punes-2025____.pdf#page=51) · [ERE](https://ere.gov.al/images/files/2026/07/14/RAPORTI_VJETOR_2025.pdf#page=42) · [ERO](https://www.ero-ks.org/zrre/sites/default/files/Publikimet/Raportet%20Vjetor/Raporti%20vjetor%202025.pdf#page=95)
- La lente internet mostra le famiglie con linea fisica nel censimento albanese 2023 e le famiglie enumerate con connessione di tecnologia non specificata nel censimento kosovaro 2024. [Lente Albania](https://xhu96.github.io/Civilization/#country=AL&lens=household_internet) · [Lente Kosovo](https://xhu96.github.io/Civilization/#country=XK&lens=household_internet)
- Almanacco → Albania 2027 confronta le assegnazioni negli allegati della legge per 61 e 46 comuni. Il censimento albanese resta consultabile nella geografia del 2023. [Legge 100/2026, articoli 3 e 4](https://www.qbz.gov.al/pdf/491983b5a5b7102b5739d8a0a141cbc3b2e3d5004eac9f8ea63d648de1ec4888.pdf#page=2)
- Per l’Albania le schede di 174 località mostrano osservazioni storiche datate. Il censimento 2023, la serie storica dei villaggi e il registro civile mantengono le proprie definizioni. [Pustec](https://xhu96.github.io/Civilization/#country=AL&city=36&view=city) · [Vodicë](https://xhu96.github.io/Civilization/#country=AL&place=osm-712337114) · [Metodologia e registri](SETTLEMENT_POPULATION_REVIEW.md)

## Salari, redditi e affitti

Economy, Explorer e le City View mostrano le paghe medie lorde 2024 di INSTAT nei 61 comuni e nei 12 qarqe albanesi secondo la scala di ciascuna scheda. Per i 38 comuni kosovari è disponibile la paga dichiarata al fisco nel 2025, raggruppata per sede di registrazione del datore. Economy riporta il reddito disponibile equivalente alla scala nazionale. Housing mostra i canoni del campione Eurostat 2025 per tipi di abitazione in quartieri selezionati di Tiranë e Prishtinë. I redditi e i canoni mediani comunali restano sconosciuti. [Lente salari albanesi](https://xhu96.github.io/Civilization/#country=AL&lens=gross_wage&advisor=economy) · [Lente dichiarazioni kosovare](https://xhu96.github.io/Civilization/#country=XK&lens=declared_wage&advisor=economy) · [Scale e fonti](DATA_CONTRACTS.md#salari-redditi-e-affitti)

## Confronto con USciv

La tabella segue la copertura albanese dell’edizione originale di AlbCiv. La sezione Kosovo documenta l’estensione.

| In USciv | In Albania | Copertura e limiti |
|---|---|---|
| Terreno Canvas, tasselli procedurali, camera e minimappa | Stesso renderer e stessa arte. Celle con raggio di circa 1,56 km, 12 qarqe, 61 comuni, idrografia, coste ed entroterra dei paesi vicini | ESA WorldCover 2021 per la copertura, Copernicus GLO-90 per il rilievo. I bacini stretti del Drin e le opere portuali di Durrës hanno anche contorni OSM |
| Città e distretti | 230 centri posizionati, compresi i 61 capoluoghi comunali. City View con età, istruzione, sedi economiche, specializzazioni e comuni confrontabili | 33 centri hanno una popolazione urbana 2023 verificabile separatamente. Per gli altri il totale del centro rimane sconosciuto. I paesi minori costituiscono una selezione cartografica |
| Rese, lenti e classifiche | Tutte e cinque le rese, 15 lenti, schede nazionali, classifiche navigabili, 8 Advisor tematici e l’Explorer | Il PIL resta al livello nazionale e di qark. Le visite culturali misurate sono nazionali. I dati riservati delle imprese restano vuoti |
| Infrastrutture, risorse e meraviglie | Rete stradale e ferroviaria, 103 collegamenti documentati fra centri comunali, 4 porti, 2 aeroporti civili, 55 siti economici, Butrint, Berat e Gjirokastër | La misura della capacità installata è disponibile per tre centrali. L’inventario dei siti, delle strutture aeroportuali e dei collegamenti non è esaustivo |
| Archi commerciali | Cinque servizi di traghetto con terminali identificati e tre coppie di aeroporti con tonnellate annue di merci e posta Eurostat. Ogni arco ha una fonte e un collegamento condivisibile | Le tonnellate INSTAT 2025 sono totali per porto. I volumi delle singole tratte dei traghetti rimangono sconosciuti |
| Dashboard sociali ed economiche | People, Housing, Economy, Knowledge, Land, Energy & Resources, Culture, Commerce. L’Explorer confronta qarqe, bashki e insediamenti | Mancano serie locali comparabili su reddito e affitti, occupazioni professionali e pendolarismo. Per i capoluoghi senza conteggio urbano 2023 si veda la [verifica delle fonti per 29 abitati](ALBANIAN_SETTLEMENT_POPULATION.md). |

### Cosa misurano le rese albanesi

| Simbolo | Osservazione | Anno e geografia |
|---|---|---|
| Cibo | Tonnellate di cereali raccolti | 2025 · comune, qark e nazione |
| Produzione | Imprese attive produttrici di beni, esclusi gli agricoltori nella definizione del registro | 2024 · comune, qark e nazione |
| Oro | PIL a prezzi correnti, in lek albanesi (ALL) | 2024 · qark e nazione |
| Scienza | Residenti di almeno 15 anni con un titolo terziario | Censimento 2023 · comune, qark e nazione |
| Cultura | Visite registrate nelle istituzioni del patrimonio comprese nella serie INSTAT | 2025 · nazione |

Le quote e i denominatori compaiono nelle schede e nell’Almanacco. Un esempio è Tiranë, con 389.323 residenti nel centro urbano e 598.176 nel comune. Le targhe di specializzazione in City View indicano una concentrazione comunale e hanno una posizione schematica.

Tutti i 61 comuni albanesi hanno dati sui raccolti del 2025 di cereali, ortaggi, olive e uva da vigneto. La lente dei cereali mostra la scala comunale. I quattro raccolti si possono confrontare nell’Advisor Land e nell’Explorer. [Lente dei cereali](https://xhu96.github.io/Civilization/#lens=cereals) · [Advisor Land](https://xhu96.github.io/Civilization/#country=AL&advisor=land) · [Annuario agricolo INSTAT 2025](https://www.instat.gov.al/media/bcdfoosw/vjetari-statistikor-ne-bujqesi-_2025_final_20260612_4.xlsx)
