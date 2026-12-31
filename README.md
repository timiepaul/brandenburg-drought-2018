# Landscape diversity and the 2018 drought in Brandenburg

Did forest and grassland in more varied landscapes hold up better in the 2018 drought? This is a small first test with satellite data.

## Result

- Rain from April to August 2018 was 54% of the 2001-2017 average.
- Grassland lost more greenness than forest (mean z-score -1.62 against -0.85).
- In 2019 forest fell further (-1.26), while grassland recovered a little (-1.40).
- Landscape diversity had no clear effect in forest or grassland.
- One of the extra checks differs: in forest cells with at least 200 forest pixels, and with forest area included in the model, diversity had a positive effect (+0.41, 95% interval +0.06 to +0.75). The other forest checks showed no clear effect, so this is a hint, not a firm result.

![Three panels: mean greenness in 2018 and 2019, and greenness against landscape diversity for forest and grassland](figure_results.png)

*a) Mean greenness of forest and grassland cells in 2018 and 2019. The pale bars show the middle 50% of cells (interquartile range), not confidence intervals. b, c) Greenness in 2018 against landscape diversity. Each point is one 10 km cell.*

![Map of greenness in Brandenburg in summer 2018](figure_map.png)

*Greenness in July and August 2018 compared with normal. Brown is less green than normal, blue-green is greener. The gap in the middle is Berlin.*

## Data

| Data | Source | Use |
|---|---|---|
| MODIS MOD13Q1 v6.1, NDVI, 250 m | NASA, via Google Earth Engine | Greenness, 2001 to 2019 |
| CORINE Land Cover 2012, 100 m | Copernicus, via Google Earth Engine | Forest, grassland, diversity |
| TerraClimate, about 4 km | University of Idaho, via Google Earth Engine | Rain |
| GAUL 2015 | FAO, via Google Earth Engine | Border of Brandenburg |

## How to run it

1. Paste `scripts/BBCe_drought_analysis_GEE.js` into the Google Earth Engine Code Editor and press Run. Then start both exports in the Tasks tab.
2. Install the Python packages: `pip install -r requirements.txt`
3. Run `python scripts/BBCe_drought_analysis_plot.py inputs/bbce_brandenburg_2018.csv inputs/z2018_map.tif`

This prints all results and checks, and saves `figure_results.png` and `figure_map.png`.

## Limits

The diversity index counts land cover types, not species. Soil, groundwater and tree species are not included. Neighbouring cells are similar, so the intervals are probably too narrow.

## Use of AI

I used Claude to draft and audit the code.

## Author

Timilehin Paul Ogunnusi
