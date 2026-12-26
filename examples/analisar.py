"""Calcula quanto cada classe da camada ocupa dentro da área.

python examples/analisar.py area.geojson camada.geojson classe
"""

import sys
from pathlib import Path

from geoanalyzer.exceptions import GeoAnalyzerError
from geoanalyzer.models import AnalysisRequest, AnalysisResult
from geoanalyzer.services.analysis import run_analysis


def numero(valor: float, casas: int = 2) -> str:
    """1234.5 vira 1.234,50."""
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def mostrar(r: AnalysisResult) -> None:
    def linha(nome: str, area_m2: float) -> None:
        percentual = 100 * area_m2 / r.aoi_area_m2
        print(f"{nome:<24}{numero(area_m2 / 10_000):>14}{numero(percentual):>10}")

    print(f"{'':<24}{'hectares':>14}{'%':>10}")
    for item in r.rows:
        linha(item.label, item.area_m2)
    print("-" * 48)
    linha("Coberto", r.covered_area_m2)
    linha("Sem dados", r.uncovered_area_m2)
    linha("Área total", r.aoi_area_m2)
    print(f"\nCRS do cálculo: {r.calc_crs}. {r.calc_crs_reason}")
    for aviso in r.warnings:
        print(f"Aviso: {aviso}")


def main(argumentos: list[str]) -> int:
    if len(argumentos) != 3:
        print(__doc__)
        return 2
    area, camada, campo = argumentos
    try:
        mostrar(run_analysis(AnalysisRequest(Path(area), Path(camada), campo)))
    except GeoAnalyzerError as erro:
        print(f"Não deu para calcular: {erro}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
