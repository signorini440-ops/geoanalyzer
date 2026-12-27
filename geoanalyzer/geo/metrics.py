"""Contas de área. Recebe geometrias em metros e devolve números, sem saber de arquivo ou mapa."""

from collections.abc import Hashable, Iterable
from dataclasses import dataclass

import geopandas as gpd
import pandas as pd
import shapely
from pyproj import Geod

from geoanalyzer.exceptions import CalculationError
from geoanalyzer.geo.crs import WGS84
from geoanalyzer.geo.validate import without_class
from geoanalyzer.models import ClassMetric

NO_CLASS_LABEL = "Sem classe"
MIN_TOLERANCE_M2 = 0.1
RELATIVE_TOLERANCE = 1e-9


@dataclass(frozen=True)
class AreaMetrics:
    aoi_m2: float
    covered_m2: float
    uncovered_m2: float
    overlap_m2: float
    repeated_m2: float  # sobreposição entre polígonos da mesma classe
    tolerance_m2: float
    rows: tuple[ClassMetric, ...]


def tolerance(area_m2: float) -> float:
    """Diferença aceita entre contas que deveriam dar igual: 0,1 m², ou mais em áreas enormes."""
    return max(MIN_TOLERANCE_M2, RELATIVE_TOLERANCE * area_m2)


def geodesic_area(geometry: shapely.Geometry, crs) -> float:
    """Área sobre a superfície da Terra, sem projeção. Serve para conferir o CRS escolhido."""
    in_degrees = gpd.GeoSeries([geometry], crs=crs).to_crs(WGS84).iloc[0]
    # O sinal da área geodésica depende do sentido do contorno; orient deixa todos iguais.
    area, _ = Geod(ellps="WGS84").geometry_area_perimeter(shapely.orient_polygons(in_degrees))
    return abs(area)


def aggregate_by_class(
    clipped: gpd.GeoDataFrame, class_field: str
) -> dict[Hashable | None, tuple[shapely.Geometry, int]]:
    """Une os polígonos de cada classe. Devolve a geometria e o número de feições."""
    groups: dict[Hashable | None, list[shapely.Geometry]] = {}
    for class_id, geometry in zip(class_ids(clipped[class_field]), clipped.geometry, strict=True):
        groups.setdefault(class_id, []).append(geometry)
    return {key: (shapely.union_all(items), len(items)) for key, items in groups.items()}


def class_ids(values: pd.Series) -> list[Hashable | None]:
    """Classe de cada feição. Nulo e texto em branco viram None."""
    missing = without_class(values)
    return [None if empty else v for v, empty in zip(values, missing, strict=True)]


def compute_metrics(
    aoi: shapely.Geometry,
    clipped: gpd.GeoDataFrame,
    class_field: str,
    all_classes: Iterable[Hashable | None],
) -> AreaMetrics:
    """Calcula as áreas descritas em docs/METHODOLOGY.md.

    `all_classes` traz as classes do arquivo inteiro. As que não caem na área aparecem com zero.
    """
    aoi_m2 = aoi.area
    limit = tolerance(aoi_m2)
    by_class = aggregate_by_class(clipped, class_field)
    unions = [geometry for geometry, _ in by_class.values()]
    covered_m2 = shapely.union_all(unions).area if unions else 0.0
    sum_m2 = sum(geometry.area for geometry in unions)
    overlap_m2 = overlap(unions).area if sum_m2 - covered_m2 > limit else 0.0

    rows = []
    for class_id in all_classes:
        geometry, count = by_class.get(class_id, (shapely.Polygon(), 0))
        label = NO_CLASS_LABEL if class_id is None else str(class_id)
        percent = 100 * geometry.area / aoi_m2
        rows.append(ClassMetric(class_id, label, geometry.area, percent, count))
    # Maior área primeiro; o que está sem classe fica no fim.
    rows.sort(key=lambda r: (r.class_id is None, -r.area_m2, r.label))

    metrics = AreaMetrics(
        aoi_m2=aoi_m2,
        covered_m2=covered_m2,
        uncovered_m2=max(0.0, aoi_m2 - covered_m2),
        overlap_m2=overlap_m2,
        repeated_m2=max(0.0, float(clipped.area.sum()) - sum_m2),
        tolerance_m2=limit,
        rows=tuple(rows),
    )
    _check(metrics)
    return metrics


def overlap(unions: list[shapely.Geometry]) -> shapely.Geometry:
    """Onde há duas ou mais classes ao mesmo tempo. Com três, o pedaço aparece uma vez só."""
    first, second = shapely.STRtree(unions).query(unions, predicate="intersects")
    pairs = first < second
    shared = shapely.intersection(
        [unions[i] for i in first[pairs]], [unions[i] for i in second[pairs]]
    )
    return shapely.union_all(shared)


def _check(m: AreaMetrics) -> None:
    """Confere se os números fecham. Se não fecharem, é melhor parar do que mostrar."""
    limit = m.tolerance_m2
    total = sum(row.area_m2 for row in m.rows)
    problems = {
        "a parte coberta é maior que a área": m.covered_m2 > m.aoi_m2 + limit,
        "uma classe é maior que a parte coberta": any(
            row.area_m2 > m.covered_m2 + limit for row in m.rows
        ),
        "a soma das classes é menor que a parte coberta": total < m.covered_m2 - limit,
        "a sobreposição é maior que a parte coberta": m.overlap_m2 > m.covered_m2 + limit,
    }
    found = [text for text, failed in problems.items() if failed]
    if found:
        raise CalculationError("As contas não fecham: " + "; ".join(found) + ".")
