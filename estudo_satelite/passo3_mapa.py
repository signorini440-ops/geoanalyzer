"""Classifica Rio Claro (SP) inteiro e mede as áreas com o GeoAnalyzer.

Usa as mesmas medidas do passo 1, agora em todos os pixels do município.
"""

import gzip
import json
import urllib.request

import geopandas as gpd
import numpy as np
import pandas as pd
from comum import (
    BAIXADOS,
    BANDAS,
    DADOS,
    EPOCAS,
    NOMES,
    PIXEL_M,
    RESULTADOS,
    buscar_cenas,
    deslocamento,
    em_paralelo,
    indices,
    ler,
    mediana_da_epoca,
)
from passo2_treinar import carregar, novo_modelo
from rasterio.features import geometry_mask, shapes, sieve
from rasterio.transform import Affine
from rasterio.windows import Window
from scipy.ndimage import maximum_filter, uniform_filter
from shapely.geometry import shape

from geoanalyzer.io.export import export_results
from geoanalyzer.models import AnalysisRequest
from geoanalyzer.services.analysis import run_analysis

MUNICIPIO, NOME, QUADRO = 3543907, "Rio Claro (SP)", "22KHA"
MALHA = (
    f"https://servicodados.ibge.gov.br/api/v3/malhas/municipios/{MUNICIPIO}"
    "?formato=application/vnd.geo+json&qualidade=maxima"
)
MENOR_MANCHA = 13  # pixels de 20 m, cerca de meio hectare
FOLGA = 3  # pixels a mais em volta do município


def limite() -> gpd.GeoDataFrame:
    """Limite do município, baixado uma vez e guardado em dados/."""
    arquivo = DADOS / "rio_claro.geojson"
    if not arquivo.exists():
        with urllib.request.urlopen(MALHA, timeout=60) as resposta:
            conteudo = resposta.read()
        if conteudo[:2] == b"\x1f\x8b":
            conteudo = gzip.decompress(conteudo)
        # O IBGE entrega em SIRGAS 2000. O GeoJSON que gravamos sai em WGS 84, como manda o formato.
        malha = gpd.GeoDataFrame.from_features(json.loads(conteudo), crs="EPSG:4674")
        malha[["geometry"]].assign(nome=NOME).to_crs(4326).to_file(arquivo, driver="GeoJSON")
    return gpd.read_file(arquivo)


def janela_do_municipio(area: gpd.GeoDataFrame, transform: Affine) -> Window:
    oeste, sul, leste, norte = area.total_bounds
    coluna = int((oeste - transform.c) / PIXEL_M) - FOLGA
    linha = int((transform.f - norte) / PIXEL_M) - FOLGA
    largura = int((leste - oeste) / PIXEL_M) + 2 * FOLGA
    altura = int((norte - sul) / PIXEL_M) + 2 * FOLGA
    return Window(coluna, linha, largura, altura)


