# GeoAnalyzer

[Versão em português](README.md)

Land use map of Rio Claro, Brazil, made with Sentinel-2 images, and the Python program that measures how
many hectares each class covers.

The interface and the other documents are in Portuguese.

## Land use in Rio Claro

![Satellite image and land use map of Rio Claro](estudo_satelite/resultados/mapa_rio_claro.png)

The map was classified with Random Forest on 2022 images, using MapBiomas validation points as reference.
Overall accuracy was 71% on 786 points (95% interval: 68% to 74%), with cross-validation in separate
blocks. The areas were compared with QGIS, and the largest difference in a class was 0.1 ha out of 16,594.
The [report](estudo_satelite/README.md) has the confusion matrix, the method and the limitations.

## The program

It takes two GeoJSON files, the area boundary and the land use map, and returns a map, a table and a
chart, plus files that open in Excel and QGIS.

![Map, table and chart for the made-up example](docs/img/resultado.png)

*Example with made-up data.*

## How it was made

I set the goal and the stages and approved each one before starting the next. The code was written with
Claude Code, following the rules in [CLAUDE.md](CLAUDE.md). The decisions that affect the result are in
[docs/DECISIONS.md](docs/DECISIONS.md) (in Portuguese).

## Install

You need Python 3.12 or newer. The tests run on Linux and Windows, with 3.12 and 3.13. The
internet is only used to download the libraries.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest
```

The last command runs the tests. One of them is skipped: it belongs to the satellite study, which needs
other libraries. On Windows, use `py` to create the environment and
`.venv\Scripts\python` in place of `.venv/bin/python`.

## Use

```bash
.venv/bin/python -m streamlit run app.py
```

Turn on "Usar o exemplo inventado" to load the made-up example, then click "Calcular". The app runs
locally and makes no external requests, so the map has no background image.

You can also run it in the terminal. The last argument is optional: it is the folder where the files
are saved.

```bash
.venv/bin/python examples/analisar.py examples/dados/area_exemplo.geojson \
    examples/dados/uso_exemplo.geojson uso outputs
```

You get three files:

- a CSV table with m², hectares, km² and percentages. It uses semicolons and decimal commas, so it
  opens correctly in Excel set to Portuguese;
- a GeoJSON map in WGS84 with one feature per class, plus the part with no data;
- a JSON record with file hashes, method, library versions, warnings and unrounded numbers.

## Method

1. **Check.** Files with impossible coordinates, unknown CRS or invalid polygons are refused, with a
   message that says what to fix.
2. **Project.** Areas are measured in the UTM zone of the area, or in an equal-area projection when it
   does not fit in one zone. The result is compared with the geodesic area, and a difference above 1%
   stops the calculation. Web Mercator is always refused.
3. **Clip and add up.** The layer is clipped to the area and the polygons of each class are merged before
   measuring, so overlapping polygons are counted once.
4. **Report.** Percentages are relative to the whole area, and the part with no data is shown separately.
   If classes overlap, the program warns and hides the chart.

The expected answers in the tests were worked out by hand. A second method counts 10 m grid cells and is
compared with the main calculation in 30 random cases.

GeoAnalyzer does not replace a field survey or an environmental or legal opinion.

## License

The code is under the [MIT license](LICENSE). The study data keep the terms of their producers: MapBiomas
(CC BY 4.0), Copernicus Sentinel-2 and IBGE.
