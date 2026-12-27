"""Leitura de GeoJSON.

O arquivo é aberto como JSON, sem passar pelo leitor do GeoPandas. Aquele leitor assume WGS84 sem
avisar quando o CRS falta, e aqui é preciso saber o que o arquivo diz de fato.
"""

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

from geoanalyzer.config import DEFAULT_LIMITS, Limits
from geoanalyzer.exceptions import ReadError
from geoanalyzer.geo.crs import crs_from_geojson

EXTENSIONS = (".geojson", ".json")
HALF_LETTER = re.compile(r"\\u[dD][89a-fA-F]")  # começo de emoji escrito em código


def load_vector(
    path: str | Path, limits: Limits = DEFAULT_LIMITS
) -> tuple[gpd.GeoDataFrame, list[str]]:
    """Lê um GeoJSON e devolve os dados, no CRS original, e os avisos.

    Só confere se dá para ler. Se o conteúdo serve para a análise, quem diz é validate.py.
    """
    content = _read_json(Path(path), limits)
    features = _features(content, limits)
    crs, warnings = crs_from_geojson(content)

    geometries = [_geometry(feature, n) for n, feature in enumerate(features, start=1)]
    # dtype=object mantém o código de classe 1 como 1. Sem isso, basta um nulo na coluna para o
    # pandas transformar 1 em 1.0.
    table = pd.DataFrame(
        [feature.get("properties") or {} for feature in features],
        index=range(len(features)),
        dtype=object,
    )
    data = gpd.GeoDataFrame(table, geometry=gpd.GeoSeries(geometries, crs=crs))

    if data.geometry.has_z.any():
        data.geometry = shapely.force_2d(data.geometry.values)
        warnings.append("O arquivo tem altitude. Ela foi descartada, porque a análise é plana.")
    return data, warnings


def _read_json(path: Path, limits: Limits) -> dict[str, Any]:
    if path.suffix.lower() not in EXTENSIONS:
        raise ReadError(f"{path.name}: formato não aceito. Use {' ou '.join(EXTENSIONS)}.")
    if not path.is_file():
        raise ReadError(f"{path.name}: arquivo não encontrado.")
    size = path.stat().st_size
    if size > limits.max_bytes:
        raise ReadError(
            f"{path.name}: tem {size / 1024**2:.1f} MB e o limite é "
            f"{limits.max_bytes / 1024**2:.1f} MB."
        )
    try:
        # utf-8-sig também aceita o marcador (BOM) que alguns programas do Windows gravam
        text = path.read_text(encoding="utf-8-sig")
        content = json.loads(text, parse_constant=_refuse_constant)
    except UnicodeDecodeError as error:
        raise ReadError(f"{path.name}: o texto não está em UTF-8.") from error
    except (ValueError, RecursionError) as error:
        raise ReadError(f"{path.name}: não é um JSON válido ({error}).") from error
    except OSError as error:
        raise ReadError(f"{path.name}: não foi possível abrir ({error.strerror}).") from error
    if not isinstance(content, dict):
        raise ReadError(f"{path.name}: é um JSON, mas não um GeoJSON.")
    if HALF_LETTER.search(text) and _has_half_letter(content):
        raise ReadError(f"{path.name}: tem uma letra corrompida em algum texto. Exporte de novo.")
    return content


def _has_half_letter(content: dict[str, Any]) -> bool:
    """Metade de um emoji abre no JSON, mas não dá para mostrar nem gravar de volta."""
    try:
        json.dumps(content, ensure_ascii=False).encode()
    except UnicodeEncodeError:
        return True
    return False


def _refuse_constant(value: str) -> None:
    raise ValueError(f"valor {value} não é permitido")


def _features(content: dict[str, Any], limits: Limits) -> Sequence[dict[str, Any]]:
    kind = content.get("type")
    if kind == "Feature":
        features: Any = [content]
    elif kind == "FeatureCollection":
        features = content.get("features")
    else:
        raise ReadError(f"Esperava um FeatureCollection ou Feature e encontrei {kind!r}.")
    if not isinstance(features, list):
        raise ReadError('O FeatureCollection não tem a lista "features".')
    if len(features) > limits.max_features:
        raise ReadError(
            f"O arquivo tem {len(features)} feições e o limite é {limits.max_features}."
        )

    for n, feature in enumerate(features, start=1):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ReadError(f"O item {n} da lista não é uma feição (Feature).")
        properties = feature.get("properties")
        if properties is not None and not isinstance(properties, dict):
            raise ReadError(f"Os atributos (properties) da feição {n} não são um objeto.")
        if properties and "geometry" in properties:
            raise ReadError(
                f'A feição {n} tem um atributo chamado "geometry", que é um nome reservado. '
                "Troque o nome desse atributo."
            )
    return features


def _geometry(feature: dict[str, Any], number: int) -> shapely.Geometry | None:
    raw = feature.get("geometry")
    if raw is None:
        return None
    try:
        _check_rings(raw)
        geometry = shape(raw)
        finite = bool(np.isfinite(shapely.get_coordinates(geometry)).all())
    except _RingError as error:
        raise ReadError(f"Não deu para ler a geometria da feição {number}: {error}.") from error
    except Exception as error:  # o shapely usa vários tipos de erro para dado malformado
        raise ReadError(
            f"Não deu para ler a geometria da feição {number}. "
            "As coordenadas ou o tipo não seguem o formato GeoJSON."
        ) from error
    if not finite:
        raise ReadError(f"A feição {number} tem coordenada infinita ou que não é número.")
    return geometry


class _RingError(ValueError):
    """Contorno com defeito que dá para explicar ao usuário."""


def _check_rings(raw: dict[str, Any]) -> None:
    """Recusa anel aberto e coordenada em texto. O shapely consertaria os dois sem avisar."""
    polygons = {"Polygon": [raw.get("coordinates")], "MultiPolygon": raw.get("coordinates")}
    for polygon in polygons.get(raw["type"], []):
        for ring in polygon:
            if any(type(value) not in (int, float) for point in ring for value in point):
                raise _RingError("há coordenada que não é número")
            if ring[0][:2] != ring[-1][:2]:  # a altitude não conta, porque é descartada
                raise _RingError("o contorno não fecha: o primeiro ponto é diferente do último")
