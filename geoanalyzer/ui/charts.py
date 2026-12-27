"""Gráfico de barras com a composição da área."""

import plotly.graph_objects as go

from geoanalyzer.formatting import numero
from geoanalyzer.models import AnalysisResult
from geoanalyzer.ui.colors import NO_DATA_COLOR, NO_DATA_LABEL, color_groups
from geoanalyzer.ui.map_view import FONT, INK
from geoanalyzer.ui.text import texto_plotly


def composition_chart(result: AnalysisResult) -> go.Figure | None:
    """Percentual de cada classe. Devolve None se houver sobreposição.

    Com classes sobrepostas a soma passa da parte coberta, e o gráfico daria a
    entender que são partes de um todo.
    """
    if not result.classes_are_exclusive:
        return None
    bars = [(group.label, group.color, group.area_m2) for group in color_groups(result)]
    if result.uncovered_area_m2 > result.tolerance_m2:
        bars.append((NO_DATA_LABEL, NO_DATA_COLOR, result.uncovered_area_m2))

    percents = [100 * area / result.aoi_area_m2 for _, _, area in bars]
    figure = go.Figure(
        go.Bar(
            x=percents,
            y=list(range(len(bars))),
            orientation="h",
            marker={"color": [color for _, color, _ in bars], "cornerradius": 4},
            width=0.6,
            text=[f"{numero(p, 1)}%" for p in percents],
            textposition="outside",
            cliponaxis=False,
            hovertext=[
                texto_plotly(f"{name}: {numero(area / 10_000)} ha") for name, _, area in bars
            ],
            hoverinfo="text",
        )
    )
    figure.update_layout(
        height=60 + 40 * len(bars),
        margin={"l": 0, "r": 60, "t": 10, "b": 10},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"color": INK, "size": 14, "family": FONT},
        showlegend=False,
        hoverlabel={"bgcolor": "white", "font": {"color": INK}},
    )
    figure.update_xaxes(visible=False, rangemode="tozero", fixedrange=True)
    figure.update_yaxes(
        tickvals=list(range(len(bars))),
        ticktext=[texto_plotly(name) + "  " for name, _, _ in bars],
        autorange="reversed",
        automargin=True,
        fixedrange=True,
    )
    return figure
