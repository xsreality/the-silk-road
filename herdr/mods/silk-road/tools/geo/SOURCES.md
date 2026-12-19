# Data sources

| Data | Source | Licence |
|---|---|---|
| Elevation and sea depth | NOAA NCEI, ETOPO1 Global Relief Model (1 arc-minute), via the NOAA CoastWatch ERDDAP server | Public domain |
| Coasts, lakes, historic lakes, rivers, named regions, modern roads | Natural Earth, 1:10m vectors | Public domain |
| Ground colour | Natural Earth II, 1:50m raster | Public domain |
| Rainfall (where the ground is desert) | GPCC Full Data Monthly Version 2020, 1991–2020 means at 0.25°: Schneider, U. et al., Global Precipitation Climatology Centre (DWD). Provided by NOAA PSL, Boulder, Colorado, USA | CC BY 4.0 |
| The Great Wall (Han, Qin and Ming walls) | OpenStreetMap contributors, via the Overpass API | ODbL 1.0 |
| Roman roads | Itiner-e: de Soto, P. et al. (2025), *Itiner-e: a high-resolution dataset of roads of the Roman Empire*, Scientific Data. Simplified sections from Zenodo record 24136590 | CC BY 4.0 |
| Place and peak coordinates | Wikipedia articles (coordinates from Wikidata); `places.json` names the article for each place, `features.py` for each peak | Facts; Wikidata is CC0 |

`raw/` holds the downloads and is not kept in the repository. `fetch_geo.py` and `gazetteer.py` rebuild
everything else here; `scene_build.py` fills in `peaks.json` from Wikipedia.
