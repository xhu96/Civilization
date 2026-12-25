# Developing AlvaCiv

## Run locally

The repository includes the map data. The [map build notes](MAKING_THE_MAP.md) walk through a few individual records. From its root, run Python 3.12–3.14 with the standard library.

```sh
python3 -m pipeline serve --port 8770
```

[Open AlvaCiv](http://127.0.0.1:8770/) · [Daily Challenge](http://127.0.0.1:8770/#challenge=daily) · [Prishtinë City View](http://127.0.0.1:8770/#country=XK&city=XK-19&view=city) · [Italian play guide](../GUIDA.md)

The Python server listens on the loopback interface. Players on the same instance share a daily leaderboard stored in `data/local/daily-challenge.sqlite3`. Set `ALBCIV_CHALLENGE_DB` to choose another local file. Git and the static build exclude the default database.

If Python cannot find `Europe/Tirane`, install the time zone database with `python3 -m pip install tzdata` in your Python environment. On systems with a different default text encoding, set `PYTHONUTF8=1` before running checks or rebuilding data.

## Check the project

```sh
python3 -m pipeline check
python3 -m unittest discover -s tests
```

For the browser checks, keep the local server running and use Node.js 20 or later in a second terminal.

```sh
npm ci
npx playwright install chromium webkit
npm run test:browser
```

The browser suite covers the daily challenge, shared links, place search, census figures and translations. It uses Chromium and WebKit, including an emulated iPhone 13. Set `ALBCIV_URL` to test a different local URL, including its trailing slash. Set `ALBCIV_CHROME` to use a specific Chromium executable.

## Preview the GitHub Pages build

The static edition saves daily progress in the browser. It includes the atlas, data and attribution files. The leaderboard requires the Python server.

```sh
python3 -m pipeline package
python3 -m http.server 8771 --bind 127.0.0.1 --directory dist
```

Open the [local static preview](http://127.0.0.1:8771/site/). With the preview running, use `npm run test:static` in another terminal to check the project path, practice mode and progress after a reload.

Packaging only writes to `dist/site/`. The [checks workflow](../.github/workflows/checks.yml) tests pushes and pull requests. Deployment is manual. The [live atlas](https://xhu96.github.io/Civilization/) is served by GitHub Pages. After checking a new map build, run the [Pages workflow](../.github/workflows/pages.yml) on the target branch to deploy it.

## Build the data

The terrain build uses the pinned Python environment and downloads source rasters, OSM extracts, and the original INSTAT workbooks from the providers. Their hashes are recorded in the source manifests. Larger inputs and the original workbooks are kept outside Git.

```sh
uv run --locked --python 3.14 python -m pipeline all
```

To retrieve only the original workbooks, run `python3 -m pipeline.albania.workbooks`. Once the pinned inputs are available, `uv run --locked --python 3.14 python -m pipeline build` rebuilds from local files. A clean clone can run, validate, and package the checked-in map without these downloads.

- [Data contracts and source-to-map pipeline](DATA_CONTRACTS.md)
- [Terrain and hydrography](../pipeline/albania/TERRAIN.md)
- [Transport and infrastructure](ALBANIA_NETWORKS.md)
- [Catalog of sources, terms, and checksums](../web/data/sources.json)
- [Atlas coverage and comparison with USciv, in Italian](ATLAS_NOTES.md)

## Share the map

Choose **Share** in the desktop header or in the phone menu. Copy a link to the current view or save a 1600 × 900 image. To regenerate the 1600 × 838 social card from the local map, run `node tools/render-preview.cjs` with the server running.

The original browser keys (`albciv.*`) and environment variables (`ALBCIV_*`) remain in use so that existing preferences, saved rounds and local setups keep working.

## Promotional files

The [full film and soundtrack](../promo/README.md) are separate from the application. The static packager copies the atlas into `dist/site/` and leaves promotional media out of the download.
