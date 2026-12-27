"""Contas de área, comparadas com contagem de quadradinhos em uma grade."""

import geopandas as gpd
import numpy as np
import pytest
import shapely
from shapely.geometry import box

from geoanalyzer.exceptions import CalculationError
from geoanalyzer.geo import metrics
from geoanalyzer.geo.validate import validate_aoi, validate_theme
from geoanalyzer.services.analysis import analyze

X, Y = 333_000, 7_394_000
CELULA = 10  # metros
LADO = 100  # células


def sortear(gerador, quantidade: int):
    """Retângulos alinhados à grade, como geometria e como matriz de células."""
    formas, mascaras = [], []
    for _ in range(quantidade):
        c0, l0 = gerador.integers(0, LADO - 5, 2)
        c1, l1 = c0 + gerador.integers(1, 50), l0 + gerador.integers(1, 50)
        c1, l1 = min(c1, LADO), min(l1, LADO)
        formas.append(box(X + c0 * CELULA, Y + l0 * CELULA, X + c1 * CELULA, Y + l1 * CELULA))
        mascara = np.zeros((LADO, LADO), bool)
        mascara[l0:l1, c0:c1] = True
        mascaras.append(mascara)
    return formas, mascaras


@pytest.mark.parametrize("em_graus", [False, True])
@pytest.mark.parametrize("semente", range(15))
def test_bate_com_a_contagem_de_celulas(semente, em_graus):
    gerador = np.random.default_rng(semente)
    formas_aoi, mascaras_aoi = sortear(gerador, 3)
    formas, mascaras = sortear(gerador, 12)
    classes = [["mata", "pasto", "agua", None][i] for i in gerador.integers(0, 4, 12)]

    aoi = gpd.GeoDataFrame(geometry=formas_aoi, crs=31983)
    tema = gpd.GeoDataFrame({"classe": classes}, geometry=formas, crs=31983)
    if em_graus:
        aoi, tema = (g.set_geometry(g.segmentize(50)).to_crs(4326) for g in (aoi, tema))
    r = analyze(validate_aoi(aoi), validate_theme(tema, "classe"), 31983)

    dentro = np.any(mascaras_aoi, axis=0)
    por_classe = {
        c: dentro & np.any([m for m, k in zip(mascaras, classes, strict=True) if k == c], axis=0)
        for c in dict.fromkeys(classes)
    }
    vezes = np.sum(list(por_classe.values()), axis=0)
    m2 = CELULA**2

    def bate(calculado, celulas):
        assert calculado == pytest.approx(celulas.sum() * m2, abs=0.1)

    bate(r.aoi_area_m2, dentro)
    bate(r.covered_area_m2, vezes >= 1)
    bate(r.uncovered_area_m2, dentro & (vezes == 0))
    bate(r.overlap_area_m2, vezes >= 2)
    assert {linha.class_id for linha in r.rows} == set(por_classe)
    for linha in r.rows:
        bate(linha.area_m2, por_classe[linha.class_id])


def test_unidades():
    linha = metrics.ClassMetric("mata", "mata", 1_000_000, 100, 1)
    assert (linha.area_ha, linha.area_km2) == (100, 1)


def test_tolerancia_cresce_so_em_areas_enormes():
    assert metrics.tolerance(1e6) == 0.1
    assert metrics.tolerance(1e12) == pytest.approx(1000)


def test_conta_que_nao_fecha_interrompe():
    linhas = (metrics.ClassMetric("mata", "mata", 200, 200, 1),)
    with pytest.raises(CalculationError, match="maior que a área"):
        metrics._check(metrics.AreaMetrics(100, 200, 0, 0, 0, 0.1, linhas))


def test_area_geodesica_desconta_buraco_e_soma_partes():
    cheio = box(X, Y, X + 1000, Y + 1000)
    furado = cheio.difference(box(X + 200, Y + 200, X + 400, Y + 400))
    partes = shapely.union_all([furado, box(X + 2000, Y, X + 3000, Y + 1000)])
    proporcao = metrics.geodesic_area(partes, 31983) / metrics.geodesic_area(cheio, 31983)
    assert proporcao == pytest.approx(1.96, abs=1e-4)
