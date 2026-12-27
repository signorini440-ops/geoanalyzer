"""Mapas em Plotly.

O Leaflet (Folium) busca partes dele na internet. O Plotly já vem dentro do Streamlit, então o
mapa abre sem rede. Em troca, não há mapa de fundo.
"""

import math

import geopandas as gpd
import plotly.graph_objects as go
import shapely

from geoanalyzer.formatting import numero
from geoanalyzer.geo.metrics import class_ids, overlap
from geoanalyzer.models import AnalysisResult
from geoanalyzer.ui.colors import NO_DATA_COLOR, NO_DATA_LABEL, color_groups
from geoanalyzer.ui.text import texto_plotly

INK = "#191919"
FONT = "Source Sans, Source Sans Pro, sans-serif"
HEIGHT = 560
DETAIL = 1500  # o desenho ignora detalhes menores que 1/1500 da largura do mapa
MAX_PREVIEW_FEATURES = 2_000
MAX_OUTLINED = 500  # com mais polígonos que isso, os contornos brancos cobrem as cores
CHARACTER_WIDTH = 0.015  # largura aproximada de uma letra, em relação à largura do mapa


def result_map(result: AnalysisResult, class_field: str) -> go.Figure:
    """Área e camada recortada, com uma cor por classe."""
    figure = _empty_figure()
    aoi = result.aoi_geometry
    detail = _width(aoi) / DETAIL
    no_data_ha = numero(result.uncovered_area_m2 / 10_000)
    no_data = result.uncovered_area_m2 > result.tolerance_m2
    _add_shape(
        figure,
        aoi.simplify(detail),
        NO_DATA_LABEL if no_data else "Área",
        NO_DATA_COLOR,
        f"{NO_DATA_LABEL}: {no_data_ha} ha",
        show_legend=no_data,
    )

    ids = class_ids(result.clipped[class_field])
    outline = 1 if len(result.clipped) <= MAX_OUTLINED else 0
    shapes = []  # nome e forma; o nome pode se repetir, como na classe 1 e na classe "1"
    for group in color_groups(result):
        chosen = [class_id in group.class_ids for class_id in ids]
        shape = result.clipped.geometry[chosen].union_all()
        shapes.append((group.label, shape))
        hover = f"{group.label}: {numero(group.area_m2 / 10_000)} ha"
        _add_shape(figure, shape.simplify(detail), group.label, group.color, hover, outline=outline)

    if no_data:
        covered = shapely.union_all([shape for _, shape in shapes])
        shapes.append((NO_DATA_LABEL, aoi.difference(covered)))

    if not result.classes_are_exclusive:
        by_class: dict = {}
        for class_id, geometry in zip(ids, result.clipped.geometry, strict=True):
            by_class.setdefault(class_id, []).append(geometry)
        shared = overlap([shapely.union_all(parts) for parts in by_class.values()])
        hover = f"Classes sobrepostas: {numero(result.overlap_area_m2 / 10_000)} ha"
        _add_shape(figure, shared.simplify(detail), "Classes sobrepostas", INK, hover, hatch=True)

    x, y = _lines(aoi.simplify(detail))
    figure.add_scatter(
        x=x,
        y=y,
        mode="lines",
        line={"color": INK, "width": 2},
        name="Limite da área",
        hoverinfo="skip",
    )
    _add_names(figure, shapes, _width(aoi))
    _add_scale_bar(figure, aoi)
    figure.update_yaxes(scaleanchor="x", scaleratio=1)
    return figure


def preview_map(aoi: gpd.GeoDataFrame, theme: gpd.GeoDataFrame | None) -> go.Figure:
    """Contornos em graus, para ver se as camadas estão no lugar certo antes de calcular."""
    figure = _empty_figure()
    aoi = aoi.to_crs(4326)
    if theme is not None:
        theme = theme.to_crs(4326)
        if len(theme) > MAX_PREVIEW_FEATURES:
            shape, name = shapely.box(*theme.total_bounds), "Extensão da camada"
        else:
            shape, name = shapely.multipolygons(shapely.get_parts(theme.geometry.values)), "Camada"
        x, y = _lines(shape.simplify(_width(shape) / DETAIL))
        line = {"color": "#8f8f8f", "width": 1}
        figure.add_scatter(x=x, y=y, mode="lines", line=line, name=name, hoverinfo="skip")

    shape = aoi.geometry.union_all()
    x, y = _lines(shape)
    line = {"color": "#257de0", "width": 3}
    figure.add_scatter(x=x, y=y, mode="lines", line=line, name="Área", hoverinfo="skip")
    # Um grau de longitude encolhe longe do equador; o fator corrige a forma na tela.
    middle = math.radians((shape.bounds[1] + shape.bounds[3]) / 2)
    figure.update_yaxes(scaleanchor="x", scaleratio=1 / max(math.cos(middle), 0.05))
    figure.update_layout(height=360)
    return figure


