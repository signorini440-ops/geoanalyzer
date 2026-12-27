"""Descobre o CRS do arquivo, confere as coordenadas e escolhe o CRS do cálculo."""

import math
from typing import Any

import geopandas as gpd
import shapely
from pyproj import CRS, Transformer
from pyproj.aoi import AreaOfInterest
from pyproj.database import query_utm_crs_info
from pyproj.exceptions import CRSError as ProjError

from geoanalyzer.exceptions import CrsError

WGS84 = CRS.from_epsg(4326)
BRAZIL_ALBERS = CRS.from_epsg(10857)
WORLD_EQUAL_AREA = CRS.from_epsg(6933)
SAME_POSITION_DATUMS = ("World Geodetic System 1984", "Sistema de Referencia Geocentrico")
WEB_MERCATOR_METHOD = "Popular Visualisation Pseudo Mercator"
METERS_PER_DEGREE = 111_320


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


def choose_analysis_crs(aoi: gpd.GeoDataFrame) -> tuple[CRS, str]:
    """Escolhe um CRS em metros para a área e explica a escolha."""
    west, south, east, north = (float(v) for v in aoi.to_crs(WGS84).total_bounds)
    bounds = AreaOfInterest(west, south, east, north)

    for datum in ("SIRGAS 2000", "WGS 84"):
        options = query_utm_crs_info(datum_name=datum, area_of_interest=bounds, contains=True)
        if options:
            hemisphere = "N" if (south + north) / 2 >= 0 else "S"
            best = next((o for o in options if o.name.endswith(hemisphere)), options[0])
            return CRS.from_epsg(best.code), "A área cabe em uma zona UTM."

    if _contains(BRAZIL_ALBERS, bounds):
        reason = "A área passa de uma zona UTM. Foi usada uma projeção do Brasil que preserva área."
        return BRAZIL_ALBERS, reason
    if _contains(WORLD_EQUAL_AREA, bounds):
        reason = "A área passa de uma zona UTM. Foi usada uma projeção mundial que preserva área."
        return WORLD_EQUAL_AREA, reason
    raise CrsError("A área está perto demais dos polos para as projeções disponíveis.")


def _contains(crs: CRS, bounds: AreaOfInterest) -> bool:
    area = crs.area_of_use
    return (
        area.west <= bounds.west_lon_degree
        and area.east >= bounds.east_lon_degree
        and area.south <= bounds.south_lat_degree
        and area.north >= bounds.north_lat_degree
    )


def parse_target_crs(value: str | int) -> CRS:
    """Lê o CRS pedido pelo usuário. Só aceita CRS projetado em metros."""
    try:
        crs = CRS.from_user_input(value)
    except ProjError as error:
        raise CrsError(f"Não reconheço o CRS de cálculo {value!r}.") from error
    if not crs.is_projected or {axis.unit_name for axis in crs.axis_info} != {"metre"}:
        raise CrsError(f"O CRS de cálculo precisa ser projetado e em metros. {crs.name} não é.")
    # Perto do equador ela deforma pouco e passaria na conferência de tamanho.
    if crs.coordinate_operation and crs.coordinate_operation.method_name == WEB_MERCATOR_METHOD:
        raise CrsError("Web Mercator é para mostrar mapas, não para medir área. Escolha outro CRS.")
    return crs


def longest_side(aoi: gpd.GeoDataFrame) -> float:
    """Maior lado, em metros, que pode ser projetado sem ganhar pontos no meio.

    Uma reta em um CRS vira curva em outro. Sem pontos no meio, sobra um vão falso entre um lado
    comprido e os vizinhos dele, que têm cantos em outros lugares. O vão cresce com o quadrado do
    lado, e a tolerância cresce com a área; a raiz da largura mantém o vão abaixo da tolerância.
    """
    west, south, east, north = aoi.to_crs(WGS84).total_bounds
    width_km = max(east - west, north - south) * METERS_PER_DEGREE / 1000
    return min(max(50.0, 16 * math.sqrt(width_km)), 1000.0)


def add_points(data: gpd.GeoDataFrame, longest_m: float) -> gpd.GeoDataFrame:
    """Põe pontos no meio dos lados compridos. A forma não muda no CRS em que os dados estão."""
    crs = CRS(data.crs)
    if crs.is_geographic:
        longest = longest_m / METERS_PER_DEGREE
    else:  # nem todo CRS projetado está em metros
        longest = longest_m / crs.axis_info[0].unit_conversion_factor
    return data.set_geometry(data.geometry.segmentize(longest))


def reproject(data: gpd.GeoDataFrame, crs: CRS, longest_m: float) -> gpd.GeoDataFrame:
    """Leva os dados para o CRS do cálculo, mantendo o contorno no lugar."""
    if CRS(data.crs).equals(crs):
        return data
    projected = add_points(data, longest_m).to_crs(crs)
    if not shapely.is_valid(projected.geometry.values).all():
        raise CrsError(
            f"Um polígono ficou inválido ao passar para {crs.name}. "
            "Ele pode ser grande demais para essa projeção ou ter partes quase coladas."
        )
    return projected


def datum_warning(crs: CRS, name: str) -> list[str]:
    """Avisa quando o arquivo usa um datum antigo, como SAD69 ou Córrego Alegre."""
    datum = CRS(crs).geodetic_crs.datum.name
    if datum.startswith(SAME_POSITION_DATUMS):
        return []
    return [f"{name} usa o datum {datum}. A conversão pode deslocar os dados em alguns metros."]
