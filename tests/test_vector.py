"""Leitura: o que abre, o que é recusado e o que vira aviso."""

import json
from pathlib import Path

import pytest

from geoanalyzer.config import Limits
from geoanalyzer.exceptions import CrsError, ReadError
from geoanalyzer.io.vector import load_vector

SINTETICAS = Path(__file__).parent / "fixtures" / "sinteticas"
QUADRADO = [[[-46, -23], [-45.9, -23], [-45.9, -22.9], [-46, -22.9], [-46, -23]]]


def feicao(coordenadas=QUADRADO, tipo="Polygon", **propriedades) -> dict:
    return {
        "type": "Feature",
        "properties": propriedades,
        "geometry": {"type": tipo, "coordinates": coordenadas},
    }


def colecao(*feicoes, **extra) -> dict:
    return {"type": "FeatureCollection", "features": list(feicoes), **extra}


@pytest.fixture
def gravar(tmp_path):
    def _gravar(conteudo, nome="teste.geojson") -> Path:
        caminho = tmp_path / nome
        if isinstance(conteudo, bytes):
            caminho.write_bytes(conteudo)
        else:
            texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo)
            caminho.write_text(texto, encoding="utf-8")
        return caminho

    return _gravar


def test_le_todas_as_feicoes_e_atributos():
    dados, avisos = load_vector(SINTETICAS / "tema_disjunto.geojson")
    assert list(dados["classe"]) == ["vegetacao", "agropecuaria"]
    assert dados.crs.to_epsg() == 4326
    assert avisos == []


def test_aceita_feature_solta_e_bom_do_windows(gravar):
    dados, _ = load_vector(gravar(b"\xef\xbb\xbf" + json.dumps(feicao()).encode()))
    assert len(dados) == 1


def test_codigo_inteiro_nao_vira_decimal_quando_ha_nulo(gravar):
    dados, _ = load_vector(gravar(colecao(feicao(classe=1), feicao(classe=None))))
    assert repr(dados["classe"].iloc[0]) == "1"


def test_altitude_e_descartada_com_aviso(gravar):
    com_z = [[[x, y, 700] for x, y in QUADRADO[0]]]
    dados, avisos = load_vector(gravar(colecao(feicao(com_z))))
    assert not dados.has_z.any()
    assert "altitude" in avisos[0]


def test_nao_encontrado_e_formato_errado(tmp_path, gravar):
    with pytest.raises(ReadError, match="não encontrado"):
        load_vector(tmp_path / "nada.geojson")
    with pytest.raises(ReadError, match="formato não aceito"):
        load_vector(gravar("x", "area.shp"))


@pytest.mark.parametrize(
    ("conteudo", "mensagem"),
    [
        ("", "JSON válido"),
        ('{"type": "FeatureCollection", ', "JSON válido"),
        ("[" * 200_000, "JSON válido"),
        ("área".encode("latin-1"), "UTF-8"),
        ("[1, 2]", "não um GeoJSON"),
        ({"type": "Topology"}, "Topology"),
        ({"type": "FeatureCollection"}, "features"),
        (colecao("texto"), "item 1"),
        (colecao({"type": "Feature", "properties": 3, "geometry": None}), "properties"),
        (colecao(feicao(geometry="x")), "reservado"),
        (colecao(feicao(tipo="Poligono")), "feição 1"),
        (colecao(feicao(), feicao([[[0, 0], [1, 1]]])), "feição 2"),
        (colecao(feicao([[["a", 0], [1, 1], [1, 0], ["a", 0]]])), "feição 1"),
        (colecao(feicao([[["-46", "-23"], [-45, -23], [-45, -22], ["-46", "-23"]]])), "número"),
        (colecao(feicao([QUADRADO[0][:-1]])), "não fecha"),
        (colecao(feicao([[QUADRADO[0][:-1]]], tipo="MultiPolygon")), "não fecha"),
        ('{"type": "Feature", "x": NaN}', "NaN"),
        (json.dumps(colecao(feicao())).replace("-45.9", "1e999"), "infinita"),
    ],
)
def test_conteudo_malformado_e_recusado(gravar, conteudo, mensagem):
    with pytest.raises(ReadError, match=mensagem):
        load_vector(gravar(conteudo))


def test_limites_de_tamanho_e_de_feicoes(gravar):
    caminho = gravar(colecao(feicao(), feicao()))
    tamanho = caminho.stat().st_size
    load_vector(caminho, Limits(max_bytes=tamanho, max_features=2))
    with pytest.raises(ReadError, match="MB"):
        load_vector(caminho, Limits(max_bytes=tamanho - 1))
    with pytest.raises(ReadError, match="limite é 1"):
        load_vector(caminho, Limits(max_features=1))


def crs_antigo(nome: str) -> dict:
    return {"type": "name", "properties": {"name": nome}}


def test_crs84_declarado_e_wgs84_sem_aviso(gravar):
    conteudo = colecao(feicao(), crs=crs_antigo("urn:ogc:def:crs:OGC:1.3:CRS84"))
    dados, avisos = load_vector(gravar(conteudo))
    assert dados.crs.to_epsg() == 4326
    assert avisos == []


def test_outro_crs_declarado_e_usado_com_aviso(gravar):
    conteudo = colecao(feicao(), crs=crs_antigo("urn:ogc:def:crs:EPSG::31983"))
    dados, avisos = load_vector(gravar(conteudo))
    assert dados.crs.to_epsg() == 31983
    assert "declara o CRS" in avisos[0]


@pytest.mark.parametrize("crs", [None, {}, "EPSG:4326", crs_antigo("EPSG:999999")])
def test_crs_que_nao_se_reconhece_bloqueia(gravar, crs):
    with pytest.raises(CrsError, match="não dá para reconhecer"):
        load_vector(gravar(colecao(feicao(), crs=crs)))


def test_altitude_diferente_no_fecho_nao_impede_a_leitura(gravar):
    anel = [[-46, -23, 1], [-45.9, -23, 1], [-45.9, -22.9, 1], [-46, -23, 2]]
    dados, avisos = load_vector(gravar(colecao(feicao([anel]))))
    assert dados.is_valid.all()
    assert "altitude" in avisos[0]


def test_letra_corrompida_e_recusada_e_emoji_inteiro_passa(gravar):
    with pytest.raises(ReadError, match="letra corrompida"):
        load_vector(gravar(colecao(feicao(classe="\ud83c"))))
    dados, _ = load_vector(gravar(colecao(feicao(classe="\U0001f333"))))
    assert dados["classe"][0] == "\U0001f333"


def test_geometria_malformada_explica_em_portugues(gravar):
    with pytest.raises(ReadError, match="feição 1. As coordenadas ou o tipo"):
        load_vector(gravar(colecao(feicao([[]]))))
