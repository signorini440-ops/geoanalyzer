"""Treina o classificador e mede o acerto em lugares que ele não viu.

Lê dados/amostras.csv e grava a matriz de confusão, a tabela por classe e o resumo.
"""

import json

import numpy as np
import pandas as pd
from comum import DADOS, EPOCAS, NOMES, RESULTADOS
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

SEMENTE = 42
PARTES = 5
BLOCO_GRAUS = 0.25  # cerca de 25 km: pontos do mesmo bloco ficam sempre juntos


def carregar() -> tuple[pd.DataFrame, list[str]]:
    amostras = pd.read_csv(DADOS / "amostras.csv")
    medidas = [c for c in amostras.columns if c.endswith(tuple(EPOCAS))]
    completas = amostras.dropna(subset=medidas).reset_index(drop=True)
    return completas, medidas


def blocos(amostras: pd.DataFrame) -> np.ndarray:
    """Número do quadrado de 0,25 grau em que cada ponto cai."""
    coluna = np.floor(amostras["lon"] / BLOCO_GRAUS).astype(int)
    linha = np.floor(amostras["lat"] / BLOCO_GRAUS).astype(int)
    return pd.factorize(pd.MultiIndex.from_arrays([linha, coluna]))[0]


def novo_modelo() -> RandomForestClassifier:
    """Os números foram fixados antes de olhar o acerto e não foram ajustados depois."""
    return RandomForestClassifier(
        n_estimators=500,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        random_state=SEMENTE,
        n_jobs=-1,
    )


def prever_fora(x: pd.DataFrame, y: pd.Series, divisao) -> np.ndarray:
    """Para cada parte, treina com as outras e prevê só a parte que ficou de fora."""
    previsto = np.empty(len(y), dtype=object)
    for treino, teste in divisao:
        modelo = novo_modelo().fit(x.iloc[treino], y.iloc[treino])
        previsto[teste] = modelo.predict(x.iloc[teste])
    return previsto.astype(str)


def intervalo(certo: np.ndarray, grupo: np.ndarray, vezes: int = 5000) -> list[float]:
    """Faixa de 95% da acurácia, sorteando blocos inteiros com reposição."""
    acertos = np.bincount(grupo, certo)
    totais = np.bincount(grupo)
    sorteio = np.random.default_rng(SEMENTE).integers(0, len(totais), (vezes, len(totais)))
    valores = acertos[sorteio].sum(axis=1) / totais[sorteio].sum(axis=1)
    return [float(v) for v in np.percentile(valores, [2.5, 97.5])]


def tabela_por_classe(matriz: np.ndarray) -> pd.DataFrame:
    """Linhas da matriz = classe de referência. Colunas = classe do modelo."""
    certo, pontos, previstos = np.diag(matriz), matriz.sum(axis=1), matriz.sum(axis=0)
    with np.errstate(all="ignore"):
        tabela = pd.DataFrame(
            {
                "classe": NOMES,
                "pontos": pontos,
                "encontrou_%": 100 * certo / pontos,
                "acertou_quando_disse_%": 100 * certo / previstos,
                "f1": 2 * certo / (pontos + previstos),
                "iou": certo / (pontos + previstos - certo),
            }
        )
    return tabela


def avaliar(y, previsto) -> dict:
    return {
        "pontos": len(y),
        "acuracia": accuracy_score(y, previsto),
        "f1_medio": f1_score(y, previsto, labels=NOMES, average="macro", zero_division=0),
    }


def main() -> None:
    amostras, medidas = carregar()
    x, y, grupo = amostras[medidas], amostras["classe"], blocos(amostras)

    por_bloco = StratifiedGroupKFold(PARTES, shuffle=True, random_state=SEMENTE)
    partes = list(por_bloco.split(x, y, grupo))
    for treino, teste in partes:
        assert not set(grupo[treino]) & set(grupo[teste])
    previsto = prever_fora(x, y, partes)
    sorteado = StratifiedKFold(PARTES, shuffle=True, random_state=SEMENTE).split(x, y)
    certo = (previsto == y).to_numpy()

    maior = y.value_counts().index[0]
    unanime = (amostras["concordancia"] == 3) & (amostras["borda"] == 0)
    resumo = {
        "blocos": int(grupo.max() + 1),
        "medidas_por_ponto": len(medidas),
        "principal": avaliar(y, previsto) | {"faixa_95": intervalo(certo, grupo)},
        "com_peso_da_amostra": float(np.average(certo, weights=amostras["peso"])),
        "so_pontos_sem_duvida": avaliar(y[unanime], previsto[unanime]),
        "comparacao_sorteio_simples": avaliar(y, prever_fora(x, y, sorteado)),
        "comparacao_dizer_sempre": {"classe": maior} | avaliar(y, np.full(len(y), maior)),
    }
    matriz = confusion_matrix(y, previsto, labels=NOMES)
    RESULTADOS.mkdir(exist_ok=True)
    pd.DataFrame(matriz, index=NOMES, columns=NOMES).to_csv(
        RESULTADOS / "matriz_confusao.csv", index_label="referencia"
    )
    por_classe = tabela_por_classe(matriz)
    por_classe.to_csv(RESULTADOS / "acerto_por_classe.csv", index=False, float_format="%.3f")
    amostras[["id", "lon", "lat", "classe", "concordancia", "borda"]].assign(
        previsto=previsto, bloco=grupo
    ).to_csv(RESULTADOS / "previsoes.csv", index=False)
    texto = json.dumps(resumo, indent=1, ensure_ascii=False)
    (RESULTADOS / "acerto.json").write_text(texto, encoding="utf-8")
    print(texto, matriz, por_classe.round(2).to_string(), sep="\n")


if __name__ == "__main__":
    main()
