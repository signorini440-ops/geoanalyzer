"""Abre a tela sem navegador e percorre o caminho do usuário."""

import json
import tempfile
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import box
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).parents[1]
SINTETICAS = RAIZ / "tests" / "fixtures" / "sinteticas"


@pytest.fixture
def tela() -> AppTest:
    return AppTest.from_file(str(RAIZ / "app.py"), default_timeout=30).run()


def enviar(tela: AppTest, chave: str, nome: str, conteudo: bytes | None = None) -> AppTest:
    conteudo = conteudo or (SINTETICAS / f"{nome}.geojson").read_bytes()
    enviado = (f"{nome}.geojson", conteudo, "application/geo+json")
    return tela.file_uploader(key=chave).set_value(enviado).run()


def calcular(tela: AppTest) -> AppTest:
    return next(b for b in tela.button if b.label == "Calcular").click().run()


def metricas(tela: AppTest) -> list[str]:
    return [m.value for m in tela.metric]


def test_comeca_pedindo_arquivos(tela):
    assert not tela.exception
    assert not tela.button
    assert "Envie a área" in tela.markdown[-1].value


def test_exemplo_do_inicio_ao_fim(tela):
    tela.toggle[0].set_value(True).run()
    assert "inventado" in tela.info[0].value
    assert tela.selectbox[0].value == "uso"
    assert metricas(tela) == []  # nada de número antes de calcular
    calcular(tela)
    assert not tela.exception
    assert metricas(tela) == ["1.674,25 ha", "1.580,65 ha", "93,60 ha"]


def test_arquivos_enviados(tela):
    enviar(tela, "area", "aoi_quadrada")
    assert "Agora envie a camada" in tela.markdown[-1].value
    enviar(tela, "camada", "tema_disjunto")
    assert tela.selectbox[0].options == ["origem", "classe"]
    tela.selectbox[0].set_value("classe").run()
    calcular(tela)
    assert metricas(tela) == ["100,00 ha", "90,00 ha", "10,00 ha"]


def test_ver_o_exemplo_nao_perde_os_arquivos_enviados(tela):
    enviar(tela, "area", "aoi_quadrada")
    tela.toggle[0].set_value(True).run()
    tela.toggle[0].set_value(False).run()
    assert "aoi_quadrada.geojson" in tela.success[0].value.replace("\\", "")


def test_sobreposicao_mostra_aviso_e_nao_o_grafico(tela):
    enviar(tela, "area", "aoi_quadrada")
    enviar(tela, "camada", "tema_sobreposto")
    tela.selectbox[0].set_value("classe").run()
    calcular(tela)
    assert any("sobrepostas" in w.value for w in tela.warning)
    assert any("Sem gráfico" in m.value for m in tela.markdown)


def test_sobreposicao_pequena_mostra_o_grafico_e_diz_quanto(tela):
    x, y = 333_000, 7_394_000
    metades = [box(x, y, x + 500.05, y + 1000), box(x + 500, y, x + 1000, y + 1000)]
    camada = gpd.GeoDataFrame({"c": ["a", "b"]}, geometry=metades, crs=31983).to_crs(4326)
    enviar(tela, "area", "aoi_quadrada")
    enviar(tela, "camada", "metades", camada.to_json().encode())
    calcular(tela)
    assert not tela.exception
    assert not any("Sem gráfico" in m.value for m in tela.markdown)
    assert any("se repetem em" in c.value for c in tela.caption)


@pytest.mark.parametrize("nome", ["aoi_vazia", "aoi_invalida", "aoi_pontos", "aoi_metros_sem_crs"])
def test_area_ruim_mostra_erro_e_nao_deixa_calcular(tela, nome):
    enviar(tela, "area", nome)
    enviar(tela, "camada", "tema_disjunto")
    assert not tela.exception
    assert len(tela.error) == 1
    assert not tela.button


def test_mudar_a_entrada_apaga_o_resultado_antigo(tela):
    enviar(tela, "area", "aoi_quadrada")
    enviar(tela, "camada", "tema_disjunto")
    calcular(tela)
    assert metricas(tela)
    enviar(tela, "camada", "tema_externo")
    assert metricas(tela) == []


def test_crs_errado_explica(tela):
    tela.toggle[0].set_value(True).run()
    tela.text_input[0].set_value("EPSG:3857").run()
    calcular(tela)
    assert "Web Mercator" in tela.error[0].value
    assert metricas(tela) == []


def test_nome_de_arquivo_nao_sai_da_pasta_temporaria_e_ela_some(tela, tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))
    (tmp_path / "temp").mkdir()
    enviar(tela, "area", "../../fuga", (SINTETICAS / "aoi_quadrada.geojson").read_bytes())
    enviar(tela, "camada", "tema_disjunto")
    calcular(tela)
    assert metricas(tela)
    assert [p.name for p in tmp_path.rglob("*")] == ["temp"]


def test_classe_com_markdown_aparece_como_texto(tela):
    tema = json.loads((SINTETICAS / "tema_disjunto.geojson").read_text(encoding="utf-8"))
    tema["features"][0]["properties"]["classe"] = "![x](http://exemplo.invalid/a.png)"
    enviar(tela, "area", "aoi_quadrada")
    enviar(tela, "camada", "tema_disjunto", json.dumps(tema).encode())
    tela.selectbox[0].set_value("classe").run()
    calcular(tela)
    nomes = list(tela.table[0].value["Classe"])
    assert r"\!\[x\]\(http\://exemplo\.invalid/a\.png\)" in nomes


def baixaveis(tela: AppTest) -> list[tuple[str, bytes]]:
    guardado = tela.session_state["resultado"]
    return [(arquivo.nome, arquivo.conteudo) for arquivo in guardado[2]]


def test_oferece_os_tres_arquivos_so_depois_de_calcular(tela):
    tela.toggle[0].set_value(True).run()
    assert not tela.get("download_button")
    calcular(tela)
    rotulos = [b.label for b in tela.get("download_button")]
    assert rotulos == ["Tabela (CSV)", "Mapa (GeoJSON)", "Ficha do cálculo (JSON)"]
    ficha = json.loads(baixaveis(tela)[2][1])
    assert "inventado" in ficha["entradas"]["fontes"]["area"]


def test_numeros_baixados_sao_os_da_tela(tela):
    tela.toggle[0].set_value(True).run()
    calcular(tela)
    linhas = baixaveis(tela)[0][1].decode("utf-8-sig").splitlines()
    total, coberto, sem_dados = (
        next(x for x in linhas if x.startswith(f"{tipo};")).split(";")[3]
        for tipo in ("total", "coberto", "sem_dados")
    )
    na_tela = [m.removesuffix(" ha").replace(".", "").replace(",", ".") for m in metricas(tela)]
    baixados = [f"{float(v.replace(',', '.')):.2f}" for v in (total, coberto, sem_dados)]
    assert baixados == na_tela


def test_fonte_escrita_vai_para_a_ficha(tela):
    enviar(tela, "area", "aoi_quadrada")
    enviar(tela, "camada", "tema_disjunto")
    tela.text_input(key="fonte_camada").set_value("Mapa do órgão X, 2024").run()
    calcular(tela)
    ficha = json.loads(baixaveis(tela)[2][1])
    assert ficha["entradas"]["fontes"] == {"camada": "Mapa do órgão X, 2024"}
    tela.text_input(key="fonte_camada").set_value("Outra").run()
    assert metricas(tela) == []  # mudou o que vai na ficha, então é preciso calcular de novo
