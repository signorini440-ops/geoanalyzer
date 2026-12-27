"""Escolha do CRS do cálculo e projeção dos dados."""

import geopandas as gpd
import pytest
from pyproj import CRS
from shapely.geometry import box

from geoanalyzer.exceptions import CrsError
from geoanalyzer.geo.crs import (
    choose_analysis_crs,
    datum_warning,
    longest_side,
    parse_target_crs,
    reproject,
)
from geoanalyzer.geo.metrics import geodesic_area


def area(*limites, crs=4326) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=[box(*limites)], crs=crs)


@pytest.mark.parametrize(
    ("limites", "epsg"),
    [
        ((-46.7, -23.6, -46.6, -23.5), 31983),  # São Paulo, zona 23 sul
        ((-60.8, 2.7, -60.6, 2.9), 31974),  # Boa Vista, zona 20 norte
        ((-51.1, -0.1, -51.0, 0.08), 31982),  # cruza o equador, quase toda ao sul
        ((-48.1, -15.9, -47.9, -15.7), 10857),  # Brasília, entre as zonas 22 e 23
        ((-60, -20, -45, -5), 10857),  # várias zonas
        ((2.3, 48.8, 2.4, 48.9), 32631),  # Paris: fora do SIRGAS
        ((-10, 35, 30, 60), 6933),  # Europa
    ],
)
def test_escolhe_pelo_lugar_e_tamanho(limites, epsg):
    crs, motivo = choose_analysis_crs(area(*limites))
    assert crs.to_epsg() == epsg
    assert motivo


def test_polo_nao_tem_projecao_adequada():
    with pytest.raises(CrsError, match="polos"):
        choose_analysis_crs(area(-100, 80, 100, 89))


@pytest.mark.parametrize("valor", [4326, "EPSG:2225", 4978])  # graus, pés, geocêntrico
def test_crs_pedido_tem_de_ser_em_metros(valor):
    with pytest.raises(CrsError, match="em metros"):
        parse_target_crs(valor)


def test_crs_pedido_desconhecido():
    with pytest.raises(CrsError, match="Não reconheço"):
        parse_target_crs("EPSG:0")


def test_retangulo_grande_em_graus_mantem_a_area():
    """Sem pontos no meio das arestas, 5° x 5° perderia o arco dos paralelos."""
    dados = area(-55, -20, -50, -15)
    projetada = reproject(dados, CRS(10857), longest_side(dados)).geometry.iloc[0]
    sem_pontos = dados.to_crs(10857).geometry.iloc[0]
    # Faixa entre dois paralelos: integral da fórmula do elipsoide, sem usar projeção.
    referencia = area_da_faixa(-20, -15, 5)
    assert projetada.area == pytest.approx(referencia, rel=1e-6)
    assert abs(sem_pontos.area / referencia - 1) > 1e-6
    assert geodesic_area(projetada, 10857) == pytest.approx(referencia, rel=1e-6)


def area_da_faixa(sul: float, norte: float, largura: float) -> float:
    from math import atanh, radians, sin, sqrt

    a, f = 6378137.0, 1 / 298.257223563
    e = sqrt(f * (2 - f))

    def q(graus: float) -> float:
        s = sin(radians(graus))
        return s / (1 - (e * s) ** 2) + atanh(e * s) / e

    return radians(largura) * a**2 * (1 - e**2) / 2 * (q(norte) - q(sul))


def test_datum_antigo_gera_aviso():
    assert datum_warning(CRS(4326), "A área") == []
    assert datum_warning(CRS(31983), "A área") == []
    assert "alguns metros" in datum_warning(CRS(29193), "A área")[0]  # SAD69 / UTM 23S


@pytest.mark.parametrize("valor", ["EPSG:3857", "ESRI:102100"])
def test_web_mercator_e_recusado_sempre(valor):
    # No equador ele muda a área em menos de 1% e passaria na conferência de tamanho.
    with pytest.raises(CrsError, match="Web Mercator"):
        parse_target_crs(valor)