def _empty_figure() -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        height=HEIGHT,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"color": INK, "size": 14, "family": FONT},
        dragmode="pan",
        showlegend=True,
        legend={"orientation": "h", "y": -0.02, "yanchor": "top", "x": 0},
        hoverlabel={"bgcolor": "white", "font": {"color": INK}},
    )
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    return figure


def _add_shape(
    figure: go.Figure,
    shape: shapely.Geometry,
    name: str,
    color: str,
    hover: str,
    show_legend: bool = True,
    hatch: bool = False,
    outline: int = 1,
) -> None:
    x, y = _lines(shape)
    fill = {"fillcolor": color}
    if hatch:
        pattern = {"shape": "/", "fgcolor": color, "bgcolor": "rgba(0,0,0,0)", "size": 8}
        fill = {"fillpattern": pattern}
    figure.add_scatter(
        x=x,
        y=y,
        mode="lines",
        fill="toself",
        line={"color": color if hatch else "white", "width": outline},
        name=texto_plotly(name),
        text=texto_plotly(hover),
        hoverinfo="text",
        hoveron="fills",
        showlegend=show_legend,
        **fill,
    )


def _lines(shape: shapely.Geometry) -> tuple[list[float | None], list[float | None]]:
    """Contornos em listas de x e y, separados por None.

    Contorno de fora e buraco giram em sentidos contrários. É assim que o navegador sabe que o
    buraco não deve ser pintado.
    """
    x: list[float | None] = []
    y: list[float | None] = []
    for polygon in shapely.get_parts(shapely.orient_polygons(shape)):
        if polygon.is_empty or polygon.geom_type != "Polygon":
            continue
        for ring in (polygon.exterior, *polygon.interiors):
            xs, ys = ring.xy
            x += [*xs, None]
            y += [*ys, None]
    return x[:-1], y[:-1]


def _width(shape: shapely.Geometry) -> float:
    west, south, east, north = shape.bounds
    return max(east - west, north - south)


def _add_names(figure: go.Figure, shapes: list[tuple[str, shapely.Geometry]], width: float) -> None:
    """Escreve o nome no maior pedaço de cada classe, se couber. Assim a cor não fica sozinha."""
    for name, shape in shapes:
        largest = max(shapely.get_parts(shape), key=lambda part: part.area)
        circle = shapely.maximum_inscribed_circle(largest)
        # `circle` é um raio. O nome entra se couber no diâmetro, para não cobrir o vizinho.
        if 2 * circle.length < width * CHARACTER_WIDTH * len(name):
            continue
        center = circle.coords[0]
        figure.add_annotation(
            x=center[0],
            y=center[1],
            text=texto_plotly(name),
            showarrow=False,
            font={"color": INK, "size": 13},
            bgcolor="rgba(255,255,255,0.85)",
            borderpad=2,
        )


def _add_scale_bar(figure: go.Figure, aoi: shapely.Geometry) -> None:
    west, south, _, _ = aoi.bounds
    width = _width(aoi)
    length = nice_length(width / 4)
    y = south - width * 0.05
    figure.add_scatter(
        x=[west, west + length],
        y=[y, y],
        mode="lines",
        line={"color": INK, "width": 4},
        hoverinfo="skip",
        showlegend=False,
    )
    label = f"{numero(length / 1000, 0)} km" if length >= 1000 else f"{numero(length, 0)} m"
    figure.add_annotation(
        x=west + length, y=y, text=label, showarrow=False, xanchor="left", xshift=6
    )


def nice_length(meters: float) -> float:
    """Maior valor do tipo 1, 2 ou 5 seguido de zeros que não passa de `meters`."""
    power = 10 ** math.floor(math.log10(meters))
    return max(step * power for step in (1, 2, 5) if step * power <= meters)
