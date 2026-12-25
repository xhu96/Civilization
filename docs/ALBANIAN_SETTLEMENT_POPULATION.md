# Verifica della popolazione dei 29 centri albanesi

L’audit successivo estende il controllo a 197 schede e documenta le osservazioni storiche in un campo dedicato. [Revisione della popolazione dei centri abitati](SETTLEMENT_POPULATION_REVIEW.md)

La verifica del 29 novembre 2026 ha esaminato le 29 sedi comunali prive di un conteggio distinto per l’abitato nell’edizione del 29 novembre. Per ciascuna è stata consultata la tavola 3.1 del censimento INSTAT 2023, con la geografia amministrativa dell’allegato alla legge n. 115/2014. Per 28 località la tavola riporta un’unità amministrativa omonima che comprende più insediamenti. Per Sofratikë riporta l’unità di Dropull i Poshtëm. Il 1º dicembre sono state verificate anche Jorgucat e Dermish. [Pubblicazioni INSTAT per qark](https://www.instat.gov.al/en/themes/censuses/census-of-population-and-housing/publications/2023/main-results-of-the-population-and-housing-census-2023) · [Allegato alla legge n. 115/2014](https://qeverisjavendore.gov.al/wp-content/uploads/2025/04/Ligj-115_2014-Per-ndarjen-administrativo-territoriale-te-njesive-te-qeverisjes-vendore-ne-RSH.pdf)

**Esito.** Nelle fonti consultate il conteggio dei residenti del singolo abitato nel 2023 rimane non verificato per tutti e 29. Il campo `population` resta `null` e il totale del comune resta disponibile nella propria riga. Il GeoData Hub di INSTAT diffonde il censimento per unità amministrative, comuni e qarqe. Le celle di 1 km² del WebGIS non forniscono direttamente conteggi per i confini dei singoli abitati. [Descrizione delle piattaforme INSTAT](https://www.instat.gov.al/en/about-us/activities/promotion-of-statistics/instat-honored-with-the-prestigious-esri-sag-award-2025/)

| Qark | Luoghi verificati e pagina della tavola 3.1 |
|---|---|
| Berat | Dimal. [INSTAT](https://www.instat.gov.al/media/225iiyv2/cens-2023-berati.pdf#page=108) |
| Dibër | Bulqizë, Klos. [INSTAT](https://www.instat.gov.al/media/qgbnn0iy/cens-2023-dibra.pdf#page=107) |
| Durrës | Krujë. [INSTAT](https://www.instat.gov.al/media/dlpbqp4m/cens-2023-durresi.pdf#page=108) |
| Elbasan | Belsh, Prrenjas. [INSTAT](https://www.instat.gov.al/media/lgfdceha/cens-2023-elbasani.pdf#page=109) |
| Fier | Divjakë, Lushnjë, Patos, Roskovec. [INSTAT](https://www.instat.gov.al/media/bzxpmqrq/cens-2023-fieri.pdf#page=107) |
| Gjirokastër | Këlcyrë, Sofratikë. [INSTAT](https://www.instat.gov.al/media/3gujdxaq/cens-2023-gjirokastra.pdf#page=109) |
| Korçë | Maliq, Pustec. [INSTAT](https://www.instat.gov.al/media/hm3clxly/cens-2023-korca.pdf#page=108) |
| Kukës | Krumë (Has), Kukës. [INSTAT](https://www.instat.gov.al/media/zlchcerr/cens-2023-kukesi.pdf#page=107) |
| Lezhë | Laç (Kurbin), Rrëshen (Mirditë). [INSTAT](https://www.instat.gov.al/media/o5dj0c2j/cens-2023-lezha.pdf#page=107) |
| Shkodër | Fushë-Arrëz, Pukë, Vau i Dejës. [INSTAT](https://www.instat.gov.al/media/t2ymsvam/cens-2023-shkodra.pdf#page=107) |
| Tiranë | Kamëz, Rrogozhinë, Vorë. [INSTAT](https://www.instat.gov.al/media/asud245y/cens-2023-tirana.pdf#page=107) |
| Vlorë | Delvinë, Finiq, Himarë, Konispol, Sarandë. [INSTAT](https://www.instat.gov.al/media/jrsa5pij/cens-2023-vlora.pdf#page=109) |

## Riscontri da tenere accanto alle tavole

- L’unità di Kukës comprende anche Gostil e Drinas. La cifra di 15.643 nella tavola 3.1 appartiene a quell’unità. Il consiglio di qark riporta anche una cifra aggiornata nel 2014 in una tabella distinta. [INSTAT, tavola 3.1](https://www.instat.gov.al/media/zlchcerr/cens-2023-kukesi.pdf#page=107) · [Consiglio del qark di Kukës](https://kqk.gov.al/ndarja-administrative/bashkia-kukes/)
- I siti comunali di Pustec e Sarandë citano cifre per il villaggio o la città senza indicare l’anno e la base del conteggio del singolo abitato. L’attribuzione al censimento 2023 rimane indimostrata. [Comune di Pustec](https://bashkiapustec.gov.al/pustec-info/) · [Comune di Sarandë](https://bashkiasarande.gov.al/bashkia-sarande/)

## Sedi di Dropull e Finiq

Il comune di Dropull indica **Jorgucat** come sede comunale e **Sofratikë** come sede dell’unità amministrativa Dropull i Poshtëm. Per l’atlante, il collegamento del comune (ID `32`) apre Jorgucat. Sofratikë resta ricercabile con il proprio ID `osm-728427924`. L’allegato della legge 100/2026 designa Sofratikë come centro di Dropull nella nuova geografia. L’articolo 3 mantiene la geografia amministrativa precedente fino all’insediamento degli organi eletti nel 2027. [Comune di Dropull, rapporto 2024, p. 3](https://www.bashkiadropull.gov.al/wp-content/uploads/2024/10/RAP.MONITORIMIT-8-MUJ.2024.pdf#page=3) · [Legge 100/2026, allegato, p. 13](https://www.qbz.gov.al/pdf/491983b5a5b7102b5739d8a0a141cbc3b2e3d5004eac9f8ea63d648de1ec4888.pdf#page=13)

Il comune di Finiq indica **Finiq** come sede provvisoria degli uffici. L’atlante conserva questo punto per il comune (ID `60`). La legge 115/2014 e l’allegato della legge 100/2026 indicano **Dermish** come centro comunale. Si può cercare il villaggio con l’ID `osm-728425275`. [Comune di Finiq](https://bfiniq.gov.al/organizimi-dhe-funksionimi-i-bashkise/) · [Legge 115/2014, p. 10](https://qeverisjavendore.gov.al/wp-content/uploads/2025/04/Ligj-115_2014-Per-ndarjen-administrativo-territoriale-te-njesive-te-qeverisjes-vendore-ne-RSH.pdf#page=10) · [Legge 100/2026, allegato, p. 27](https://www.qbz.gov.al/pdf/491983b5a5b7102b5739d8a0a141cbc3b2e3d5004eac9f8ea63d648de1ec4888.pdf#page=27)

Jorgucat ricade nell’unità di Dropull i Sipërm, Sofratikë in Dropull i Poshtëm, Finiq nell’unità omonima e Dermish in Dhivër. Tutte e quattro comprendono più abitati. La popolazione del singolo villaggio rimane sconosciuta. Il totale censuario comunale compare una volta per comune, sulla scheda della sede utilizzata dall’atlante. [INSTAT, Gjirokastër, tavola 3.1](https://www.instat.gov.al/media/3gujdxaq/cens-2023-gjirokastra.pdf#page=109) · [INSTAT, Vlorë, tavola 3.1](https://www.instat.gov.al/media/jrsa5pij/cens-2023-vlora.pdf#page=109)
