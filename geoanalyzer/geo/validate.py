"""Decide se uma camada lida serve para a análise.

Problema na geometria bloqueia, sem conserto automático. O que não atrapalha a conta, mas o
usuário precisa saber, vira aviso.
"""

import math
from collections.abc import Hashable, Iterable

import geopandas as gpd
import pandas as pd

from geoanalyzer.exceptions import ValidationError
from geoanalyzer.geo.crs import check_extent
from geoanalyzer.models import ValidatedLayer

POLYGONS = ("Polygon", "MultiPolygon")
MAX_LISTED = 5


def validate_aoi(data: gpd.GeoDataFrame, warnings: Iterable[str] = ()) -> ValidatedLayer:
    """Valida a área de interesse. `warnings` recebe os avisos que vieram da leitura."""
    return _validate_layer(data, "A área de interesse", [*warnings])


def validate_theme(
    data: gpd.GeoDataFrame, class_field: str, warnings: Iterable[str] = ()
) -> ValidatedLayer:
    """Valida a camada temática e o campo que guarda a classe de cada polígono."""
    fields = class_fields(data)
    if not data.empty and not fields:
        raise ValidationError(
            "A camada temática só tem os desenhos, sem campos. Falta o campo que diz a classe."
        )
    if not data.empty and class_field not in fields:
        available = ", ".join(fields)
        raise ValidationError(
            f'A camada temática não tem o campo "{class_field}". Campos disponíveis: {available}.'
        )
    layer_warnings = [*warnings]
    if not data.empty:
        layer_warnings += _check_classes(data[class_field], class_field)
    return _validate_layer(data, "A camada temática", layer_warnings, class_field)


def class_fields(data: gpd.GeoDataFrame) -> list[str]:
    """Campos que o usuário pode escolher como classe."""
    return [str(c) for c in data.columns if c != data.geometry.name]


def without_class(values: pd.Series) -> pd.Series:
    """Marca os valores nulos e os textos em branco."""
    blank = values.map(lambda v: isinstance(v, str) and not v.strip())
    return values.isna() | blank.astype(bool)


def _check_classes(values: pd.Series, field: str) -> list[str]:
    if not values.map(lambda v: isinstance(v, Hashable)).all():
        raise ValidationError(f'O campo "{field}" guarda listas ou objetos e não serve de classe.')

    if any(isinstance(v, float) and math.isinf(v) for v in values):
        raise ValidationError(f'O campo "{field}" tem um número grande demais para ser classe.')
    booleans = {int(v) for v in values if isinstance(v, bool)}
    if any(v in booleans for v in values if type(v) in (int, float)):
        raise ValidationError(
            f'O campo "{field}" mistura verdadeiro/falso com número, e "true" e 1 virariam '
            "a mesma classe. Use um tipo só."
        )

    warnings = []
    missing = without_class(values)
    if missing.any():
        count = int(missing.sum())
        rest = "está sem classe" if count == 1 else "estão sem classe"
        warnings.append(
            f'{count} de {len(values)} feições {rest} em "{field}". Essa parte é contada separada.'
        )
    present = values[~missing]
    if present.map(lambda v: isinstance(v, str)).nunique() > 1:
        warnings.append(
            f'O campo "{field}" mistura texto e número. 1 e "1" contam como classes diferentes.'
        )
    return warnings


def _validate_layer(
    data: gpd.GeoDataFrame, name: str, warnings: list[str], class_field: str | None = None
) -> ValidatedLayer:
    if data.crs is None:
        raise ValidationError(f"{name} está sem CRS.")
    if data.empty:
        raise ValidationError(f"{name} não tem nenhuma feição.")

    empty = data.geometry.isna() | data.geometry.is_empty
    if empty.any():
        raise ValidationError(f"{name} tem feições sem geometria: {_positions(empty)}.")

    types = data.geom_type
    wrong = ~types.isin(POLYGONS)
    if wrong.any():
        found = ", ".join(sorted(types[wrong].unique()))
        raise ValidationError(
            f"{name} só pode ter polígonos. Encontrei {found} nas feições {_positions(wrong)}."
        )

    warnings = warnings + check_extent(data)

    invalid = ~data.is_valid
    if invalid.any():
        reason = data.geometry[invalid].is_valid_reason().iloc[0]
        raise ValidationError(
            f"{name} tem polígonos inválidos nas feições {_positions(invalid)}. "
            f"Problema da primeira: {reason}. Corrija no QGIS e envie de novo."
        )

    return ValidatedLayer(
        data=data.copy(),
        original_crs=data.crs.to_string(),
        geometry_types=tuple(sorted(types.unique())),
        feature_count=len(data),
        warnings=tuple(warnings),
        class_field=class_field,
    )


def _positions(mask: pd.Series) -> str:
    """Posições no arquivo, contando a partir de 1. Mostra no máximo cinco."""
    numbers = [i + 1 for i, marked in enumerate(mask) if marked]
    text = ", ".join(str(n) for n in numbers[:MAX_LISTED])
    extra = len(numbers) - MAX_LISTED
    return f"{text} e mais {extra}" if extra > 0 else text
