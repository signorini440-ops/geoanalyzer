"""Junta cada ponto conferido do MapBiomas com o que o Sentinel-2 viu naquele lugar.

Baixa os pontos (7 MB) e lê as bandas direto da internet. Grava dados/amostras.csv.
"""

import json
import urllib.request
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
from comum import (
    BAIXADOS,
    BANDAS,
    CLASSES,
    DADOS,
    EPOCAS,
    LADO,
    PIXEL_M,
    QUADROS,
    buscar_cenas,
    deslocamento,
    em_paralelo,
    indices,
    ler,
    mediana_da_epoca,
)

PONTOS = (
    "https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/10/"
    "mapbiomas_85k_points_validation.zip"
)
RAIO = 2  # a janela em volta do ponto tem 5 x 5 pixels
COLUNAS = {
    "TARGETID": "id",
    "CLASS_2022": "codigo",
    "COUNT_2022": "concordancia",
    "BORDA_2022": "borda",
    "PESO_AMOS": "peso",
}


def baixar_pontos() -> gpd.GeoDataFrame:
    BAIXADOS.mkdir(exist_ok=True)
    arquivo = BAIXADOS / "pontos.zip"
    if not arquivo.exists():
        pedido = urllib.request.Request(PONTOS, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(pedido, timeout=120) as resposta:
            arquivo.write_bytes(resposta.read())
        with zipfile.ZipFile(arquivo) as pacote:
            pacote.extractall(BAIXADOS / "pontos")
    shp = next((BAIXADOS / "pontos").glob("*.shp"))
    pontos = gpd.read_file(shp, columns=list(COLUNAS)).rename(columns=COLUNAS)
    # As colunas LON e LAT do arquivo estão trocadas, então a posição vem da geometria.
    pontos["lon"], pontos["lat"] = pontos.geometry.x, pontos.geometry.y
    pontos["codigo"] = pontos["codigo"].astype(int)
    return pontos


def janelas(imagem: np.ndarray, linhas, colunas) -> np.ndarray:
    passo = np.arange(-RAIO, RAIO + 1)
    return imagem[linhas[:, None, None] + passo[:, None], colunas[:, None, None] + passo]


def pontos_no_quadro(pontos: gpd.GeoDataFrame, cena: dict):
    """Linha e coluna de cada ponto que cai no quadro, longe o bastante da borda."""
    escala, _, oeste, _, _, norte = cena["assets"]["swir16"]["proj:transform"][:6]
    assert escala == PIXEL_M
    em_metros = pontos.to_crs(cena["properties"]["proj:epsg"]).geometry
    colunas = np.floor((em_metros.x.to_numpy() - oeste) / PIXEL_M).astype(int)
    linhas = np.floor((norte - em_metros.y.to_numpy()) / PIXEL_M).astype(int)
    dentro = np.all(
        [linhas >= RAIO, colunas >= RAIO, linhas < LADO - RAIO, colunas < LADO - RAIO], axis=0
    )
    return pontos[dentro], linhas[dentro], colunas[dentro]


def medir(pontos, linhas, colunas, cenas, tirar) -> pd.DataFrame:
    """Uma linha por ponto e uma coluna por medida."""
    datas = [data for grupo in EPOCAS.values() for data in grupo]
    tarefas = [(data, banda) for data in datas for banda in ("scl", *BANDAS)]
    lidas = em_paralelo(lambda t: janelas(ler(cenas[t[0]], t[1]), linhas, colunas), tarefas)
    recortes = dict(zip(tarefas, lidas, strict=True))

    medidas = {}
    for epoca, grupo in EPOCAS.items():
        scl = np.stack([recortes[data, "scl"] for data in grupo])
        tira = [tirar[data] for data in grupo]
        bandas = {
            b: mediana_da_epoca(np.stack([recortes[data, b] for data in grupo]), scl, tira)
            for b in BANDAS
        }
        contas = indices(bandas)
        for nome, valor in (bandas | contas).items():
            medidas[f"{nome}_{epoca}"] = valor[:, RAIO, RAIO]
        medidas[f"ndvi_media_{epoca}"] = contas["ndvi"].mean(axis=(1, 2))
        medidas[f"ndvi_desvio_{epoca}"] = contas["ndvi"].std(axis=(1, 2))
    return pd.DataFrame(medidas, index=pontos.index)


def main() -> None:
    pontos = baixar_pontos()
    classe = {codigo: nome for nome, codigos in CLASSES.items() for codigo in codigos}
    partes, cenas_usadas = [], []
    for quadro in QUADROS:
        cenas = buscar_cenas(quadro)
        tirar = dict(zip(cenas, em_paralelo(deslocamento, cenas.values()), strict=True))
        for data, cena in sorted(cenas.items()):
            p = cena["properties"]
            cenas_usadas.append(
                {
                    "quadro": quadro,
                    "data": data,
                    "id": cena["id"],
                    "nuvens_%": round(p["eo:cloud_cover"], 2),
                    "processamento": p["s2:processing_baseline"],
                    "nivel": p["s2:product_type"],
                    "tirado": tirar[data],
                    "catalogo_diz_que_ja_tirou": p["earthsearch:boa_offset_applied"],
                }
            )
        no_quadro, linhas, colunas = pontos_no_quadro(pontos, next(iter(cenas.values())))
        medidas = medir(no_quadro, linhas, colunas, cenas, tirar)
        partes.append(no_quadro.drop(columns="geometry").assign(quadro=quadro).join(medidas))
        pontos = pontos.drop(no_quadro.index)  # quadros vizinhos se sobrepõem
        print(quadro, len(no_quadro), "pontos", flush=True)

    amostras = pd.concat(partes)
    fora = sorted(set(amostras["codigo"]) - set(classe))
    if fora:
        raise RuntimeError(f"Códigos sem classe no estudo: {fora}")
    amostras.insert(1, "classe", amostras["codigo"].map(classe))
    DADOS.mkdir(exist_ok=True)
    amostras.sort_values("id").to_csv(DADOS / "amostras.csv", index=False, float_format="%.5g")
    texto = json.dumps(cenas_usadas, indent=1, ensure_ascii=False)
    (DADOS / "cenas.json").write_text(texto, encoding="utf-8")
    print(amostras["classe"].value_counts())
    print("com alguma medida vazia:", amostras.isna().any(axis=1).sum())


if __name__ == "__main__":
    main()
