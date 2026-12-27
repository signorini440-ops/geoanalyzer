"""Desenha as áreas de teste. São sintéticas: nenhuma é um lugar real.

As formas são desenhadas em metros, em SIRGAS 2000 / UTM 23S (EPSG:31983), e gravadas em
graus (WGS84), que é a convenção do GeoJSON. A posição no mapa não significa nada.

Uso, na raiz do projeto:  python tests/fixtures/gerar.py
"""

import json
from pathlib import Path

from pyproj import Transformer
from shapely import transform
from shapely.geometry import MultiPoint, Point, Polygon, box, mapping
from shapely.geometry.base import BaseGeometry

PASTA = Path(__file__).parent / "sinteticas"
CRS_DESENHO = 31983
ORIGEM_X, ORIGEM_Y = 333_000, 7_394_000
# 10 casas em graus equivalem a cerca de 0,01 mm. Com 6 casas, a área de 100 ha já muda ~25 m².
CASAS_DECIMAIS = 10
MAIOR_LADO = 50  # metros

Feicao = tuple[dict, BaseGeometry]


def retangulo(x_min: float, x_max: float, y_min: float = 0, y_max: float = 1000) -> Polygon:
    """Retângulo em metros, medido a partir da origem do desenho."""
    return box(ORIGEM_X + x_min, ORIGEM_Y + y_min, ORIGEM_X + x_max, ORIGEM_Y + y_max)


def classe(nome: str | None, geometria: BaseGeometry) -> Feicao:
    return {"classe": nome}, geometria


# Laço ("gravata borboleta"): a borda cruza a si mesma, então a geometria é inválida.
LACO = Polygon(
    [
        (ORIGEM_X, ORIGEM_Y),
        (ORIGEM_X + 1000, ORIGEM_Y + 1000),
        (ORIGEM_X + 1000, ORIGEM_Y),
        (ORIGEM_X, ORIGEM_Y + 1000),
    ]
)

FIXTURES: dict[str, list[Feicao]] = {
    "aoi_quadrada": [({}, retangulo(0, 1000))],
    "aoi_sobreposta": [({}, retangulo(0, 1000)), ({}, retangulo(500, 1500))],
    "aoi_vazia": [],
    "aoi_invalida": [({}, LACO)],
    "aoi_pontos": [({}, MultiPoint([Point(ORIGEM_X, ORIGEM_Y), Point(ORIGEM_X + 9, ORIGEM_Y)]))],
    "tema_disjunto": [
        classe("vegetacao", retangulo(0, 400)),
        classe("agropecuaria", retangulo(400, 900)),
    ],
    "tema_sobreposto": [
        classe("vegetacao", retangulo(0, 500)),
        classe("agropecuaria", retangulo(400, 900)),
    ],
    "tema_classe_nula": [
        classe("vegetacao", retangulo(0, 400)),
        classe(None, retangulo(400, 900)),
    ],
    "tema_externo": [classe("vegetacao", retangulo(2000, 2400))],
    "tema_toque_borda": [classe("vegetacao", retangulo(1000, 1400))],
}
# Coordenadas em metros gravadas sem declarar o CRS: o arquivo está errado de propósito.
FIXTURES_SEM_CRS: dict[str, list[Feicao]] = {
    "aoi_metros_sem_crs": [({}, retangulo(0, 1000))],
}


def arredondar(coordenadas):
    if isinstance(coordenadas, (list, tuple)):
        return [arredondar(c) for c in coordenadas]
    return round(coordenadas, CASAS_DECIMAIS)


def para_geojson(feicoes: list[Feicao], em_graus: bool = True) -> dict:
    """Monta o FeatureCollection; `em_graus=False` mantém as coordenadas em metros."""
    para_wgs84 = Transformer.from_crs(CRS_DESENHO, 4326, always_xy=True).transform
    saida = []
    for propriedades, geometria in feicoes:
        if em_graus:
            # Sem pontos no meio, um lado reto em metros deixaria de ser reto em graus.
            # O segmentize conserta polígono inválido sem avisar, e o laço precisa do defeito.
            if geometria.is_valid:
                geometria = geometria.segmentize(MAIOR_LADO)
            geometria = transform(geometria, para_wgs84, interleaved=False)
        geo = mapping(geometria)
        saida.append(
            {
                "type": "Feature",
                "properties": {"origem": "sintetica", **propriedades},
                "geometry": {
                    "type": geo["type"],
                    "coordinates": arredondar(geo["coordinates"]),
                },
            }
        )
    return {"type": "FeatureCollection", "features": saida}


def todas() -> dict[str, dict]:
    return {nome: para_geojson(f) for nome, f in FIXTURES.items()} | {
        nome: para_geojson(f, em_graus=False) for nome, f in FIXTURES_SEM_CRS.items()
    }


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    for nome, conteudo in todas().items():
        texto = json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n"
        (PASTA / f"{nome}.geojson").write_text(texto, encoding="utf-8")
        print(f"{nome}.geojson")


if __name__ == "__main__":
    main()
