"""Desenha o exemplo que aparece na tela: uma área e um mapa de uso do solo INVENTADOS.

O desenho imita um mapa de verdade, com rio, manchas de uso e um pedaço sem dados. A posição não
significa nada. O sorteio é fixo, então rodar de novo gera os mesmos arquivos.

Uso, na raiz do projeto:  python examples/gerar_exemplo.py
"""

import json
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, box, mapping

PASTA = Path(__file__).parent / "dados"
X, Y, LADO = 330_000, 7_390_000, 6_000
GRAUS = Transformer.from_crs(31983, 4326, always_xy=True).transform


def desenhar() -> tuple[Polygon, list[tuple[str | None, shapely.Geometry]]]:
    sorteio = np.random.default_rng(7)
    moldura = box(X, Y, X + LADO, Y + LADO)

    # A área: um círculo com o raio variando em ondas
    angulo = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    raio = 2300 + 250 * np.sin(3 * angulo) + 150 * np.cos(5 * angulo + 1)
    centro = X + LADO / 2, Y + LADO / 2
    area = Polygon(
        np.column_stack([centro[0] + raio * np.cos(angulo), centro[1] + raio * np.sin(angulo)])
    )

    # O rio: uma curva que atravessa a moldura, com 120 m de largura
    x = np.linspace(X, X + LADO, 80)
    curva = Y + 2700 + 450 * np.sin((x - X) / 900) + (x - X) * 0.08
    rio = LineString(np.column_stack([x, curva])).buffer(60).intersection(moldura)

    # O resto: pedaços irregulares, com a classe escolhida pelo lugar
    pontos = shapely.points(sorteio.uniform([X, Y], [X + LADO, Y + LADO], (900, 2)))
    pedacos = shapely.get_parts(shapely.voronoi_polygons(shapely.multipoints(pontos)))
    grupos: dict[str | None, list[shapely.Geometry]] = {}
    for pedaco in pedacos:
        cx, cy = (pedaco.centroid.x - X) / LADO, (pedaco.centroid.y - Y) / LADO
        grupos.setdefault(classe(cx, cy, rio.distance(pedaco)), []).append(pedaco)

    uso = [("Água", rio)]
    for nome, partes in grupos.items():
        if nome != "vazio":
            forma = shapely.union_all(partes).intersection(moldura).difference(rio)
            uso += [(nome, p) for p in shapely.get_parts(forma) if p.area > 1]
    return area, uso


def classe(x: float, y: float, distancia_do_rio: float) -> str | None:
    if x > 0.68 and y > 0.66:
        return "vazio"  # canto sem dados
    if distancia_do_rio < 150 or np.sin(9 * x + 1) * np.cos(8 * y) > 0.45:
        return "Vegetação nativa"
    if (x - 0.35) ** 2 + (y - 0.72) ** 2 < 0.012:
        return "Área urbana"
    if (x - 0.62) ** 2 + (y - 0.25) ** 2 < 0.002:
        return None  # tem polígono, mas ninguém disse o que é
    return "Agricultura" if x + 0.4 * np.sin(6 * y) > 0.55 else "Pastagem"


def gravar(nome: str, feicoes: list[tuple[dict, shapely.Geometry]]) -> None:
    itens = []
    for propriedades, forma in feicoes:
        em_graus = shapely.transform(forma, GRAUS, interleaved=False)
        geometria = json.loads(
            json.dumps(mapping(em_graus)), parse_float=lambda v: round(float(v), 9)
        )
        itens.append({"type": "Feature", "properties": propriedades, "geometry": geometria})
    texto = json.dumps({"type": "FeatureCollection", "features": itens}, ensure_ascii=False)
    (PASTA / nome).write_text(texto + "\n", encoding="utf-8")


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    area, uso = desenhar()
    gravar("area_exemplo.geojson", [({"origem": "sintetica"}, area)])
    gravar("uso_exemplo.geojson", [({"origem": "sintetica", "uso": n}, g) for n, g in uso])


if __name__ == "__main__":
    main()
