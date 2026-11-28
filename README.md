# Day29 — 人住的臺灣，與夜晚發亮的臺灣

2020 GHSL population × 2020 EOG VIIRS / OpenGeoHub annual radiance, in a common native 1km Mollweide grid. **38,220 comparable cells; 90 cells with missing inputs.**

![Actual browser screenshot](evidence/overview-browser.png)

[35-second operation video](video/Day29-population-lights-operation-35s.mp4) · [Data and limitations](DATA-NOTES.txt) · [Facebook draft](facebook-review-zh.txt)

## Public interactive map

https://dongpo.github.io/geomni-30daymap-2026-day29-raster/

Pages uses actual TiTiler-exported PNG tiles and the same full-precision grid values for browser point queries. It does **not** run TiTiler or Python on GitHub Pages. The full backend is retained below.

## Run the original TiTiler-backed map

The original application is **TiTiler-backed**. GitHub Pages serves its explicitly exported static edition. The supplied COGs let you run the map without downloading global sources again.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt
.venv/bin/uvicorn server:app --app-dir scripts --host 127.0.0.1 --port 8798
```

Open http://127.0.0.1:8798/ . Environment was tested on macOS ARM; cross-platform installation is not verified.

## Data and computation

- `source/population-2020.tif`: actual GHSL 2020 1km source subset, original population values preserved.
- `source/lights-2020.tif`: actual 2020 nightlight subset. Integer radiance divided by10 according to distributor metadata, averaged to the population grid.
- `data/values.cog.tif`: population and radiance, two bands, full precision.
- `data/classes.cog.tif`: nine bivariate classes; class10 marks missing inputs.
- `data/portrayal.cog.tif`: actual Mapnik-rendered RGBA; TiTiler serves it.
- `scripts/acquire.py`, `scripts/build.py`: acquisition and reproducible processing. The79MB global nightlight source is linked in the acquisition code, retained locally, omitted from Git.
- `scripts/verify.py`: checked all38,220 population/class values and local HTTP endpoints. Run with the local backend on port8798.

Population bins: <100,100–<1000,≥1000 people/cell. Radiance bins: <1,1–<10,≥10nW/cm²/sr. These are explicit display choices, not official urban thresholds. The extreme high-population/low-light class has zero cells; it is not fabricated to create contrast.

Modelled population is not live occupancy. Annual radiance is not energy consumption, wealth or an individual building measurement. Coastal whole-cell values are not administrative totals.

## Sources and rights

GHSL: European Commission/JRC, R2023A, CC BY4.0. Nightlights: Source: EOG, Colorado School of Mines; derived COG Tom Hengl/OpenGeoHub, [Zenodo v0.3](https://zenodo.org/records/17057876), CC BY4.0. Counties: NLSC, Taiwan Open Government Data License1.0. Leaflet retains its upstream license header. See DATA-NOTES.txt for full URLs and caveats.

## Recording

Real browser screenshots captured during actual UI operations, timestamped and encoded into35seconds.1680×857 content retained without stretching; caption/padding band gives1680×922. Capture≈17fps, encoded30fps; short pauses during UI operations. No audio because the map has no sound. Capture frames are retained locally; selected frames/contact sheet and action log accompany the video.

Map and text remain user-review drafts. No Facebook posting was performed.

To re-export tiles: `python scripts/export_pages.py --server http://127.0.0.1:8798 --output pages-export`. This exports data/tiles; retain the provided static index and adapter when assembling a complete Pages package.
