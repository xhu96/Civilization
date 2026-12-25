# From a satellite pixel to a wheat field

Pick a hex on the plain south of Lushnjë and zoom in. You can see little fields, each with its own rows of crops. How much of that picture came from a satellite?

The answer for one particular hex is **73% cropland, 17% grass, 5% trees and 5% built-up land**. That’s about as far as the land-cover data can take us. The direction of the furrows, the colours of the fields and the gaps between them are the work of a few drawing routines inherited from Andrej Karpathy’s [usaciv](https://karpathy.ai/usaciv/).

This is how those two parts of AlvaCiv fit together.

## Two hexes at the same zoom

| [Myzeqe plain, Lushnjë](https://xhu96.github.io/Civilization/#at=4915,3638,4.35) | [Albanian Alps, Tropojë](https://xhu96.github.io/Civilization/#at=5283,825,4.35) |
| --- | --- |
| [![Fields in the Myzeqe plain](../promo/screenshots/myzeqe.jpg)](../promo/screenshots/myzeqe.jpg) | [![Alpine terrain in Tropojë](../promo/screenshots/tropoje.jpg)](../promo/screenshots/tropoje.jpg) |
| Cell 31089 · median elevation 7 m · highest sample 11 m | Cell 11898 · median elevation 2,130 m · highest sample 2,589 m |

The numbers refer to the centre hex in each screenshot. Select either heading to open that hex in the live atlas.

[ESA WorldCover](https://doi.org/10.5281/zenodo.7254221) supplies the land cover. Its 2021 map has 10 m pixels. The [terrain builder](../pipeline/albania/world.py) resamples the classes onto a three-arcsecond grid using the nearest pixel, then samples points 150 m apart inside each hex. It counts the classified land samples to get the percentages. The most common class usually wins. One exception lets a town show up among surrounding fields once built-up land reaches 30%.

Elevation comes from a separate source, Copernicus DEM GLO-90. The builder takes the median height and measures how far apart the 5th and 95th percentiles are. A high plateau and a deep gorge can have similar median elevations. The spread tells the renderer something the median misses.

The mountain hex in the table has grass as its largest land-cover class. Its height and local relief also qualify it for the alpine artwork. You can see both decisions in [world.json](../web/data/world.json). Run this from the repository root to read the same records the browser gets.

```python
import json
from pathlib import Path

world = json.loads(Path("web/data/world.json").read_text(encoding="utf-8"))
for i in (31089, 11898):
    municipality = world["counties"][world["county"][i]]["name"]
    print(i, municipality, world["elev"][i], world["relief"][i])
    print({key: values[i] for key, values in world["pct"].items()})
```

You may notice the percentages for Tropojë add up to 58. The file carries six selected land-cover percentages, so classes such as bare ground and snow can account for the rest.

In the browser, [world.js](../web/js/world.js) prepares the colours and hill shading. [map.js](../web/js/render/map.js) decides how much detail fits at the current zoom. The [terrain artwork](../web/js/render/art/terrain.js) draws the fields, trees and peaks on Canvas.

## A lake can disappear between two mountains

The grid has 256 columns and 189 rows. At the reference latitude a hex measures about 3.1 km from tip to tip. A long, narrow reservoir can cross a dozen cells and occupy less than half of every one of them.

That was a problem on the Drin. A simple majority vote could turn the reservoir into a string of disconnected ponds. The builder accepts 28% water when the centre point is wet. But painting a whole hex blue can put the shore well up the hillside.

For three reservoirs on the Drin and five in Kosovo, the map also uses shoreline polygons from OpenStreetMap. The dry samples tell us what to draw on the banks. The polygon tells us where the water ends. Durrës needed similar attention at the scale of a quay or a breakwater.

The [terrain notes](../pipeline/albania/TERRAIN.md) give the sampling rules and [the input manifest](../pipeline/albania/input/terrain-manifest.json) records the source files. The [network notes](ALBANIA_NETWORKS.md) cover the harbour geometry.

## When two dots mean one village

The place index starts with dated OpenStreetMap extracts. The census supplies the counts. Joining them by name alone would get three quite different cases wrong.

**Gllogjan appears twice, correctly.** The village in [Pejë](../pipeline/albania/input/kosovo-statistics/settlements-17.json) has 296 residents. The one in [Deçan](../pipeline/albania/input/kosovo-statistics/settlements-01.json) has 761. The municipality is part of the match.

**Lubishtë also appeared twice.** The two map points were 123 metres apart, in the same cadastral zone in Viti. The [2024 census table](../pipeline/albania/input/kosovo-statistics/settlements-26.json) has a single row with 1,056 residents. The [gazetteer builder](../pipeline/albania/gazetteer.py) keeps one point and redirects the other ID so an old link still works.

**Livaxhë looked like a missing row.** The mapped village has the Serbian alias *Livađe*. [Footnote 27 of an OSCE report](https://cdn.osce.org/sites/default/files/f/documents/9/5/86274.pdf#page=9) pairs that name with *Livagjë*. That spelling leads to 306 residents in the [Graçanicë table](../pipeline/albania/input/kosovo-statistics/settlements-34.json). The cadastral zone agrees. The atlas keeps the map name, the census name and the evidence for the match.

The automatic pass reserves census rows already used by a city. It accepts a match only if the place points to one row and that row points back to one place within the municipality. Even an unpublished count can make the identity ambiguous.

That left 236 places in Kosovo for closer inspection. The review used [Kosovo Cadastral Agency maps](https://geoportal.rks-gov.net/portal/main), bilingual lists and municipal documents. Each proposed match went through a separate review. Of 98 candidates, 86 gained a count, including five published zeros. That left 150 places without a count at the end of the first review. The [review log](../pipeline/albania/input/kosovo-statistics/settlement-review.json) records the decisions, including the rejected ones.

### When the total checks out but the names disagree

In Graçanicë, adding the village rows gives 18,486 residents in two ASK publications. Yet five of the numbers are attached to different names. For [Çagllavicë in Graçanicë](https://xhu96.github.io/Civilization/#country=XK&place=osm-5438339900), the table by sex gives 1,387. The [population and households table](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__6_Sipas%20vendbanimeve__34%20Popullsia%20e%20komun%C3%ABs%20s%C3%AB%20Gra%C3%A7anic%C3%ABs%20sipas%20vendbanimit/PopEF34.px/), the sum of 18 [age groups](https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__Census%20population__6_Sipas%20vendbanimeve__34%20Popullsia%20e%20komun%C3%ABs%20s%C3%AB%20Gra%C3%A7anic%C3%ABs%20sipas%20vendbanimit/PopMosha34.px/) and [table 2.34 in the report](https://askapi.rks-gov.net/Custom/823d15fb-6fe5-4563-bed0-05dbc3d45f38.pdf#page=46) all give 1,243. The atlas uses 1,243 and links both readings. The separate count for Çagllavicë in Prishtinë is 8,487.

The [second check](SETTLEMENT_POPULATION_REVIEW.md#un-secondo-controllo-su-83-schede) supplied two missing counts and corrected three existing ones. It also found 78 places in the north where the online tables record zero people enumerated and the PDF marks the figure unavailable. Their cards explain the uncertainty. No one can infer from those zeros alone that the villages were empty.

## Where a number belongs

[Prishtinë](https://xhu96.github.io/Civilization/#country=XK&city=XK-19&view=city) has 143,469 residents in the urban settlement and 227,466 in the municipality according to the 2024 census. Both numbers answer reasonable questions. They need different labels.

Albania’s [2023 census tables](https://www.instat.gov.al/media/13652/tab7.xlsx) often stop at a larger area than the village on the map. A useful example is [Pustec](https://xhu96.github.io/Civilization/#city=36&view=city). The municipality has 1,843 residents. The separate settlement count for 2023 is blank.

There is a village figure on page 3 of [Albania’s Ramsar submission for Prespa](https://rsis.ramsar.org/RISapp/files/RISrep/AL2151RIS.pdf#page=3). A table supplied by the former commune lists 1,176 people in Liqenas, now Pustec, in **2009**. It appears in the historical section. Subtracting these two figures would tell you very little about population change because the boundaries differ as well as the dates.

The [settlement review](SETTLEMENT_POPULATION_REVIEW.md) also covers the 1927 population register, the 1989 census and the local records used to recover 212 historical observations for 174 places.

## One route, two reports

The same issue turns up in transport. A timetable can show that a ferry connects Durrës and Bari. It tells us nothing about how many tonnes travelled between those ports. The route record leaves that field empty.

Eurostat presented the opposite problem. For Prishtinë–Basel/Mulhouse, Switzerland reported 468,333 passengers in 2024 and France reported 200,039. Both observations name the same airport codes. The atlas draws one line and keeps both reports, without adding them together. That is how [70 passenger observations became 69 airport pairs](ALBANIA_NETWORKS.md#measured-passengers).

## What happens before the map ships

The Python [build sequence](../pipeline/__main__.py) writes a candidate set of JSON files to a temporary directory. The [validator](../pipeline/albania/validate.py) checks the grid, identifiers, source references and relationships between files before the build replaces the public data.

The daily challenge gets its own [selection pass](../pipeline/albania/challenge.py). A name or alias shared by multiple candidates can make a timed question unfair, even when search handles it perfectly. The builder filters those conflicts and rotates through municipalities to spread the smaller places around the map. The current pool has 307 locations in Albania and 300 in Kosovo.

To follow a figure back to its source, start with the Almanac or [source catalog](../web/data/sources.json). For a rebuild, see the [developer guide](DEVELOPMENT.md#build-the-data). The detailed [field definitions](DATA_CONTRACTS.md) are in Italian.
