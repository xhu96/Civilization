# AlvaCiv

**The Daily Map Challenge · Albania & Kosovo**

[Open AlvaCiv](https://xhu96.github.io/Civilization/) · [Play today’s challenge](https://xhu96.github.io/Civilization/#challenge=daily) · [Data sources](#data-sources) · [FAQ](#faq) · [Guida in italiano](GUIDA.md)

Finding Durrës on the coast is easy enough. How close can you get to a village in the hills above Berat when the names disappear?

Search more than 4,500 places across all 99 municipalities in Albania and Kosovo, or try today’s challenge.

https://github.com/user-attachments/assets/ae27423b-0d25-40b4-a6e1-940ba0c33276

[Download the trailer · 45.6 s, 1080p](promo/trailer/AlvaCiv.mp4?raw=true) · [Listen to the soundtrack](promo/README.md#music)

## What’s different from USciv?

AlvaCiv keeps the hand-drawn look and Canvas renderer of [Andrej Karpathy’s USciv](https://karpathy.ai/usaciv/). This edition adds a daily geography challenge and a redesigned interface for desktop and mobile.

You can look up individual villages in the census wherever separate counts are available. The atlas also includes [ferry routes from Durrës](https://xhu96.github.io/Civilization/#country=AL&advisor=commerce) and 45 years of population estimates.

Search works across languages, so `Prishtinë`, `Prishtine` and `Приштина` all take you to the same city.

## The daily challenge

You get five places and 30 seconds each. Drop a pin within 3 km for 1,000 points. Everyone gets the same five places until midnight in Tirana.

If you lose your bearings, click the eagle. It brings both countries back into view. Your pin stays where you put it and the clock keeps ticking.

## Take your time

The atlas works without the timer. Try searching for `Gllogjan`. You’ll get two villages in Kosovo, one in Pejë and one in Deçan. Both are in the census. Finding out which population belonged to which dot took a little more work than drawing the dots.

![The AlvaCiv atlas with city banners, national statistics and map lenses](promo/screenshots/atlas.jpg)

Try these views in the live atlas.

- [Prishtinë](https://xhu96.github.io/Civilization/#country=XK&city=XK-19&view=city) has two population figures. One covers the urban settlement and the other includes the rest of the municipality.
- [The population density timeline](https://xhu96.github.io/Civilization/#lens=density-1975) starts in 1975. Follow the road from Durrës to Tiranë as you move the slider to 2020.
- [Explorer](https://xhu96.github.io/Civilization/#country=XK&advisor=explorer) lets you filter municipalities, compare them on a chart and jump back to the map. **Share** keeps your filters and axes in the link.

The interface opens in English. Under **☰ → Settings** you can switch to Italian or either Albanian locale.

## Data sources

Zoom in on [the fields near Lushnjë](https://xhu96.github.io/Civilization/#at=4915,3638,4.35). Satellite observations tell us how much of that hex is cropland. The map draws the furrows for illustration.

| What you see | Where it comes from | What to look for |
| --- | --- | --- |
| Fields, forests and mountains | [ESA WorldCover 2021](https://doi.org/10.5281/zenodo.7254221) and [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/) | Land cover and elevation are sampled separately. A forest can sit on a plain or a steep slope. |
| Place names, roads and railways | [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) | A road on the map tells you where it runs. Scheduled services have their own sources. |
| Residents | [INSTAT 2023](https://www.instat.gov.al/media/13652/tab7.xlsx) for Albania and the [Kosovo Agency of Statistics, 2024](https://ask.rks-gov.net/Releases/Details/8471) | A village gets a population figure only when the source identifies that village separately. |
| [Population density since 1975](https://xhu96.github.io/Civilization/#lens=density-1975) | [European Commission, Joint Research Centre](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php) | The timeline shows estimates at five-year intervals through 2020. |
| Air passengers | Eurostat’s 2024 airport pairs, including [France](https://ec.europa.eu/eurostat/databrowser/product/page/AVIA_PAR_FR) and [Switzerland](https://ec.europa.eu/eurostat/databrowser/product/page/AVIA_PAR_CH) | One route can have two reports. [Prishtinë–Basel/Mulhouse](https://xhu96.github.io/Civilization/#country=XK&site=passengers:BKPR:LFSB) keeps both figures separate. |

For the year, geographic scope and source of each indicator, open the **Almanac** or browse the [source catalog](web/data/sources.json).

## How the map was made

[From a satellite pixel to a wheat field](docs/MAKING_THE_MAP.md) follows two actual hexes through the build. It also tells the story of a village that appeared twice, a reservoir that nearly disappeared and a population figure that belongs in 2009.

## FAQ

<details>
<summary>Why does Prishtinë have two population figures?</summary>

The 2024 census counted 143,469 people in the [urban settlement](https://xhu96.github.io/Civilization/#country=XK&city=XK-19&view=city). The municipality includes that same city and the surrounding settlements, for a total of 227,466.

</details>

<details>
<summary>Does a blank population mean nobody lives there?</summary>

A blank means we couldn’t verify a count for that place and year. A zero means the source reported zero. In [Pustec](https://xhu96.github.io/Civilization/#city=36&view=city), the 2023 census gives 1,843 residents for the whole municipality. The [2009 figure of 1,176](docs/MAKING_THE_MAP.md#where-a-number-belongs) comes from village records published in Albania’s Ramsar report on Lake Prespa.

</details>

<details>
<summary>How do you match a village to the census when the names differ?</summary>

Try searching for [Livaxhë](https://xhu96.github.io/Civilization/#country=XK&place=osm-371547352). The map also knows it as Livađe. [Footnote 27 of an OSCE report](https://cdn.osce.org/sites/default/files/f/documents/9/5/86274.pdf#page=9) pairs Livađe with Livagjë, the spelling in the census. The cadastral zone confirms the location. That’s how the 306 residents on the Livagjë row ended up on this map pin.

</details>

<details>
<summary>Can I compare household internet access across the border?</summary>

Read the [internet lens](https://xhu96.github.io/Civilization/#country=AL&lens=household_internet) with the survey questions in mind. Albania asked about a physical connection in 2023. Kosovo counted households reporting a connection in 2024 without specifying the technology. Neither figure measures speed.

</details>

<details>
<summary>Can I finish today’s challenge on another device?</summary>

The [public site](https://xhu96.github.io/Civilization/#challenge=daily) saves your progress in the browser where you started. A shared map link carries the view. Your guesses and scores stay on your device.

</details>

## Run locally

The map data is already here. With Python 3.12–3.14 installed, run

```sh
git clone https://github.com/xhu96/Civilization.git
cd Civilization
python3 -m pipeline serve --port 8770
```

Open the address printed in your terminal. The [public site](https://xhu96.github.io/Civilization/) saves progress in your browser. The Python server also provides a leaderboard for people using the same instance.

[Development and local builds](docs/DEVELOPMENT.md) · [Data contracts](docs/DATA_CONTRACTS.md)

## Credits

AlvaCiv by [Xhulio Lavdari](https://github.com/xhu96), based on [USciv](https://karpathy.ai/usaciv/) by Andrej Karpathy ([MIT](LICENSE)).

The map uses OpenStreetMap, ESA WorldCover, Copernicus DEM and statistics from INSTAT and the Kosovo Agency of Statistics, among other sources. See [data and artwork credits](docs/licenses/README.md) and [film and music credits](promo/README.md).
