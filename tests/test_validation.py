"""Validação: entrada ruim não pode chegar ao cálculo (T06, T07 e T08 da especificação)."""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Polygon, box

from geoanalyzer.exceptions import CrsError, ValidationError
from geoanalyzer.geo.validate import class_fields, validate_aoi, validate_theme
from geoanalyzer.io.vector import load_vector

SINTETICAS = Path(__file__).parent / "fixtures" / "sinteticas"
AREA = box(-46, -23, -45.9, -22.9)


def ler(nome: str) -> gpd.GeoDataFrame:
    return load_vector(SINTETICAS / f"{nome}.geojson")[0]


def tema(valores: list, campo: str = "classe") -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame({campo: valores}, geometry=[AREA] * len(valores), crs=4326)


@pytest.mark.parametrize(("nome", "feicoes"), [("aoi_quadrada", 1), ("aoi_sobreposta", 2)])
def test_aoi_boa_passa(nome, feicoes):
    camada = validate_aoi(ler(nome), ["aviso da leitura"])
    assert camada.feature_count == feicoes
    assert camada.original_crs == "EPSG:4326"
    assert camada.geometry_types == ("Polygon",)
    assert camada.warnings == ("aviso da leitura",)


@pytest.mark.parametrize(
    ("nome", "erro", "mensagem"),
    [
        ("aoi_vazia", ValidationError, "nenhuma feição"),
        ("aoi_invalida", ValidationError, "Self-intersection"),
        ("aoi_pontos", ValidationError, "MultiPoint"),
        ("aoi_metros_sem_crs", CrsError, "parece estar em metros"),
    ],
)
def test_aoi_ruim_e_bloqueada(nome, erro, mensagem):
    with pytest.raises(erro, match=mensagem):
        validate_aoi(ler(nome))


@pytest.mark.parametrize("ruim", [None, Polygon()])
def test_feicao_sem_geometria_e_bloqueada(ruim):
    dados = gpd.GeoDataFrame(geometry=[AREA, ruim], crs=4326)
    with pytest.raises(ValidationError, match="sem geometria: 2"):
        validate_aoi(dados)


def test_mistura_de_tipos_diz_quais_feicoes():
    linhas = [LineString([(-46, -23), (-45, -22)])] * 7
    with pytest.raises(ValidationError, match=r"LineString nas feições 2, 3, 4, 5, 6 e mais 2"):
        validate_aoi(gpd.GeoDataFrame(geometry=[AREA, *linhas], crs=4326))


def test_sem_crs_e_bloqueada():
    with pytest.raises(ValidationError, match="sem CRS"):
        validate_aoi(gpd.GeoDataFrame(geometry=[AREA]))


def test_metros_com_crs_certo_passam():
    dados = gpd.GeoDataFrame(geometry=[box(333_000, 7_394_000, 334_000, 7_395_000)], crs=31983)
    assert validate_aoi(dados).original_crs == "EPSG:31983"


def test_dados_fora_da_regiao_do_crs():
    graus_como_metros = gpd.GeoDataFrame(geometry=[AREA], crs=31983)
    with pytest.raises(CrsError, match="fora da região"):
        validate_aoi(graus_como_metros)


def test_dados_em_parte_fora_da_regiao_viram_aviso():
    # A zona 23S vai de 48°W a 42°W; este retângulo começa um pouco antes.
    dados = gpd.GeoDataFrame(geometry=[box(150_000, 7_394_000, 334_000, 7_395_000)], crs=31983)
    assert "Parte dos dados" in validate_aoi(dados).warnings[0]


def test_tema_bom_passa():
    camada = validate_theme(ler("tema_disjunto"), "classe")
    assert camada.class_field == "classe"
    assert camada.warnings == ()


def test_campo_que_nao_existe_mostra_os_disponiveis():
    dados = ler("tema_disjunto")
    assert class_fields(dados) == ["origem", "classe"]
    with pytest.raises(ValidationError, match="disponíveis: origem, classe"):
        validate_theme(dados, "uso")
    with pytest.raises(ValidationError, match='campo "geometry"'):
        validate_theme(dados, "geometry")


def test_tema_vazio_e_bloqueado():
    with pytest.raises(ValidationError, match="nenhuma feição"):
        validate_theme(ler("aoi_vazia"), "classe")


def test_sem_classe_vira_aviso_e_nao_erro():
    assert "1 de 2" in validate_theme(ler("tema_classe_nula"), "classe").warnings[0]
    assert "2 de 3" in validate_theme(tema(["mata", "  ", None]), "classe").warnings[0]


def test_texto_e_numero_misturados_viram_aviso():
    assert "mistura" in validate_theme(tema([1, "1"]), "classe").warnings[0]
    assert validate_theme(tema([1, 2.5]), "classe").warnings == ()


def test_lista_nao_serve_de_classe():
    with pytest.raises(ValidationError, match="listas ou objetos"):
        validate_theme(tema([["a"], ["b"]]), "classe")


def test_validar_nao_mexe_nos_dados_de_entrada():
    dados = ler("tema_disjunto")
    copia = dados.copy()
    camada = validate_theme(dados, "classe")
    camada.data["nova"] = 1
    assert dados.equals(copia)


@pytest.mark.parametrize(
    ("valores", "mensagem"), [([True, 1], "mesma classe"), ([1e999], "grande")]
)
def test_classe_que_confundiria_o_calculo_e_bloqueada(valores, mensagem):
    with pytest.raises(ValidationError, match=mensagem):
        validate_theme(tema(pd.Series(valores, dtype=object)), "classe")


def test_camada_so_com_desenhos_explica_o_que_falta():
    camada = gpd.GeoDataFrame(geometry=[box(0, 0, 1, 1)], crs="EPSG:4326")
    with pytest.raises(ValidationError, match="Falta o campo que diz a classe"):
        validate_theme(camada, "")
