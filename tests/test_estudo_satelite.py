"""Contas do estudo com satélite, em números inventados e sem internet."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("rasterio", reason="falta instalar o extra do satélite")
pytest.importorskip("sklearn", reason="falta instalar o extra do satélite")
sys.path.insert(0, str(Path(__file__).parents[1] / "estudo_satelite"))

import comum  # noqa: E402
import passo1_amostras as passo1  # noqa: E402
import passo2_treinar as passo2  # noqa: E402
import passo3_mapa as passo3  # noqa: E402
from rasterio.transform import Affine  # noqa: E402


def test_mediana_ignora_nuvem_e_pixel_vazio():
    # Três datas, três pixels. Classe 4 da SCL é planta e 9 é nuvem.
    pilha = np.array([[1000, 9000, 0], [2000, 3000, 0], [6000, 5000, 0]])
    scl = np.array([[4, 9, 4], [4, 4, 4], [4, 4, 4]])
    mediana = comum.mediana_da_epoca(pilha, scl, [0, 0, 0])
    assert mediana[:2] == pytest.approx([0.2, 0.4])
    assert np.isnan(mediana[2])


def test_mediana_tira_o_deslocamento_so_da_data_que_precisa():
    pilha = np.array([[3000], [2000], [2000]])
    mediana = comum.mediana_da_epoca(pilha, np.full((3, 1), 4), [1000, 0, 0])
    assert mediana == pytest.approx([0.2])
    # Sem o desconto só na primeira data, a média das duas primeiras seria outra.
    assert comum.mediana_da_epoca(pilha[:2], np.full((2, 1), 4), [1000, 0]) == pytest.approx([0.2])


@pytest.mark.parametrize(("escuro", "esperado"), [(170, 0), (1170, 1000)])
def test_deslocamento_vem_da_imagem_e_nao_do_aviso(monkeypatch, escuro, esperado):
    imagem = np.full((100, 100), escuro)
    imagem[0, 0] = 0  # pixel vazio não conta
    monkeypatch.setattr(comum, "ler", lambda cena, banda: imagem)
    cena = {"id": "x", "properties": {"earthsearch:boa_offset_applied": esperado == 1000}}
    assert comum.deslocamento(cena) == esperado


def test_deslocamento_duvidoso_para_o_estudo(monkeypatch):
    monkeypatch.setattr(comum, "ler", lambda cena, banda: np.full((10, 10), 750))
    with pytest.raises(RuntimeError, match="não dá para saber"):
        comum.deslocamento({"id": "x"})


def test_indices_apontam_planta_agua_e_cidade():
    # Um pixel de planta, um de água e um de cidade, nessa ordem.
    bandas = {
        "red": np.array([0.04, 0.03, 0.20]),
        "green": np.array([0.06, 0.06, 0.18]),
        "nir": np.array([0.36, 0.02, 0.25]),
        "swir16": np.array([0.15, 0.01, 0.35]),
    }
    contas = comum.indices(bandas)
    assert contas["ndvi"][0] == pytest.approx(0.8)
    assert np.argmax(contas["ndwi"]) == 1
    assert np.argmax(contas["ndbi"]) == 2


def test_cada_codigo_do_mapbiomas_tem_uma_classe_so():
    codigos = [c for grupo in comum.CLASSES.values() for c in grupo]
    assert len(codigos) == len(set(codigos))


def test_vizinhanca_e_igual_no_ponto_e_no_mapa():
    # O modelo treina com janelas do passo 1 e prevê com as do passo 3. Precisam dar o mesmo.
    imagem = np.random.default_rng(1).random((20, 20))
    janela = passo1.janelas(imagem, np.array([7]), np.array([11]))[0]
    media, desvio = passo3.media_e_desvio(imagem)
    assert janela[2, 2] == imagem[7, 11]
    assert media[7, 11] == pytest.approx(janela.mean())
    assert desvio[7, 11] == pytest.approx(janela.std())


def test_pontos_proximos_ficam_no_mesmo_bloco():
    pontos = pd.DataFrame({"lon": [-47.90, -47.80, -47.60], "lat": [-22.10, -22.20, -22.10]})
    a, b, c = passo2.blocos(pontos)
    assert a == b != c


def test_tabela_por_classe_bate_com_a_conta_a_mao():
    matriz = np.zeros((7, 7), dtype=int)
    matriz[0, 0], matriz[0, 1], matriz[1, 0], matriz[1, 1] = 8, 2, 4, 6
    linha = passo2.tabela_por_classe(matriz).iloc[0]
    assert linha["pontos"] == 10
    assert linha["encontrou_%"] == pytest.approx(80)  # 8 de 10
    assert linha["acertou_quando_disse_%"] == pytest.approx(100 * 8 / 12)
    assert linha["iou"] == pytest.approx(8 / 14)


def test_intervalo_contem_a_acuracia():
    certo = np.array([1, 1, 1, 0] * 25)
    baixo, alto = passo2.intervalo(certo, np.repeat(np.arange(20), 5))
    assert baixo < 0.75 < alto


def test_poligonos_guardam_a_area_dos_pixels():
    mapa = np.array([[1, 1, 0], [4, 4, 4]], dtype="uint8")
    poligonos = passo3.em_poligonos(mapa, Affine(20, 0, 200_000, 0, -20, 7_500_000), 32722)
    areas = poligonos.set_index("classe").area
    assert areas["Floresta"] == 2 * 400
    assert areas["Cana"] == 3 * 400  # o pixel zero, sem dado, ficou de fora


def test_pixel_vazio_so_apaga_as_janelas_que_tocam_nele():
    imagem = np.random.default_rng(1).random((20, 20))
    com_vazio = imagem.copy()
    com_vazio[10, 10] = np.nan
    for certo, novo in zip(
        passo3.media_e_desvio(imagem), passo3.media_e_desvio(com_vazio), strict=True
    ):
        vazios = np.zeros((20, 20), bool)
        vazios[8:13, 8:13] = True
        assert np.isnan(novo[vazios]).all()
        assert novo[~vazios] == pytest.approx(certo[~vazios])
