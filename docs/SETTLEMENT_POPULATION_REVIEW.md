# Popolazione dei centri abitati

## Kosovo, censimento 2024

Il perimetro della revisione è costituito da 236 luoghi privi di conteggio, di cui 229 punti della ricerca e sette stendardi. Le fonti geografiche e statistiche hanno ruoli distinti. Il geoportale della Kosovo Cadastral Agency restituisce il comune e la zona catastale al punto OSM. Il layer bilingue `Vendbanimet` fornisce i nomi e la posizione ufficiale dell’abitato. Il conteggio è quello della riga per abitato nelle 38 tavole ReKos di ASK. [Geoportale KCA](https://geoportal.rks-gov.net/portal/main) · [Tavole ASK](https://ask.rks-gov.net/Releases/Details/8471)

I nomi storici dell’indice OSCE/UNHCR sono stati confrontati con il perimetro comunale odierno. Gli elenchi comunali e le fonti bilingui aiutano a distinguere un alias da un omonimo o da una frazione. Dove il ruolo del punto è incerto, il registro conserva le prove e il valore resta sconosciuto. Alcune osservazioni storiche sono servite a identificare la riga corretta. Il valore principale del dossier è quello del 2024. [Indice OSCE/UNHCR](https://cdn.osce.org/sites/default/files/f/documents/3/5/17786.pdf#page=184)

Due revisori estranei agli abbinamenti controllano i lotti. Il builder conferma nome, valore, comune e URL della riga ASK nei dati fissati, riserva le righe già in uso e controlla l’univocità. Le riassegnazioni di una riga già pubblicata richiedono la precedente osservazione esatta. Gli identificativi dei punti restano validi.

Su 236 esiti sono state valutate 98 attribuzioni e accettati 86 nuovi conteggi, di cui cinque zeri. Al termine del primo controllo 150 punti erano ancora senza conteggio. Il registro riporta per ogni ID le conclusioni della ricerca e del revisore, il contesto catastale, la tavola ASK e le eventuali differenze rispetto alla pubblicazione per sesso ed etnia. Nei nove casi in cui PxWeb riporta zero e il totale del PDF è indisponibile, il dato resta sconosciuto. Per due nuove attribuzioni a Graçanicë la verifica è rimasta aperta fino al confronto delle altre tavole. [Registro dei 236 casi](../pipeline/albania/input/kosovo-statistics/settlement-review.json) · [Rapporto ASK per sesso ed etnia](https://askapi.rks-gov.net/Custom/823d15fb-6fe5-4563-bed0-05dbc3d45f38.pdf)

Per Vrellë e Gadimës, il piano di Lipjan riporta 157 persone nel 2011, come la riga «Vrellë» di ASK, che nel 2024 riporta 110. La seconda riga, Vrellë e Goleshit, passa da 336 nel 2011 a 531 nel 2024. Il nuovo abbinamento mette in relazione entrambe le righe e i due punti conservano gli ID precedenti. [Piano comunale di Lipjan, p. 196](https://lipjan.rks-gov.net/wp-content/uploads/2023/04/2023040720Vleresimi20i20Gjendjes20Ekzistuese20PZHK20I20LIPJANIT20202320-202031.pdf#page=196)

### Un secondo controllo su 83 schede

Nella [tavola per sesso](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__6_Sipas%20vendbanimeve__34%20Popullsia%20e%20komun%C3%ABs%20s%C3%AB%20Gra%C3%A7anic%C3%ABs%20sipas%20vendbanimit/PopSex34.px/) i conteggi di cinque abitati di Graçanicë risultano associati a nomi diversi da quelli riportati nella [tabella 2.34 del rapporto ASK](https://askapi.rks-gov.net/Custom/823d15fb-6fe5-4563-bed0-05dbc3d45f38.pdf#page=46). La somma dei 17 abitati è 18.486 in entrambe le serie. Per decidere quali valori usare abbiamo confrontato per nome, nello stesso comune e anno, la [popolazione nella tavola delle famiglie](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__6_Sipas%20vendbanimeve__34%20Popullsia%20e%20komun%C3%ABs%20s%C3%AB%20Gra%C3%A7anic%C3%ABs%20sipas%20vendbanimit/PopEF34.px/), la somma delle 18 [classi di età](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__6_Sipas%20vendbanimeve__34%20Popullsia%20e%20komun%C3%ABs%20s%C3%AB%20Gra%C3%A7anic%C3%ABs%20sipas%20vendbanimit/PopMosha34.px/) e il rapporto. I tre risultati coincidono per tutti e 17 gli abitati del 2024. Si tratta di prodotti dello stesso censimento. La decisione è dell’atlante e non è una rettifica ufficiale di ASK.

| Abitato ASK | Per sesso | Famiglie, età e rapporto | Effetto |
| --- | ---: | ---: | --- |
| Çagllavicë | 1.387 | 1.243 | Nuovo conteggio |
| Llapllasellë | 1.779 | 1.387 | Nuovo conteggio per Llapnasellë |
| Preoc | 469 | 1.779 | Correzione di Preocë |
| Shushicë | 560 | 469 | Correzione |
| Kishnicë | 1.243 | 560 | Correzione |

Çagllavicë ricade in due comuni dopo il decentramento. La [parte di Çagllavicë nel comune di Prishtinë](https://askapi.rks-gov.net/Custom/823d15fb-6fe5-4563-bed0-05dbc3d45f38.pdf#page=33) conserva il proprio conteggio di 8.487 persone. I due nuovi conteggi portano a 88 le aggiunte nel gruppo dei 236. Ne restano 148 senza una cifra separata.

Per Leposaviq, Zubin Potok e Zveçan le tavole per sesso e per famiglie concordano su 171 abitati. Su 99 righe indicano zero persone censite, ma la [legenda del PDF](https://askapi.rks-gov.net/Custom/823d15fb-6fe5-4563-bed0-05dbc3d45f38.pdf#page=8) usa «:» per i dati indisponibili. Le 78 schede interessate già collegate (17, 44 e 17) mantengono lo zero riferito alla sola enumerazione, con un avviso che la popolazione effettiva è ignota. Le stime comunali non vengono ripartite. Le altre 21 righe non generano nuovi abbinamenti. Il confronto non usa la serie per età del nord per attribuire conteggi ai villaggi.

Il [registro dei riscontri](../pipeline/albania/input/kosovo-statistics/settlement-checks/comparison.json) conserva fonti, impronte e pagine fisiche del PDF. Per rigenerare le estrazioni tramite POST JSON-stat2 si seleziona il 2024 e si mantengono tutte le voci delle altre dimensioni. Il [controllo](../pipeline/albania/settlement_checks.py) usa le etichette invece delle posizioni, verifica i totali e si interrompe se cambia una fonte. I dati di partenza e i verdetti iniziali restano consultabili.

## Albania, censimento 2023 e osservazioni storiche

Sono stati verificati tutti i 197 stendardi privi di conteggio per abitato. I 197 punti ricadono in 176 unità amministrative dei 61 comuni. Il riscontro indipendente ha consultato i 12 fascicoli INSTAT e il perimetro di ciascun punto nel layer ufficiale. Per 40 punti il nome coincide con quello di un’unità che comprende altri abitati. Per 122 il luogo è nominato nell’allegato alla legge 115/2014 senza una riga statistica propria. Per 34 lo stesso nome del punto è assente dall’elenco legale e la sua unità comprende più abitati. A Ksamil due documenti comunali differiscono sull’inclusione di Manastir. Tutti questi campi per abitato nel 2023 restano sconosciuti. [Fascicoli INSTAT 2023](https://www.instat.gov.al/en/themes/censuses/census-of-population-and-housing/publications/2023/main-results-of-the-population-and-housing-census-2023) · [Piano comunale di Sarandë, p. 39](https://bashkiasarande.gov.al/wp-content/uploads/2022/03/Plani-i-mbetjeve-Bashkia-Sarande.pdf#page=39)

Su 214 osservazioni storiche sottoposte a verifica, 212 sono state approvate per 174 luoghi. Il totale comprende 90 dei 197 stendardi, 83 luoghi presenti solo nella ricerca e una City View già dotata di conteggio recente. Le osservazioni compaiono in una sezione della scheda che indica anno, metodo e nome pubblicato dell’abitato. [Registro delle 197 schede e delle osservazioni storiche](../pipeline/albania/input/statistics/settlement-population-review.json)

| Fonte | Osservazioni incluse | Regola |
| --- | ---: | --- |
| [Registro statale 1927, pubblicato nel 1928](https://www.instat.gov.al/media/14160/shqiperia-1927-t-selenica-compressed-pdf24-3.pdf) | 131 | Il totale SHUMA è quello della località storica. Il registro è distinto dai censimenti generali. |
| [Annuario INSTAT 1991, tavola 25](https://www.instat.gov.al/media/14374/vjetari-statistikor-i-shqip%C3%ABris%C3%AB-1991_compressed.pdf#page=56) | 18 | Censimento del 2 aprile 1989 dei centri urbani, arrotondato al centinaio nella fonte. |
| [Scheda Ramsar di Prespa, p. 3](https://rsis.ramsar.org/RISapp/files/RISrep/AL2151RIS.pdf#page=3) | 27 | Nove villaggi con osservazioni comunali nel 1900, 1932 e 2009. Le tre righe del lago piccolo non hanno anno esplicito. |
| Fonti locali e studi documentati | 36 | Ogni riga indica il proprio metodo. Per esempio, la tavola di Vorë riporta il registro civile 2011. [Piano comunale, tav. 15](https://portavendore.al/wp-content/uploads/2018/12/PZhTNjV-Bashkia-Vore-min.pdf#page=35) |

Le due misure della serie di Himarë del 2004 e 2005 restano escluse per una discrepanza fra testo e grafico. Il dato INSTAT del 1989 è disponibile. Il valore indicato per Orikum in un rapporto ripete il totale dell’ex unità amministrativa. Le righe comunali e storiche respinte sono documentate separatamente nel registro. [Studio ZRC, p. 219](https://zalozba.zrc-sazu.si/sites/default/files/9789612540838.pdf#page=219)