def media_e_desvio(imagem: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Média e desvio em janelas de 5 x 5 pixels, como no passo 1.

    Uma janela com pixel vazio fica vazia. Sem separar os vazios antes, o filtro espalharia cada um
    deles pelo resto da linha.
    """
    vazio = np.isnan(imagem)
    imagem = np.where(vazio, 0, imagem).astype("float64")
    media = uniform_filter(imagem, 5)
    quadrado = uniform_filter(imagem**2, 5)
    desvio = np.sqrt(np.maximum(quadrado - media**2, 0))
    perto = maximum_filter(vazio, 5)
    return np.where(perto, np.nan, media), np.where(perto, np.nan, desvio)


def medidas_do_mapa(cenas: dict, janela: Window) -> dict[str, np.ndarray]:
    datas = [data for grupo in EPOCAS.values() for data in grupo]
    tirar = dict(zip(cenas, em_paralelo(deslocamento, cenas.values()), strict=True))
    tarefas = [(data, banda) for data in datas for banda in ("scl", *BANDAS)]
    lidas = em_paralelo(lambda t: ler(cenas[t[0]], t[1], janela), tarefas)
    imagens = dict(zip(tarefas, lidas, strict=True))
    medidas = {}
    for epoca, grupo in EPOCAS.items():
        scl = np.stack([imagens[data, "scl"] for data in grupo])
        tira = [tirar[data] for data in grupo]
        bandas = {
            b: mediana_da_epoca(np.stack([imagens[data, b] for data in grupo]), scl, tira)
            for b in BANDAS
        }
        contas = indices(bandas)
        for nome, valor in (bandas | contas).items():
            medidas[f"{nome}_{epoca}"] = valor
        medidas[f"ndvi_media_{epoca}"], medidas[f"ndvi_desvio_{epoca}"] = media_e_desvio(
            contas["ndvi"]
        )
    return medidas


def classificar(medidas: dict[str, np.ndarray]) -> np.ndarray:
    """Número da classe em cada pixel, de 1 em diante. Zero é pixel sem dado."""
    amostras, nomes = carregar()
    modelo = novo_modelo().fit(amostras[nomes], amostras["classe"])
    formato = next(iter(medidas.values())).shape
    tabela = pd.DataFrame({nome: medidas[nome].ravel() for nome in nomes})
    validos = tabela.notna().all(axis=1).to_numpy()
    mapa = np.zeros(len(tabela), dtype="uint8")
    numero = {nome: i for i, nome in enumerate(NOMES, 1)}
    mapa[validos] = [numero[c] for c in modelo.predict(tabela[validos])]
    return mapa.reshape(formato)


def em_poligonos(mapa: np.ndarray, transform: Affine, crs) -> gpd.GeoDataFrame:
    """Um polígono por mancha. Pixel sem dado não vira polígono."""
    linhas = [
        {"classe": NOMES[int(valor) - 1], "geometry": shape(forma)}
        for forma, valor in shapes(mapa, mask=mapa > 0, transform=transform)
    ]
    return gpd.GeoDataFrame(linhas, crs=crs)


def main() -> None:
    cenas = buscar_cenas(QUADRO)
    cena = next(iter(cenas.values()))
    crs = cena["properties"]["proj:epsg"]
    area = limite().to_crs(crs)
    quadro = Affine(*cena["assets"]["swir16"]["proj:transform"][:6])
    janela = janela_do_municipio(area, quadro)
    transform = quadro * Affine.translation(janela.col_off, janela.row_off)

    medidas = medidas_do_mapa(cenas, janela)
    bruto = classificar(medidas)
    limpo = sieve(bruto, MENOR_MANCHA)  # manchas pequenas passam para a vizinha maior
    fora = geometry_mask(area.geometry, bruto.shape, transform, all_touched=True)
    dentro = geometry_mask(area.geometry, bruto.shape, transform, invert=True)
    BAIXADOS.mkdir(exist_ok=True)
    np.savez_compressed(
        BAIXADOS / "mapa.npz",
        bruto=bruto,
        limpo=limpo,
        dentro=dentro,
        transform=list(transform)[:6],
        cor=np.stack([medidas[f"{b}_mai_jul"] for b in ("red", "green", "blue")]),
    )

    poligonos = em_poligonos(np.where(fora, 0, limpo).astype("uint8"), transform, crs)
    tema = RESULTADOS / "rio_claro_uso_2022.geojson"
    # Um ponto em cada canto de pixel. Sem isso, vizinhos se sobrepõem um pouco ao virar graus.
    poligonos.geometry = poligonos.geometry.segmentize(PIXEL_M)
    poligonos.to_crs(4326).to_file(tema, driver="GeoJSON", COORDINATE_PRECISION=8)
    print(len(poligonos), "polígonos,", round(tema.stat().st_size / 1e6, 1), "MB")

    # O programa escolhe a projeção. A da imagem é a zona vizinha e aumentaria a área em 0,2%.
    pedido = AnalysisRequest(DADOS / "rio_claro.geojson", tema, "classe")
    resultado = run_analysis(pedido)
    pasta = RESULTADOS / "geoanalyzer"
    pasta.mkdir(exist_ok=True)
    for antigo in pasta.glob("geoanalyzer_*"):  # só os que este passo gravou antes
        antigo.unlink()
    print(export_results(resultado, pasta))

    # Conferência: a mesma conta feita direto nos pixels, antes e depois da limpeza.
    hectares = PIXEL_M**2 / 10_000
    conta = pd.DataFrame(
        {
            nome: np.bincount(m[dentro], minlength=len(NOMES) + 1) * hectares
            for nome, m in (("bruto_ha", bruto), ("limpo_ha", limpo))
        },
        index=["sem dado", *NOMES],
    )
    conta.to_csv(RESULTADOS / "conferencia_pixels.csv", index_label="classe")
    print(conta)


if __name__ == "__main__":
    main()
