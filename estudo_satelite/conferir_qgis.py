"""Refaz as áreas de Rio Claro com o QGIS e compara com a tabela do GeoAnalyzer.

Roda com o Python que vem com o QGIS, depois do passo 3. No Linux:
QT_QPA_PLATFORM=offscreen python3 estudo_satelite/conferir_qgis.py
"""

import csv
import sys
from pathlib import Path

from qgis.core import QgsApplication, QgsCoordinateReferenceSystem, QgsVectorLayer

AQUI = Path(__file__).parent
QgsApplication.setPrefixPath("/usr", True)
programa = QgsApplication([], False)
programa.initQgis()
sys.path.append("/usr/share/qgis/python/plugins")

import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()
UTM = QgsCoordinateReferenceSystem("EPSG:32722")


def rodar(ferramenta: str, **opcoes):
    return processing.run(f"native:{ferramenta}", opcoes | {"OUTPUT": "memory:"})["OUTPUT"]


def abrir_em_metros(caminho: Path):
    camada = QgsVectorLayer(str(caminho), caminho.stem, "ogr")
    return rodar("fixgeometries", INPUT=rodar("reprojectlayer", INPUT=camada, TARGET_CRS=UTM))


def main() -> None:
    area = abrir_em_metros(AQUI / "dados/rio_claro.geojson")
    tema = abrir_em_metros(AQUI / "resultados/rio_claro_uso_2022.geojson")
    recorte = rodar("clip", INPUT=tema, OVERLAY=area)
    classes = rodar("dissolve", INPUT=recorte, FIELD=["classe"])
    qgis = {f["classe"]: f.geometry().area() / 10_000 for f in classes.getFeatures()}

    tabela = next((AQUI / "resultados/geoanalyzer").glob("*_tabela.csv"))
    with tabela.open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = [x for x in csv.DictReader(arquivo, delimiter=";") if x["tipo"] == "classe"]
    print(f"{'classe':<30}{'QGIS (ha)':>14}{'GeoAnalyzer':>14}{'diferença':>12}")
    for linha in linhas:
        nosso, dele = float(linha["area_ha"].replace(",", ".")), qgis[linha["classe"]]
        print(f"{linha['classe']:<30}{dele:>14.3f}{nosso:>14.3f}{nosso - dele:>12.3f}")


if __name__ == "__main__":
    main()
