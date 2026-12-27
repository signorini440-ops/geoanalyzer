"""União e recorte."""

import geopandas as gpd
import pytest
from pyproj import CRS
from shapely.geometry import Polygon, box

from geoanalyzer.geo.vector import clip_theme, dissolve_aoi, select_nearby

UTM = CRS(31983)
X, Y = 333_000, 7_394_000


def quadro(*formas, crs=UTM) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame({"n": range(len(formas))}, geometry=list(formas), crs=crs)


def ret(x0, x1, y0=0, y1=1000):
    return box(X + x0, Y + y0, X + x1, Y + y1)


def recortar(tema, aoi):
    return clip_theme(tema, aoi, dissolve_aoi(aoi), UTM)


def test_uniao_conta_o_trecho_repetido_uma_vez():
    assert dissolve_aoi(quadro(ret(0, 1000), ret(500, 1500))).area == pytest.approx(1_500_000)


def test_recorte_guarda_so_a_parte_de_dentro_e_os_atributos():
    recorte = recortar(quadro(ret(-500, 300), ret(5000, 6000)), quadro(ret(0, 1000)))
    assert list(recorte["n"]) == [0]
    assert recorte.area.sum() == pytest.approx(300_000)


def test_toque_na_borda_e_no_canto_nao_conta():
    recorte = recortar(quadro(ret(1000, 1400), ret(1000, 1400, 1000, 1400)), quadro(ret(0, 1000)))
    assert recorte.empty


def test_linha_solta_do_recorte_e_descartada():
    # O "L" entra 100 m na área embaixo e só encosta nela em cima.
    forma = Polygon(
        [
            (X + a, Y + b)
            for a, b in [(900, 0), (1200, 0), (1200, 1000), (1000, 1000), (1000, 500), (900, 500)]
        ]
    )
    recorte = recortar(quadro(forma), quadro(ret(0, 1000)))
    assert set(recorte.geom_type) == {"Polygon"}
    assert recorte.area.sum() == pytest.approx(50_000)


def test_buraco_na_area_fica_de_fora():
    aoi = quadro(ret(0, 1000).difference(ret(200, 400, 200, 400)))
    assert recortar(quadro(ret(0, 1000)), aoi).area.sum() == pytest.approx(960_000)


def test_camada_longe_nem_e_projetada():
    aoi = quadro(ret(0, 1000))
    tema = quadro(box(-46.7, -23.6, -46.6, -23.5), box(100, 60, 101, 61), crs=4326)
    assert list(select_nearby(tema, aoi)["n"]) == [0]


def test_borda_curva_de_area_grande_nao_perde_vizinhos():
    # Em Albers, o paralelo do sul sai da caixa formada só pelos quatro cantos.
    aoi = quadro(box(-73, -33, -35, -32.9), crs=4326)
    albers = aoi.set_geometry(aoi.segmentize(0.01)).to_crs(10857)
    x0, y0, x1, y1 = albers.total_bounds
    pontas = quadro(box(x0, y0, x1, y0 + 100), box(x0, y1 - 100, x1, y1), crs=10857)
    assert list(select_nearby(pontas, aoi)["n"]) == [0, 1]
