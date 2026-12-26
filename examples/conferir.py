"""Confere uma área e, se quiser, uma camada temática. Ainda não calcula nada.

python examples/conferir.py area.geojson
python examples/conferir.py area.geojson camada.geojson classe
"""

import sys

from geoanalyzer.exceptions import GeoAnalyzerError
from geoanalyzer.geo.validate import validate_aoi, validate_theme
from geoanalyzer.io.vector import load_vector
from geoanalyzer.models import ValidatedLayer


def mostrar(titulo: str, camada: ValidatedLayer) -> None:
    print(f"{titulo}: pode usar")
    print(f"  feições: {camada.feature_count} ({', '.join(camada.geometry_types)})")
    print(f"  CRS: {camada.original_crs}")
    for aviso in camada.warnings:
        print(f"  aviso: {aviso}")


def main(argumentos: list[str]) -> int:
    if len(argumentos) not in (1, 3):
        print(__doc__)
        return 2
    try:
        mostrar("Área", validate_aoi(*load_vector(argumentos[0])))
        if len(argumentos) == 3:
            dados, avisos = load_vector(argumentos[1])
            mostrar("Camada", validate_theme(dados, argumentos[2], avisos))
    except GeoAnalyzerError as erro:
        print(f"Não dá para usar: {erro}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
