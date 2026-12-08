# Satya Vihar and Bhubaneswar: maps and analysis

How a young neighbourhood on Bhubaneswar's lowest ground compares with the planned city, the Old Town and four other localities. The analysis uses open satellite data, elevation models, OpenStreetMap, population models and published sources.

**Live report: https://piyushdash94.github.io/Bhubaneswar-maps-analysis/** (the address is case-sensitive). You can also open `index.html` in a browser for the full interactive report: eight chapters, a year slider from 1948 to 2026, a "raise the water" cross-section, a 2010 vs 2026 image swipe, and tap-to-enlarge maps. The file is self-contained and works offline.

## Key findings

| | Satya Vihar | Comparison |
|---|---|---|
| Height above nearest drain (median) | 0.6–2.0 m, depending on what counts as a drain | lowest under every definition; the high-ground areas sit roughly 3–17 m up (see `data/drainage/hand_check.json`) |
| Land within 2 m of drain level | 78% | Saheed Nagar 7%, Old Town 9% |
| High or very-high flood hazard | 50% | Old Town 9%, Saheed Nagar 2% |
| Radar water after the 6 Aug 2026 rain | about 1% of the box | 0% in four of the other five areas |
| New building | +2.1 points of land a year | others flat (−0.2 to +0.5) |
| Building beside drains | about 0.6× the rate elsewhere | the strip by the channel is still mostly open |
| Surface temperature | 0.85 °C cooler than the area median | no warming trend |
| Street grid order | 0.22 | same as Old Town; Sailashree Vihar 0.94 |
| People per km² (2025 model) | about 11,400 | older colonies 14,000–18,600; city edge 900–8,000 |

**The Gangua.** The channel on Satya Vihar's west edge is the Gangua, the city's main drain. It runs south past Palasuni to the Daya, and about 31 km² of the city drains into it above Satya Vihar. Its bed falls only about 0.3 m per km through the city. It is now the focus of a 33 km revival (cost reported from over ₹800 crore to ₹8,736 crore), a ₹100.89 crore treatment plant, and a scheme to divert about 30% of the Chandaka catchment's floodwater to the Kuakhai. More channel capacity here would protect a larger share of homes than almost anywhere else in the city.

**Drainage.** The city drains through ten numbered natural drains; nine end in the Gangua. Satya Vihar sits on the Gangua itself, just below where drain 4 joins, while the other areas sit near the top of their own drains. The local street drains (about 1,839 km city-wide) are not mapped in any open dataset.

**Reported flooding.** In the 6–7 August 2026 rain (about 110 mm in 12 hours), news reports named Satya Vihar, Palasuni and Mancheswar's rural areas among the worst hit, with water on roads for two days. This matches the radar result.

## Repository layout

```
index.html          interactive report (self-contained)
data/
  claims.csv        every key claim → value → our data file or external source
  sources.md        external sources and open datasets
  README.md         what each data file holds, plus caveats
  satellite/  terrain_flood/  streets/  population/  planning/  imagery/
figures/            all report figures as PNG
scripts/            Python used to fetch data, run the analysis and build the report
```

## Methods in brief

- **Green cover and growth:** Sentinel-2 October–December median composites, 2017–2026, with land counted as built over where NDVI < 0.4. Accuracy was checked on a blind 100-point sample (84%) and against ESA WorldCover.
- **Low ground:** height above nearest drain (HAND) from the Copernicus 30 m DEM, with buildings filtered out and computed with pysheds. Flood hazard comes from a terrain-only random forest (cross-validated AUC 0.91).
- **Radar:** Sentinel-1 RTC VH backscatter change, comparing 7 Aug 2026 against the median of three July 2026 images.
- **Heat:** Landsat surface temperature, March–May anomaly against the area median, 2013–2026.
- **Streets:** OpenStreetMap network metrics (orientation order, dead ends, intersection density).
- **Population:** census counts 1951–2011, the draft 2040 projection, and WorldPop 2015–2030 at 100 m.

The scripts use absolute paths from the original working environment (`/home/claude/...`). Adjust the paths before re-running them.

## Caveats

Elevation has about ±1–2 m vertical error, so treat heights as relative. Population figures are modelled, not counted, so use them to compare places. The radar evidence comes from a single event. Plans and budgets are as reported up to December 2026.

## Credits

Data © Copernicus/ESA, USGS/NASA Landsat, Esri World Imagery Wayback, WorldPop, and © OpenStreetMap contributors (ODbL). News and report sources are listed in `data/sources.md`.
