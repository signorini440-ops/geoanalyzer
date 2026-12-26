"""Descobre o CRS de um GeoJSON e confere se as coordenadas combinam com ele."""

import math
from typing import Any

import geopandas as gpd
from pyproj import CRS, Transformer
from pyproj.exceptions import CRSError as ProjError

from geoanalyzer.exceptions import CrsError

WGS84 = CRS.from_epsg(4326)


def crs_from_geojson(content: dict[str, Any]) -> tuple[CRS, list[str]]:
    """Devolve o CRS do arquivo e os avisos.

    A norma atual do GeoJSON (RFC 7946) usa sempre WGS84 e não tem o campo "crs". Arquivos
    antigos ainda trazem esse campo. Se ele existir, vale o que está escrito nele.
    """
    if "crs" not in content:
        return WGS84, []

    declared = content["crs"]
    try:
        name = declared["properties"]["name"]
        crs = CRS.from_user_input(name)
    except (TypeError, KeyError, ProjError) as error:
        raise CrsError(
            f"O arquivo declara um CRS que não dá para reconhecer: {declared!r}. "
            "Exporte de novo em WGS84 (EPSG:4326)."
        ) from error

    if crs.equals(WGS84, ignore_axis_order=True):
        return WGS84, []
    if not (crs.is_geographic or crs.is_projected):
        raise CrsError(f"O CRS declarado ({crs.name}) não é geográfico nem projetado.")
    return crs, [
        f"O arquivo declara o CRS {crs.name}, e o GeoJSON atual só prevê WGS84. "
        "Foi usado o CRS declarado; confira se está certo."
    ]


def check_extent(data: gpd.GeoDataFrame) -> list[str]:
    """Confere se as coordenadas cabem no CRS. Devolve avisos ou levanta CrsError."""
    if data.empty or data.geometry.isna().all() or data.geometry.is_empty.all():
        return []  # não há coordenada para conferir; validate.py trata a camada vazia

    bounds = tuple(float(v) for v in data.total_bounds)
    crs = CRS(data.crs)
    if crs.is_geographic:
        west, south, east, north = bounds
        if west < -180 or east > 180 or south < -90 or north > 90:
            raise CrsError(
                f"Coordenadas impossíveis em graus: x de {west:.8g} a {east:.8g}, "
                f"y de {south:.8g} a {north:.8g}. O arquivo parece estar em metros, "
                "sem dizer o CRS. Exporte de novo em WGS84 (EPSG:4326)."
            )
    else:
        to_wgs84 = Transformer.from_crs(crs, WGS84, always_xy=True)
        west, south, east, north = to_wgs84.transform_bounds(*bounds)
        if not all(math.isfinite(v) for v in (west, south, east, north)):
            raise CrsError(f"As coordenadas não existem no CRS declarado ({crs.name}).")

    area = crs.area_of_use
    if area is None or area.west > area.east:  # sem área definida ou cruzando o meridiano 180
        return []
    outside = east < area.west or west > area.east or north < area.south or south > area.north
    if outside:
        raise CrsError(
            f"Os dados estão fora da região do CRS {crs.name} ({area.name}). "
            "O CRS declarado deve estar errado."
        )
    if west < area.west or east > area.east or south < area.south or north > area.north:
        return [f"Parte dos dados está fora da região indicada para o CRS {crs.name}."]
    return []
