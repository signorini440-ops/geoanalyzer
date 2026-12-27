"""Análise completa, do arquivo ao resultado, contra as respostas calculadas à mão."""

import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pytest
import shapely
from shapely.geometry import box

from geoanalyzer.exceptions import CalculationError, CrsError, GeoAnalyzerError
from geoanalyzer.geo.validate import validate_aoi, validate_theme
from geoanalyzer.models import AnalysisRequest, AnalysisResult
from geoanalyzer.services.analysis import analyze, run_analysis

FIXTURES = Path(__file__).parent / "fixtures"
SINTETICAS = FIXTURES / "sinteticas"
TEMAS = json.loads((FIXTURES / "esperado.json").read_text(encoding="utf-8"))
TEMAS.pop("_nota")


def rodar(aoi="aoi_quadrada", tema="tema_disjunto", **extra) -> AnalysisResult:
    arquivos = (SINTETICAS / f"{nome}.geojson" for nome in (aoi, tema))
    return run_analysis(AnalysisRequest(*arquivos, "classe", **extra))


@pytest.mark.parametrize("nome", TEMAS)
def test_bate_com_a_conta_manual(nome):
    esperado = TEMAS[nome]
    r = rodar(tema=nome)
    classes = {("(sem classe)" if x.class_id is None else x.class_id): x.area_ha for x in r.rows}
    ha = 1 / 10_000
    assert r.calc_crs == "EPSG:31983"
    assert r.aoi_area_m2 * ha == pytest.approx(100, abs=1e-5)
    assert classes == pytest.approx(esperado["classes"], abs=1e-5)
    assert r.covered_area_m2 * ha == pytest.approx(esperado["coberta"], abs=1e-5)
    assert r.uncovered_area_m2 * ha == pytest.approx(esperado["sem_cobertura"], abs=1e-5)
    assert r.overlap_area_m2 * ha == pytest.approx(esperado["sobreposta"], abs=1e-5)


def test_percentual_usa_a_area_toda():
    percentuais = {linha.label: linha.percent_of_aoi for linha in rodar().rows}
    assert percentuais == pytest.approx({"agropecuaria": 50, "vegetacao": 40})


def test_area_sobreposta_vale_a_uniao():
    r = rodar(aoi="aoi_sobreposta")
    assert r.aoi_area_m2 == pytest.approx(1_500_000, abs=0.1)
    assert r.uncovered_area_m2 == pytest.approx(600_000, abs=0.1)


def test_sobreposicao_avisa_e_deixa_de_ser_composicao():
    assert rodar().classes_are_exclusive
    r = rodar(tema="tema_sobreposto")
    assert not r.classes_are_exclusive
    assert "100.000,0 m² (10,00% da área)" in r.warnings[0]


def test_camada_fora_da_area_e_resultado_e_nao_erro():
    r = rodar(tema="tema_externo")
    assert [(x.label, x.area_m2, x.feature_count) for x in r.rows] == [("vegetacao", 0, 0)]
    assert "não cobre" in r.warnings[0]


def test_sem_classe_fica_no_fim_e_separado_de_sem_dados():
    r = rodar(tema="tema_classe_nula")
    assert [linha.label for linha in r.rows] == ["vegetacao", "Sem classe"]
    assert r.uncovered_area_m2 == pytest.approx(100_000, abs=0.1)


@pytest.mark.parametrize("aoi", ["aoi_vazia", "aoi_invalida", "aoi_pontos", "aoi_metros_sem_crs"])
def test_entrada_ruim_nao_gera_resultado(aoi):
    with pytest.raises(GeoAnalyzerError):
        rodar(aoi=aoi)


def test_projecao_que_infla_a_area_e_recusada():
    with pytest.raises(CrsError, match="muda o tamanho"):
        rodar(target_crs=3395)


def test_outra_projecao_da_o_mesmo_percentual():
    utm, albers = rodar(), rodar(target_crs=10857)
    assert albers.calc_crs_reason == "Escolhido pelo usuário."
    assert [x.percent_of_aoi for x in albers.rows] == pytest.approx(
        [x.percent_of_aoi for x in utm.rows], abs=1e-3
    )
    # A projeção de Albers preserva área, então deve bater com a conta sem projeção.
    assert albers.aoi_area_m2 == pytest.approx(albers.aoi_geodesic_area_m2, rel=1e-6)
    assert utm.aoi_geodesic_area_m2 / utm.aoi_area_m2 == pytest.approx(1.000115, abs=1e-6)


def test_registro_de_origem():
    p = rodar(source_metadata={"fonte": "teste"}).provenance
    arquivo = SINTETICAS / "tema_disjunto.geojson"
    assert p.theme_file == "tema_disjunto.geojson"
    assert p.theme_sha256 == hashlib.sha256(arquivo.read_bytes()).hexdigest()
    assert p.source_metadata == {"fonte": "teste"}
    assert p.software_versions["geoanalyzer"]


def test_repetir_da_o_mesmo_resultado():
    a, b = rodar(tema="tema_sobreposto"), rodar(tema="tema_sobreposto")
    assert a.rows == b.rows
    assert a.overlap_area_m2 == b.overlap_area_m2
    assert a.run_id != b.run_id


def test_poligonos_repetidos_da_mesma_classe_contam_uma_vez():
    quadrado = box(333_000, 7_394_000, 334_000, 7_395_000)
    aoi = gpd.GeoDataFrame(geometry=[quadrado], crs=31983)
    tema = gpd.GeoDataFrame({"classe": [1, 1]}, geometry=[quadrado, quadrado], crs=31983)
    r = analyze(validate_aoi(aoi), validate_theme(tema, "classe"))
    assert r.rows[0].percent_of_aoi == pytest.approx(100)
    assert r.rows[0].feature_count == 2
    assert r.classes_are_exclusive
    assert "mesma classe" in r.warnings[0]


def em_metros(*formas, crs) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame({"classe": list("abcdef")[: len(formas)]}, geometry=[*formas], crs=crs)


@pytest.mark.parametrize(
    ("crs", "x", "y", "lado", "calculo"),
    [(4326, -47.6, -22.5, 0.1, None), (31983, 300_000, 7_400_000, 100_000, 10857)],
)
def test_lado_comprido_nao_cria_vao_com_os_vizinhos(crs, x, y, lado, calculo):
    # À esquerda um polígono só; à direita dois, com um canto no meio do lado comum.
    aoi = em_metros(box(x, y, x + lado, y + lado), crs=crs)
    tema = em_metros(
        box(x, y, x + lado * 0.45, y + lado),
        box(x + lado * 0.45, y, x + lado, y + lado * 0.52),
        box(x + lado * 0.45, y + lado * 0.52, x + lado, y + lado),
        crs=crs,
    )
    r = analyze(validate_aoi(aoi), validate_theme(tema, "classe"), calculo)
    assert r.uncovered_area_m2 <= r.tolerance_m2
    assert r.overlap_area_m2 <= r.tolerance_m2


def test_falha_na_conta_de_poligonos_vira_erro_explicado(monkeypatch):
    def falha(*_):
        raise shapely.errors.GEOSException("TopologyException")

    monkeypatch.setattr("geoanalyzer.services.analysis.clip_theme", falha)
    with pytest.raises(CalculationError, match="entre os polígonos"):
        rodar()
