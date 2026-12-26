"""Estruturas de dados que passam de uma etapa para outra."""

from dataclasses import dataclass

import geopandas as gpd


@dataclass(frozen=True)
class ValidatedLayer:
    """Camada que passou por todas as checagens. O cálculo só deve aceitar este tipo."""

    data: gpd.GeoDataFrame
    original_crs: str
    geometry_types: tuple[str, ...]
    feature_count: int
    warnings: tuple[str, ...] = ()
    class_field: str | None = None
