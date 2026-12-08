# Data

Every number in the report traces back to a file here or to an external source.

- **`claims.csv`** is the index. One row per key claim: the value, whether it comes from our own analysis or an external source, and the file or URL that backs it.
- **`sources.md`** lists every external source and every open dataset used.

## Folders

| Folder | What's inside |
|---|---|
| `localities.json` | Centre points of the study areas. Each box is ±0.0048° longitude × ±0.0045° latitude, about 1 km². |
| `satellite/` | Sentinel-2 green-cover results and trend (`s2_results.json`, `trend.json`); landscape change near drains (`encroach.json`); Landsat history and the gap to planned colonies (`landsat_*.json`); surface temperature (`lst_*.json`, `trends_lm.json`); Sentinel-1 radar water after 6 Aug 2026 (`sar_*.json`); accuracy checks (`accuracy.json`, `sample.json`, `worldcover_check.json`). |
| `terrain_flood/` | Height above nearest drain (HAND) and water-level curves (`model_terrain.json`, `viz_data.json`); hazard classes (`hazard_class_shares.json`); model skill (`auc.json`, `model_v1.json`); local road and drain metrics (`detail_metrics.json`); height of each planning era above drains (`plan_hand.json`); Gangua long profile (`gangua.json`); waterlogging spots from the news (`spots_verified.json`). |
| `drainage/` | The ten major drains (`major_drains.csv`), which drain serves each study area (`area_to_drain.csv`), height above drain under three drain definitions (`hand_check.json`), and local drains mapped in OpenStreetMap per box (`local_drains_osm.json`). |
| `streets/` | Street-network metrics from OpenStreetMap: orientation order, dead-end share, intersection density. |
| `population/` | WorldPop 2015–2030 totals for the municipal boundary and the study boxes; census series and the 2040 projection rate. |
| `planning/` | OpenStreetMap place nodes (capital units and others) and project points. |
| `imagery/` | One Esri Wayback image of the Satya Vihar box per capture year, 2010–2026, with `capture_dates.json`. |

## Caveats

- Elevation is the Copernicus 30 m DEM, with roughly ±1–2 m vertical error. Treat height and water-level figures as relative.
- WorldPop population is a model, not a count. Use it to compare places.
- Radar water is from a single event, 6 Aug 2026.
- News-reported waterlogging spots were geocoded by hand. Eight could not be located reliably and were left out.
