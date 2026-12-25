# AlvaCiv

**The Daily Map Challenge · Albania & Kosovo**

Finding Durrës on the coast is easy enough. How close can you get to a village in the hills above Berat when the names disappear?

AlvaCiv brings [Andrej Karpathy’s USciv](https://karpathy.ai/usaciv/) to Albania and Kosovo. You can follow the Drin from the mountains to the coast, look up a village in the census or try the daily challenge.

[![AlvaCiv trailer. The flags of Albania and Kosovo at sunrise.](promo/trailer/poster.jpg)](promo/trailer/AlvaCiv.mp4)

[Watch the full trailer](promo/trailer/AlvaCiv.mp4) · [Download the MP4](promo/trailer/AlvaCiv.mp4?raw=true) · [Listen to the soundtrack](promo/README.md#music) · [Guida in italiano](GUIDA.md)

## Run locally

The map data is already here. With Python 3.12–3.14 installed, run

```sh
git clone https://github.com/xhu96/Civilization.git
cd Civilization
python3 -m pipeline serve --port 8770
```

Open [AlvaCiv](http://127.0.0.1:8770/) and choose **Play daily challenge**. You get five places and 30 seconds each. Drop a pin within 3 km for 1,000 points. Everyone gets the same five places until midnight in Tirana.

If you lose your bearings, click the eagle. It brings both countries back into view. Your pin stays where you put it and the clock keeps ticking.

## Take your time

The atlas works without the timer. Try searching for `Gllogjan`. You’ll get two villages in Kosovo, one in Pejë and one in Deçan. Both are in the census. Finding out which population belonged to which dot took a little more work than drawing the dots.

![The AlvaCiv atlas with city banners, national statistics and map lenses](promo/screenshots/atlas.jpg)

With the server running, these links open directly in the atlas.

- [Prishtinë](http://127.0.0.1:8770/#country=XK&city=XK-19&view=city) has two population figures. One covers the urban settlement and the other includes the rest of the municipality.
- [The population density timeline](http://127.0.0.1:8770/#lens=density-1975) starts in 1975. Follow the road from Durrës to Tiranë as you move the slider to 2020.
- [Explorer](http://127.0.0.1:8770/#country=XK&advisor=explorer) lets you filter municipalities, compare them on a chart and jump back to the map. **Share** keeps your filters and axes in the link.

The interface opens in English. Under **☰ → Settings** you can switch to Italian or either Albanian locale. Search accepts local spellings, names without accents and aliases such as `Приштина`.

## How the map was made

[From a satellite pixel to a wheat field](docs/MAKING_THE_MAP.md) follows two actual hexes through the build. It also tells the story of a village that appeared twice, a reservoir that nearly disappeared and a population figure that belongs in 2009.

The **Almanac** gives the source, year and geographic scope of each indicator. A blank population means the figure is unknown. A zero means the source reported zero.

[Development and local builds](docs/DEVELOPMENT.md) · [Data contracts](docs/DATA_CONTRACTS.md) · [Source catalog](web/data/sources.json)

## Credits

Albania and Kosovo edition maintained by [Xhulio Lavdari](https://github.com/xhu96). Original USciv code, procedural artwork and icons by Andrej Karpathy, under the [MIT license](LICENSE). The map uses OpenStreetMap, ESA WorldCover, Copernicus DEM and statistics from INSTAT and the Kosovo Agency of Statistics, among other sources. See [data and artwork credits](docs/licenses/README.md) and [film and music credits](promo/README.md).
