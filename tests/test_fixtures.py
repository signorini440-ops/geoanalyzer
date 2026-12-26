"""Confere as fixtures sintéticas contra resultados calculados à mão.

As contas aqui usam GeoPandas direto, de propósito. O núcleo que fará essas contas nasce nas
Fases 1 e 2 e terá de chegar aos mesmos números.
"""

import json
import sys
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import shape

PASTA = Path(__file__).parent / "fixtures"
sys.path.insert(0, str(PASTA))
import gerar  # noqa: E402

CRS_CALCULO = 31983
TOLERANCIA_HA = 1e-5  # 0,1 m²
TEMAS = json.loads((PASTA / "esperado.json").read_text(encoding="utf-8"))
TEMAS.pop("_nota")


def ler(nome: str) -> gpd.GeoDataFrame:
    return gpd.read_file(PASTA / "sinteticas" / f"{nome}.geojson")


def hectares(geometria) -> float:
    return geometria.area / 10_000


@pytest.mark.parametrize("nome", gerar.todas())
def test_arquivo_salvo_corresponde_ao_gerador(nome):
    salvo = json.loads((PASTA / "sinteticas" / f"{nome}.geojson").read_text(encoding="utf-8"))
    novo = gerar.todas()[nome]
    assert len(salvo["features"]) == len(novo["features"])
    for a, b in zip(salvo["features"], novo["features"], strict=True):
        assert a["properties"] == b["properties"]
        assert a["properties"]["origem"] == "sintetica"
        assert shape(a["geometry"]).equals_exact(shape(b["geometry"]), tolerance=1e-9)


def test_aoi_quadrada_mede_100_hectares():  # T01
    area = ler("aoi_quadrada").to_crs(CRS_CALCULO).union_all().area
    assert area == pytest.approx(1_000_000, abs=0.1)


def test_aoi_sobreposta_usa_uniao_e_nao_soma():  # T04
    aoi = ler("aoi_sobreposta").to_crs(CRS_CALCULO)
    assert aoi.area.sum() / 10_000 == pytest.approx(200, abs=TOLERANCIA_HA)
    assert hectares(aoi.union_all()) == pytest.approx(150, abs=TOLERANCIA_HA)


@pytest.mark.parametrize("nome", TEMAS)
def test_tema_bate_com_conta_manual(nome):  # T02, T03, T05, T08, T09
    esperado = TEMAS[nome]
    aoi = ler("aoi_quadrada").to_crs(CRS_CALCULO).union_all()
    tema = ler(nome).to_crs(CRS_CALCULO)
    tema["classe"] = tema["classe"].astype("object").where(tema["classe"].notna(), "(sem classe)")
    tema.geometry = tema.intersection(aoi)

    classes = {c: hectares(g.union_all()) for c, g in tema.groupby("classe").geometry}
    coberta = hectares(tema.union_all())

    assert classes == pytest.approx(esperado["classes"], abs=TOLERANCIA_HA)
    assert coberta == pytest.approx(esperado["coberta"], abs=TOLERANCIA_HA)
    assert hectares(aoi) - coberta == pytest.approx(esperado["sem_cobertura"], abs=TOLERANCIA_HA)
    # Vale porque, nas fixtures, no máximo duas classes se sobrepõem no mesmo lugar.
    assert sum(classes.values()) - coberta == pytest.approx(
        esperado["sobreposta"], abs=TOLERANCIA_HA
    )


def test_entradas_ruins_sao_mesmo_ruins():  # T06: material para a Fase 1 rejeitar
    assert ler("aoi_vazia").empty
    assert not ler("aoi_invalida").is_valid.all()
    assert set(ler("aoi_pontos").geom_type) == {"MultiPoint"}


def test_leitor_assume_wgs84_quando_o_arquivo_nao_declara_crs():  # T07
    """A biblioteca não avisa. A Fase 1 terá de detectar coordenadas impossíveis sozinha."""
    aoi = ler("aoi_metros_sem_crs")
    assert aoi.crs.to_epsg() == 4326
    assert aoi.total_bounds[0] > 180  # longitude impossível


def test_web_mercator_erra_a_area():
    """Por que a especificação proíbe EPSG:3857: aqui o erro passa de 15%."""
    area = ler("aoi_quadrada").to_crs(3857).union_all().area
    assert area > 1_150_000
