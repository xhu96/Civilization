# Giocare ad AlvaCiv

AlvaCiv è un atlante giocabile di Albania e Kosovo, basato su USciv di Andrej Karpathy. Puoi esplorare liberamente la mappa oppure provare la sfida geografica del giorno. [Apri AlvaCiv](http://127.0.0.1:8770/)

## Avvio

Esegui il comando dalla cartella principale del progetto.

```sh
python3 -m pipeline serve --port 8770
```

Apri il link locale nel browser. Il server usa la libreria standard di Python e salva la classifica in `data/local/daily-challenge.sqlite3`. Se ospiti solo la cartella `web/` su un server statico, puoi usare l’atlante e giocare in allenamento. I progressi dell’allenamento vengono salvati nel browser.

## Scegliere la lingua

Apri il menu ☰ in alto a destra e scegli **Settings** (Impostazioni). Nel menu della lingua trovi **Shqip (Shqipëri)**, **Shqip (Kosovë)**, **English** e **Italiano**. Alla prima visita l’interfaccia è in inglese. La scelta si applica subito e viene ricordata dal browser. Durante la sfida il cronometro continua anche con le impostazioni aperte.

Le due opzioni in albanese condividono l’albanese standard e adattano alcuni termini, come quelli per il censimento e le famiglie. Il paese del luogo determina la denominazione amministrativa. Le note nei dossier e nei rapporti seguono la lingua scelta, anche quando spiegano un conteggio mancante, una stima o una differenza tra fonti. I titoli delle pubblicazioni, i nomi degli abitati e i nomi scelti dai giocatori conservano la grafia di origine. I collegamenti condividono il luogo o la vista e rispettano la lingua del destinatario. `sq-XK` corrisponde alla variante regionale per il Kosovo in Unicode CLDR. [Dati locali Unicode per l’albanese](https://www.unicode.org/cldr/charts/45/summary/sq.html)

## La sfida quotidiana

1. Scegli **Gioca**. Se usi la classifica condivisa, puoi inserire un nome.
2. Leggi l’indizio e segna il luogo sulla mappa. Puoi spostare il segnaposto prima di confermare. Con la tastiera usa le frecce per spostare la mappa e **Usa il centro della mappa** per posizionarlo.
3. Ogni manche dura 30 secondi. Entro 3 km ottieni 1.000 punti. Oltre quella distanza il punteggio diminuisce. Allo scadere del tempo la manche vale zero.
4. Dopo la risposta puoi vedere il luogo, aprire la sua scheda e consultare la fonte. In cinque manche puoi totalizzare 5.000 punti.

Se perdi l’orientamento, tocca l’aquila per rivedere entrambi i paesi. Il segnaposto resta sul punto scelto e il cronometro continua. Usa la X per uscire.

La serie cambia a mezzanotte nel fuso di Tirana. Sulla stessa istanza i giocatori ricevono gli stessi cinque luoghi. Riaprendo la sfida dallo stesso profilo del browser ritrovi la partita del giorno. [Gioca alla sfida](http://127.0.0.1:8770/#challenge=daily)

## Esplorare la mappa

- Trascina per spostarti. Usa la rotella o due dita per regolare lo zoom. L’aquila guarda a sinistra per l’Albania e a destra per il Kosovo. Toccarla mostra l’intera mappa mantenendo le statistiche del paese selezionato e la lente attiva.
- Per cambiare paese usa il selettore accanto all’aquila. Confronta [il solo Kosovo](http://127.0.0.1:8770/#country=XK) con [la vista completa e la lente sul tasso di occupazione del Kosovo](http://127.0.0.1:8770/#country=XK&lens=employment_rate&overview=1).
- In **Mappa** puoi attivare i livelli, le risorse e la minimappa. Sul telefono trovi **Condividi** e la guida nel menu ☰. Le immagini e i link condivisi mantengono il contesto della mappa.
- Seleziona uno stendardo per aprire la scheda città. La ricerca accetta anche grafie senza accenti e gli alias disponibili. [Vista città di Tiranë](http://127.0.0.1:8770/#country=AL&city=50&view=city)
- Il menu **Lenti** contiene 23 lenti. Nella densità storica il cursore confronta dieci date fra 1975 e 2020 con una scala di colori comune. La legenda rimanda alla fonte. Sul telefono tocca **+** nella legenda per espandere i dettagli. [Densità nel 1975](http://127.0.0.1:8770/#lens=density-1975)
- Apri **Consiglieri → Esploratore** per confrontare comuni, regioni o centri abitati. **Condividi** conserva filtri, assi e inquadratura nel link. [Esploratore del Kosovo](http://127.0.0.1:8770/#country=XK&advisor=explorer)
- Nell’**Almanacco** trovi definizioni, anni, scale geografiche e condizioni d’uso delle fonti. Il conteggio di un centro abitato e la popolazione dell’intero comune hanno schede e significati distinti.
