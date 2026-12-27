"""Operações com polígonos: unir a área e recortar a camada."""

import geopandas as gpd
import shapely
from pyproj import CRS

from geoanalyzer.geo.crs import add_points, longest_side, reproject

BOUNDS_MARGIN = 0.01


def dissolve_aoi(aoi: gpd.GeoDataFrame) -> shapely.Geometry:
    """Une os polígonos da área. O que se repete entre eles conta uma vez só."""
    return aoi.geometry.union_all()


def select_nearby(theme: gpd.GeoDataFrame, aoi: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Separa as feições em volta da área, ainda no CRS da camada.

    Assim uma camada do país inteiro não precisa ser projetada em uma zona UTM só.
    """
    west, south, east, north = add_points(aoi, longest_side(aoi)).to_crs(theme.crs).total_bounds
    margin = BOUNDS_MARGIN * max(east - west, north - south)
    box = shapely.box(west - margin, south - margin, east + margin, north + margin)
    return theme[shapely.intersects(theme.geometry.envelope.values, box)]


def clip_theme(
    theme: gpd.GeoDataFrame, aoi: gpd.GeoDataFrame, aoi_union: shapely.Geometry, crs: CRS
) -> gpd.GeoDataFrame:
    """Recorta a camada pela área. Fica só o que tem área: toque de borda não conta."""
    nearby = reproject(select_nearby(theme, aoi), crs, longest_side(aoi))
    shapely.prepare(aoi_union)
    touching = nearby[shapely.intersects(aoi_union, nearby.geometry.values)]
    clipped = touching.set_geometry(touching.geometry.intersection(aoi_union).map(only_polygons))
    return clipped[clipped.area > 0]


def only_polygons(geometry: shapely.Geometry) -> shapely.Geometry:
    """O recorte pode deixar linhas e pontos soltos na borda. Eles não têm área e saem."""
    if geometry.geom_type in ("Polygon", "MultiPolygon"):
        return geometry
    parts = [p for p in shapely.get_parts(geometry) if p.geom_type in ("Polygon", "MultiPolygon")]
    return shapely.union_all(parts) if parts else shapely.Polygon()
