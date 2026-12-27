# GeoAnalyzer

[Versão em português](README.md)

You have the outline of an area and a land use map. How many hectares are native vegetation, how
many are farmland, and how much of the area has no information? GeoAnalyzer answers that from two
GeoJSON files, on your own computer.

This is a study project in Python and GIS. It checks both files, computes the areas, shows a map, a
table and a chart, and saves the result to files that open in Excel and QGIS. The
interface and the other documents are in Portuguese.

The repository also has a [satellite image study](estudo_satelite/README.md). It maps 2022 land use in
Rio Claro, Brazil, from free Sentinel-2 images. The model got 71% of 786 reference points right (95%
range: 68% to 74%), tested on areas it had not seen. The report has the confusion matrix, the errors by
class and the limits.

![Satellite image and land use map of Rio Claro](estudo_satelite/resultados/mapa_rio_claro.png)

![Map, table and chart for the made-up example](docs/img/resultado.png)

*Made-up area and map. The numbers do not describe any real place.*

## How it was made

I set the goal and the order of the stages, and only moved on after approving the previous one. I also
chose to include the satellite study, because it is the field I want to work in.

The code was written with Claude Code, an AI assistant, following the rules in [CLAUDE.md](CLAUDE.md).
The main decisions, and who made each one, are in [docs/DECISIONS.md](docs/DECISIONS.md) (in Portuguese).

## Install

You need Python 3.12 or newer. The tests run on Linux and Windows, with 3.12 and 3.13. The
internet is only used to download the libraries.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest
```

The last line should end with `202 passed, 1 skipped`: the
skipped test belongs to the satellite study, which needs more libraries. On Windows, use `py` to create the environment and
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

## How it works

1. **Check.** Files with impossible coordinates, unknown CRS or invalid polygons are refused, with a
   message that says what to fix. The program never guesses a CRS.
2. **Project.** Areas are measured in the UTM zone of the area, or in an equal-area projection when it
   does not fit in one zone. The result is compared with the geodesic area, and a difference above
   1% stops the calculation. Web Mercator is refused this way.
3. **Clip and add up.** The area is dissolved, the layer is clipped, and the polygons of each class are
   merged before measuring, so repeated ground counts once.
4. **Report.** Percentages are relative to the whole area. Polygons without a class, ground without
   polygons, and classes with zero area are reported separately. If classes overlap, the program
   warns and hides the chart, because the parts no longer add up to a whole.

## How it was tested

The expected answers for the test areas were worked out by hand. A second method counts 10 m grid
cells and is compared with the main calculation in 30 random cases. The exported map is read back and
its areas are compared with the table. In the Rio Claro study, the
areas were also compared with QGIS: the largest difference in a class was 0.1 ha out of 16,594.

GeoAnalyzer does not replace a field survey or an environmental or legal opinion.

## License

The code is under the [MIT license](LICENSE). The study data keep the terms of their producers: MapBiomas
(CC BY 4.0), Copernicus Sentinel-2 and IBGE.
