"""Mapa, gráfico e textos. O que se confere aqui são os dados entregues ao Plotly."""

from collections import Counter
from pathlib import Path

import geopandas as gpd
import pytest
import shapely
from shapely.geometry import box

from geoanalyzer.formatting import numero
from geoanalyzer.geo.validate import validate_aoi, validate_theme
from geoanalyzer.services.analysis import analyze
from geoanalyzer.ui.charts import composition_chart
from geoanalyzer.ui.colors import CLASS_COLORS, NO_CLASS_COLOR, OTHERS_COLOR, color_groups
from geoanalyzer.ui.map_view import _lines, nice_length, preview_map, result_map
from geoanalyzer.ui.text import texto_markdown, texto_plotly

RAIZ = Path(__file__).parents[1]
X, Y = 333_000, 7_394_000


def ret(x0, x1, y0=0, y1=1000):
    return box(X + x0, Y + y0, X + x1, Y + y1)


def resultado(*classes, aoi=None):
    """Cada item é (classe, x inicial, x final), em uma área de 1000 m."""
    area = gpd.GeoDataFrame(geometry=[aoi or ret(0, 1000)], crs=31983)
    tema = gpd.GeoDataFrame(
        {"c": [c for c, _, _ in classes]}, geometry=[ret(a, b) for _, a, b in classes], crs=31983
    )
    return analyze(validate_aoi(area), validate_theme(tema, "c"))


def test_numero_brasileiro():
    assert numero(1234567.891) == "1.234.567,89"
    assert numero(0.05, 1) in ("0,1", "0,0")


def test_texto_do_arquivo_nao_vira_comando():
    assert texto_markdown("![x](http://a.b)") == r"\!\[x\]\(http\://a\.b\)"
    assert texto_plotly("<b>a</b>") == "&lt;b&gt;a&lt;/b&gt;"


def test_cores_da_maior_para_a_menor_e_sem_classe_em_cinza():
    grupos = color_groups(resultado(("menor", 0, 100), ("maior", 100, 900), (None, 900, 950)))
    assert [(g.label, g.color) for g in grupos] == [
        ("maior", CLASS_COLORS[0]),
        ("menor", CLASS_COLORS[1]),
        ("Sem classe", NO_CLASS_COLOR),
    ]


def test_classes_demais_vao_para_outras_sem_perder_area():
    r = resultado(*[(f"c{i}", i * 100, i * 100 + 90) for i in range(8)])
    grupos = color_groups(r)
    assert len(grupos) == 6
    assert (grupos[-1].label, grupos[-1].color) == ("Outras classes (3)", OTHERS_COLOR)
    assert sum(g.area_m2 for g in grupos) == pytest.approx(r.covered_area_m2)


def test_classe_com_zero_fica_fora_do_mapa_e_do_grafico():
    r = resultado(("dentro", 0, 500), ("fora", 2000, 3000))
    assert [g.label for g in color_groups(r)] == ["dentro"]


def test_grafico_soma_cem_por_cento():
    figura = composition_chart(resultado(("a", 0, 400), ("b", 400, 900)))
    assert sum(figura.data[0].x) == pytest.approx(100)
    assert list(figura.data[0].text) == ["50,0%", "40,0%", "10,0%"]


def test_sobra_de_arredondamento_nao_esconde_o_grafico():
    pequena = resultado(("a", 0, 500.05), ("b", 500, 1000))  # 50 m², ou 0,005% da área
    assert composition_chart(pequena) is not None
    assert not pequena.classes_are_exclusive  # a ficha continua dizendo que há sobreposição
    assert any("menos de 0,01% da área" in aviso for aviso in pequena.warnings)
    maior = resultado(("a", 0, 500.2), ("b", 500, 1000))  # 200 m², ou 0,02%
    assert composition_chart(maior) is None


def test_com_sobreposicao_nao_ha_grafico_e_o_mapa_mostra_onde():
    r = resultado(("a", 0, 500), ("b", 400, 900))
    assert composition_chart(r) is None
    faixa = next(t for t in result_map(r, "c").data if t.name == "Classes sobrepostas")
    assert (min(faixa.x) - X, max(faixa.x) - X) == pytest.approx((400, 500))


def test_mapa_tem_legenda_nomes_e_escala():
    figura = result_map(resultado(("mata", 0, 600)), "c")
    assert Counter(t.name for t in figura.data if t.showlegend is not False) == Counter(
        ["Sem dados", "mata", "Limite da área"]
    )
    assert {a.text for a in figura.layout.annotations} == {"mata", "Sem dados", "200 m"}


def test_mapa_escapa_o_nome_da_classe():
    figura = result_map(resultado(("<a href='x'>", 0, 600)), "c")
    assert "<a" not in figura.to_json().replace("\\u003c", "<")


def test_buraco_gira_ao_contrario_do_contorno():
    furado = ret(0, 1000).difference(ret(200, 400, 200, 400))
    x, y = _lines(furado)
    corte = x.index(None)
    aneis = [
        zip(x[:corte], y[:corte], strict=True),
        zip(x[corte + 1 :], y[corte + 1 :], strict=True),
    ]
    assert [shapely.is_ccw(shapely.LinearRing(list(anel))) for anel in aneis] == [True, False]


@pytest.mark.parametrize(("metros", "barra"), [(1700, 1000), (999, 500), (250, 200), (5, 5)])
def test_escala_usa_numero_redondo(metros, barra):
    assert nice_length(metros) == barra


def test_previa_troca_camada_enorme_pela_extensao():
    area = gpd.GeoDataFrame(geometry=[ret(0, 1000)], crs=31983)
    tema = gpd.GeoDataFrame(geometry=[ret(0, 500)] * 2001, crs=31983)
    assert preview_map(area, tema).data[0].name == "Extensão da camada"
    assert preview_map(area, tema.head(3)).data[0].name == "Camada"


def test_tela_nao_faz_parte_do_nucleo():
    """O cálculo tem de funcionar sem Streamlit e sem Plotly."""
    for arquivo in (RAIZ / "geoanalyzer").rglob("*.py"):
        if "ui" not in arquivo.parts:
            codigo = arquivo.read_text(encoding="utf-8")
            assert not any(nome in codigo for nome in ("streamlit", "plotly", "geoanalyzer.ui"))


def test_classe_chamada_sem_dados_nao_some_com_o_vazio():
    # O nome igual fazia o mapa escrever "Sem dados" no lugar errado.
    mapa = result_map(resultado(("Sem dados", 0, 300), ("mata", 300, 500)), "c")
    posicoes = sorted(a.x - X for a in mapa.layout.annotations if a.text == "Sem dados")
    assert len(posicoes) == 2
    assert posicoes[0] < 300 and posicoes[1] > 500
