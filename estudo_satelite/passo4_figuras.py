"""Desenha as figuras do relatório a partir do que os passos 1 a 3 gravaram."""

import json

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from comum import BAIXADOS, DADOS, NOMES, PIXEL_M, RESULTADOS
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

CORES = {
    "Floresta": "#0b6e3f",
    "Silvicultura": "#b48ee6",
    "Pastagem e campo": "#e8c547",
    "Cana": "#e2703a",
    "Outras lavouras": "#7a3b12",
    "Área urbana ou solo exposto": "#d6457f",
    "Água": "#123a8c",
}
TINTA, APAGADO, FUNDO = "#222222", "#6b6b6b", "#e6e6e6"
FONTES = "Imagens: Copernicus Sentinel-2 (2022). Limite: IBGE. Desenho em UTM 22S (EPSG:32722)."
plt.rcParams.update({"font.size": 10, "text.color": TINTA, "axes.labelcolor": TINTA})


def numero(valor: float, casas: int = 0) -> str:
    return f"{valor:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def salvar(figura, nome: str) -> None:
    figura.savefig(RESULTADOS / nome, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(figura)


def realce(cor: np.ndarray) -> np.ndarray:
    """Clareia a imagem para o olho. Só muda a figura, nunca os dados."""
    imagem = np.moveaxis(cor, 0, -1)
    baixo, alto = np.nanpercentile(imagem, [1, 98.5], axis=(0, 1))
    return np.nan_to_num(np.clip((imagem - baixo) / (alto - baixo), 0, 1)) ** 0.8


def escala(eixo, km: int = 5) -> None:
    largura = km * 1000 / PIXEL_M
    x, y = 25, eixo.get_ylim()[0] - 25
    eixo.plot([x, x + largura], [y, y], color=TINTA, lw=3, solid_capstyle="butt")
    eixo.text(x + largura / 2, y - 14, f"{km} km", ha="center", va="bottom")


def mapas(tabela: pd.Series) -> None:
    dados = np.load(BAIXADOS / "mapa.npz")
    dentro, mapa = dados["dentro"], dados["limpo"]
    paleta = ListedColormap(list(CORES.values()))
    figura, eixos = plt.subplots(1, 2, figsize=(12, 6.6))
    foto = np.where(dentro[..., None], realce(dados["cor"]), 1)
    eixos[0].imshow(foto)
    eixos[0].set_title("O que o satélite viu (maio a julho de 2022)", loc="left")
    classes = np.ma.masked_where(~dentro | (mapa == 0), mapa)
    eixos[1].imshow(classes, cmap=paleta, vmin=0.5, vmax=7.5, interpolation="nearest")
    eixos[1].set_title("O que o modelo entendeu", loc="left")
    for eixo in eixos:
        eixo.set_axis_off()
    escala(eixos[0])
    legenda = [Patch(color=CORES[n], label=f"{n}: {numero(tabela[n])} ha") for n in NOMES]
    figura.legend(
        handles=legenda, loc="lower center", bbox_to_anchor=(0.5, 0.04), ncols=4, frameon=False
    )
    figura.suptitle("Uso do solo em Rio Claro (SP), 2022", x=0.13, ha="left", fontsize=15)
    figura.subplots_adjust(bottom=0.15, wspace=0.03)
    figura.text(0.13, 0.01, FONTES + " Norte para cima.", color=APAGADO, fontsize=8)
    salvar(figura, "mapa_rio_claro.png")

    # Uma classe por quadro: a leitura não depende de separar sete cores.
    figura, eixos = plt.subplots(2, 4, figsize=(12, 7))
    for eixo in eixos.flat:
        eixo.set_axis_off()
    for i, (nome, eixo) in enumerate(zip(NOMES, eixos.flat, strict=False), 1):
        camada = np.ma.masked_where(~dentro, (mapa == i).astype(int))
        eixo.imshow(camada, cmap=ListedColormap([FUNDO, CORES[nome]]), interpolation="nearest")
        eixo.set_title(f"{nome}\n{numero(tabela[nome])} ha", fontsize=10, loc="left")
    figura.suptitle("Onde está cada classe em Rio Claro", x=0.13, ha="left", fontsize=15)
    figura.text(0.13, 0.05, FONTES, color=APAGADO, fontsize=8)
    salvar(figura, "classes_separadas.png")


def matriz_de_confusao() -> None:
    matriz = pd.read_csv(RESULTADOS / "matriz_confusao.csv", index_col=0)
    parte = matriz.div(matriz.sum(axis=1), axis=0)
    figura, eixo = plt.subplots(figsize=(8.2, 6.4))
    eixo.imshow(parte, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(matriz)):
        for j in range(len(matriz)):
            cor = "white" if parte.iloc[i, j] > 0.55 else TINTA
            eixo.text(j, i, matriz.iloc[i, j], ha="center", va="center", color=cor)
    curtos = [n.replace(" ou ", "\nou ").replace(" e ", "\ne ") for n in matriz]
    eixo.set_xticks(range(len(matriz)), curtos, rotation=35, ha="right")
    totais = matriz.sum(axis=1)
    eixo.set_yticks(range(len(matriz)), [f"{n} ({totais[n]})" for n in matriz])
    eixo.set_xlabel("O que o modelo disse")
    eixo.set_ylabel("O que os analistas viram (total de pontos)")
    eixo.set_title(
        "Lavoura se confunde com cana e pasto\nCor: parte dos pontos da linha", loc="left"
    )
    eixo.spines[:].set_visible(False)
    eixo.tick_params(length=0)
    salvar(figura, "matriz_confusao.png")


def onde_errou() -> None:
    pontos = pd.read_csv(RESULTADOS / "previsoes.csv")
    acerto = json.loads((RESULTADOS / "acerto.json").read_text(encoding="utf-8"))["principal"]
    limite = gpd.read_file(DADOS / "rio_claro.geojson").to_crs(32722)
    pontos = gpd.GeoDataFrame(
        pontos, geometry=gpd.points_from_xy(pontos.lon, pontos.lat), crs=4326
    ).to_crs(32722)
    certo = pontos["classe"] == pontos["previsto"]
    figura, eixo = plt.subplots(figsize=(8, 6.6))
    pontos[certo].plot(ax=eixo, color="#2a78d6", markersize=16, label=f"Acertou ({certo.sum()})")
    pontos[~certo].plot(
        ax=eixo, color="#c2410c", marker="x", markersize=26, label=f"Errou ({(~certo).sum()})"
    )
    limite.boundary.plot(ax=eixo, color=TINTA, lw=1.5, label="Rio Claro")
    oeste, sul = pontos.total_bounds[:2]
    eixo.plot([oeste, oeste + 50_000], [sul - 12_000] * 2, color=TINTA, lw=3)
    eixo.text(oeste + 56_000, sul - 12_000, "50 km", va="center")
    eixo.set_axis_off()
    eixo.legend(loc="upper center", bbox_to_anchor=(0.5, 0), ncols=3, frameon=False)
    titulo = f"O modelo acertou {numero(100 * acerto['acuracia'])}% dos pontos que não tinha visto"
    figura.suptitle(titulo, y=0.94)
    figura.text(0.13, 0.02, "Pontos: MapBiomas (CC BY 4.0). " + FONTES, color=APAGADO, fontsize=7)
    salvar(figura, "onde_errou.png")


def main() -> None:
    arquivo = max(
        (RESULTADOS / "geoanalyzer").glob("*_tabela.csv"), key=lambda p: p.stat().st_mtime
    )
    tabela = pd.read_csv(arquivo, sep=";", decimal=",", encoding="utf-8-sig")
    mapas(tabela[tabela["tipo"] == "classe"].set_index("classe")["area_ha"])
    matriz_de_confusao()
    onde_errou()


if __name__ == "__main__":
    main()
