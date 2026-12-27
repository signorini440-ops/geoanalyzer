"""O que os passos do estudo têm em comum: lugar, datas, classes e como ler as imagens."""

import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

AQUI = Path(__file__).parent
DADOS = AQUI / "dados"
RESULTADOS = AQUI / "resultados"
BAIXADOS = AQUI / "baixados"  # arquivos grandes, fora do Git

CATALOGO = "https://earth-search.aws.element84.com/v1/search"
# Quadros do Sentinel-2 no interior de São Paulo. Cada um tem cerca de 110 km de lado.
QUADROS = ("22KGU", "22KGV", "22KGA", "22KGB", "22KHV", "22KHA", "22KHB")
# Quatro épocas de 2022. Cana, lavoura e pasto mudam ao longo do ano; mata e eucalipto, menos.
EPOCAS = {
    "fev_abr": ("2022-02-23", "2022-04-04", "2022-04-24"),
    "mai_jul": ("2022-05-29", "2022-06-23", "2022-07-03"),
    "ago_set": ("2022-08-02", "2022-08-27", "2022-09-01"),
    "out_nov": ("2022-10-26", "2022-11-10"),
}
BANDAS = ("blue", "green", "red", "nir", "swir16", "swir22")
# Classes da máscara SCL que não servem: vazio, defeito, sombra de nuvem, nuvens, cirro e neve.
SCL_RUIM = (0, 1, 3, 8, 9, 10, 11)
PIXEL_M = 20
LADO = 5490  # pixels de 20 m em um quadro

# Código da legenda do MapBiomas -> classe do estudo.
CLASSES = {
    "Floresta": (3, 4),
    "Silvicultura": (9,),
    "Pastagem e campo": (15, 11, 12),
    "Cana": (20,),
    "Outras lavouras": (19, 36),
    "Área urbana ou solo exposto": (24, 25, 29, 30),
    "Água": (33,),
}
NOMES = tuple(CLASSES)
GDAL = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": 5}


def buscar_cenas(quadro: str) -> dict[str, dict]:
    """Cenas do quadro nas datas escolhidas, com a data como chave."""
    datas = [data for grupo in EPOCAS.values() for data in grupo]
    pedido = {
        "collections": ["sentinel-2-l2a"],
        "datetime": f"{min(datas)}T00:00:00Z/{max(datas)}T23:59:59Z",
        "query": {"grid:code": {"eq": f"MGRS-{quadro}"}},
        "limit": 250,
    }
    requisicao = urllib.request.Request(
        CATALOGO, json.dumps(pedido).encode(), {"content-type": "application/json"}
    )
    with urllib.request.urlopen(requisicao, timeout=60) as resposta:
        itens = json.load(resposta)["features"]
    cenas: dict[str, dict] = {}
    # Se uma data tiver duas versões, vale sempre a de maior número.
    for item in sorted(itens, key=lambda item: item["id"]):
        p = item["properties"]
        data = p["datetime"][:10]
        if data not in datas or p["s2:nodata_pixel_percentage"] > 5:
            continue
        cenas[data] = item
    faltam = sorted(set(datas) - set(cenas))
    if faltam:
        raise RuntimeError(f"{quadro}: sem cena em {faltam}")
    return cenas


def ler(cena: dict, banda: str, janela: Window | None = None) -> np.ndarray:
    """Lê uma banda em pixels de 20 m. Sem janela, lê o quadro inteiro."""
    janela = janela or Window(0, 0, LADO, LADO)
    with rasterio.Env(**GDAL), rasterio.open(cena["assets"][banda]["href"]) as imagem:
        fator = round(PIXEL_M / imagem.res[0])  # bandas de 10 m são lidas na versão de 20 m
        origem = Window(*(v * fator for v in janela.flatten()))
        return imagem.read(1, window=origem, out_shape=(int(janela.height), int(janela.width)))


def deslocamento(cena: dict) -> int:
    """Quanto tirar dos números da cena: 1000 ou 0.

    Desde 2022 a ESA soma 1000 aos números do Sentinel-2. O catálogo costuma tirar esses 1000,
    mas não em todas as cenas, e o aviso que ele publica está errado em pelo menos uma. Por isso
    a decisão vem da imagem: o pixel mais escuro no azul fica perto de 0,02 de refletância
    (número 200), e perto de 1200 quando os 1000 ainda estão lá.
    """
    azul = ler(cena, "blue")
    escuro = np.percentile(azul[azul > 0], 0.1)
    if 600 < escuro < 900:
        raise RuntimeError(f"{cena['id']}: não dá para saber se falta tirar os 1000 ({escuro}).")
    return 1000 if escuro >= 900 else 0


def mediana_da_epoca(pilha: np.ndarray, scl: np.ndarray, tirar: np.ndarray) -> np.ndarray:
    """Mediana das datas sem nuvem, em refletância de 0 a 1. O primeiro eixo é a data.

    `tirar` tem o deslocamento de cada data.
    """
    ruim = np.isin(scl, SCL_RUIM) | (pilha == 0)
    tirar = np.asarray(tirar, dtype="float32").reshape(-1, *[1] * (pilha.ndim - 1))
    valores = np.where(ruim, np.nan, (pilha - tirar) / 10_000).astype("float32")
    valores = np.clip(valores, 0.0001, None)  # nan continua nan
    vazio = np.isnan(valores).all(axis=0)
    with np.errstate(all="ignore"):
        valores[:, vazio] = 0
        mediana = np.nanmedian(valores, axis=0)
    mediana[vazio] = np.nan
    return mediana


def em_paralelo(funcao, tarefas, vagas: int = 12) -> list:
    with ThreadPoolExecutor(vagas) as executor:
        return list(executor.map(funcao, tarefas))


def indices(b: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Contas entre bandas que realçam planta, água e solo."""

    def diferenca(x, y):
        with np.errstate(all="ignore"):
            return (x - y) / (x + y)

    return {
        "ndvi": diferenca(b["nir"], b["red"]),
        "ndwi": diferenca(b["green"], b["nir"]),
        "ndbi": diferenca(b["swir16"], b["nir"]),
    }
