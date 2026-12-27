"""Grava o resultado em três arquivos: tabela (CSV), mapa (GeoJSON) e ficha do cálculo (JSON)."""

import csv
import io
import json
from collections.abc import Hashable
from pathlib import Path
from typing import Any

import geopandas as gpd
import shapely

from geoanalyzer.exceptions import ExportError
from geoanalyzer.geo.crs import WGS84
from geoanalyzer.geo.metrics import aggregate_by_class
from geoanalyzer.geo.vector import only_polygons
from geoanalyzer.models import AnalysisResult, Provenance

# Nove casas em graus são cerca de 0,1 mm no terreno. Com seis, 100 ha já mudam uns 25 m².
COORDINATE_DECIMALS = 9
# O mesmo 0,1 mm, para quando a conta ainda está em metros.
GRID_M = 1e-4
# Um lado reto em metros vira curva em graus, então lados longos ganham pontos no meio. Com 100 m
# entre eles, o contorno sai do lugar menos de 1 mm.
MAX_SEGMENT_M = 100
MAX_SHIFT_M = 1e-3
CSV_COLUMNS = ("tipo", "classe", "area_m2", "area_ha", "area_km2", "percentual_da_area", "feicoes")
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
LIMITATIONS = (
    "Os percentuais são sobre a área toda, e não só sobre a parte coberta.",
    "A área calculada não é mais precisa do que os dados usados.",
    "O resultado não substitui vistoria nem parecer ambiental ou jurídico.",
)


def export_results(result: AnalysisResult, folder: str | Path) -> list[Path]:
    """Grava os três arquivos na pasta e devolve os caminhos. Não sobrescreve nada."""
    contents = {
        "tabela": to_csv(result),
        "mapa": to_geojson(result),
        "ficha": to_metadata(result),
    }
    paths = []
    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
        for kind, content in contents.items():
            path = Path(folder) / file_name(result, kind)
            with path.open("xb") as file:  # "x" falha se o arquivo já existir
                file.write(content)
            paths.append(path)
    except OSError as error:
        raise ExportError(f"Não deu para gravar em {folder}: {error.strerror}.") from error
    return paths


def file_name(result: AnalysisResult, kind: str) -> str:
    """O começo do código da análise entra no nome, para os três arquivos não se separarem."""
    extension = {"tabela": "csv", "mapa": "geojson", "ficha": "json"}[kind]
    return f"geoanalyzer_{result.run_id[:8]}_{kind}.{extension}"


def to_csv(result: AnalysisResult) -> bytes:
    """Tabela para abrir no Excel ou no LibreOffice em português.

    Usa ponto e vírgula entre as colunas, vírgula nos decimais e a marca de UTF-8 no começo.
    """
    text = io.StringIO()
    writer = csv.writer(text, delimiter=";", lineterminator="\r\n")
    writer.writerow(CSV_COLUMNS)
    for row in result.rows:
        kind = "sem_classe" if row.class_id is None else "classe"
        # Só texto vira fórmula. O código -1 fica como está.
        label = _safe_text(row.label) if isinstance(row.class_id, str) else row.label
        writer.writerow(_csv_line(result, kind, label, row.area_m2, row.feature_count))
    for kind, label, area_m2 in (
        ("coberto", "Coberto", result.covered_area_m2),
        ("sem_dados", "Sem dados", result.uncovered_area_m2),
        ("sobreposicao", "Classes sobrepostas", result.overlap_area_m2),
        ("total", "Área total", result.aoi_area_m2),
    ):
        writer.writerow(_csv_line(result, kind, label, area_m2, ""))
    return text.getvalue().encode("utf-8-sig")


def to_geojson(result: AnalysisResult) -> bytes:
    """Uma feição por classe, mais a parte sem dados, em WGS84.

    Classe sem área não tem o que desenhar e só aparece na tabela.
    """
    shapes = aggregate_by_class(result.clipped, _provenance(result).class_field)
    records, geometries = [], []
    for row in result.rows:
        if row.area_m2 > 0:
            kind = "sem_classe" if row.class_id is None else "classe"
            records.append(_properties(result, kind, row.class_id, row.label, row.area_m2))
            geometries.append(shapes[row.class_id][0])
    if result.uncovered_area_m2 > result.tolerance_m2:
        covered = shapely.union_all(geometries)
        # Sem a grade, bordas quase iguais deixariam fiapos mais finos que 0,1 mm.
        no_data = shapely.difference(result.aoi_geometry, covered, grid_size=GRID_M)
        records.append(
            _properties(result, "sem_dados", None, "Sem dados", result.uncovered_area_m2)
        )
        geometries.append(no_data)

    shapes_wgs84 = _to_wgs84(geometries, result.calc_crs)
    _check_areas(records, shapes_wgs84, result)
    features = [
        {"type": "Feature", "properties": properties, "geometry": shapely.geometry.mapping(shape)}
        for properties, shape in zip(records, shapes_wgs84, strict=True)
    ]
    return _json({"type": "FeatureCollection", "features": features}, indent=None)


def to_metadata(result: AnalysisResult) -> bytes:
    """Ficha do cálculo: o que entrou, como foi feito e o que saiu, sem arredondar."""
    origin = _provenance(result)
    content = {
        "analise": {
            "id": result.run_id,
            "calculado_em_utc": origin.created_at_utc,
            "duracao_segundos": result.elapsed_seconds,
            "versoes": dict(origin.software_versions),
        },
        "entradas": {
            "area": {
                "arquivo": origin.aoi_file,
                "sha256": origin.aoi_sha256,
                "crs": origin.aoi_original_crs,
            },
            "camada": {
                "arquivo": origin.theme_file,
                "sha256": origin.theme_sha256,
                "crs": origin.theme_original_crs,
                "campo_de_classe": origin.class_field,
            },
            "fontes": dict(origin.source_metadata),
        },
        "metodo": {
            "descricao": "União da área, recorte da camada e união por classe.",
            "crs_do_calculo": result.calc_crs,
            "motivo_do_crs": result.calc_crs_reason,
            "tolerancia_m2": result.tolerance_m2,
            "crs_do_mapa_exportado": "EPSG:4326",
            "casas_decimais_do_mapa": COORDINATE_DECIMALS,
        },
        "resultado": {
            "unidade": "m2",
            "area_total_m2": result.aoi_area_m2,
            "area_no_terreno_m2": result.aoi_geodesic_area_m2,
            "coberto_m2": result.covered_area_m2,
            "sem_dados_m2": result.uncovered_area_m2,
            "classes_sobrepostas_m2": result.overlap_area_m2,
            "classes_formam_um_todo": result.classes_are_exclusive,
            "classes": [
                {
                    "classe": _plain(row.class_id),
                    "rotulo": row.label,
                    "area_m2": row.area_m2,
                    "percentual_da_area": row.percent_of_aoi,
                    "feicoes": row.feature_count,
                }
                for row in result.rows
            ],
        },
        "avisos": list(result.warnings),
        "limitacoes": list(LIMITATIONS),
    }
    return _json(content, indent=2)


def _provenance(result: AnalysisResult) -> Provenance:
    if result.provenance is None:
        raise ExportError("O resultado não diz de quais arquivos veio. Calcule com run_analysis.")
    return result.provenance


def _csv_line(result: AnalysisResult, kind: str, label: str, area_m2: float, count) -> list:
    numbers = (
        f"{area_m2:.2f}",
        f"{area_m2 / 10_000:.6f}",
        f"{area_m2 / 1_000_000:.8f}",
        f"{100 * area_m2 / result.aoi_area_m2:.6f}",
    )
    return [kind, label, *(n.replace(".", ",") for n in numbers), count]


def _safe_text(text: str) -> str:
    """Planilhas executam texto que começa com "=". O apóstrofo faz virar texto comum."""
    return f"'{text}" if text.startswith(FORMULA_START) else text


def _properties(
    result: AnalysisResult, kind: str, class_id: Hashable | None, label: str, area_m2: float
) -> dict[str, Any]:
    return {
        "tipo": kind,
        "classe": _plain(class_id),
        "rotulo": label,
        "area_m2": area_m2,
        "area_ha": area_m2 / 10_000,
        "percentual_da_area": 100 * area_m2 / result.aoi_area_m2,
    }


def _to_wgs84(geometries: list[shapely.Geometry], crs: str) -> gpd.GeoSeries:
    """Passa para graus e arredonda.

    Um fiapo de 0,1 mm pode se cruzar nessa passagem. `make_valid` conserta, e `_check_areas`
    confere depois se a área continuou a mesma.
    """
    shapes = gpd.GeoSeries(geometries, crs=crs).segmentize(MAX_SEGMENT_M).to_crs(WGS84)
    valid = shapely.make_valid(shapes.to_numpy())
    rounded = shapely.set_precision(valid, 10**-COORDINATE_DECIMALS)
    polygons = [only_polygons(shape) for shape in rounded]
    # A norma do GeoJSON pede contorno de fora no sentido anti-horário.
    return gpd.GeoSeries(shapely.orient_polygons(polygons), crs=WGS84)


def _check_areas(records: list[dict], shapes: gpd.GeoSeries, result: AnalysisResult) -> None:
    """Mede o mapa pronto e compara com a tabela. Se não bater, é melhor não gravar."""
    in_meters = shapes.to_crs(result.calc_crs)
    limits = result.tolerance_m2 + MAX_SHIFT_M * in_meters.length
    for record, area_m2, limit in zip(records, in_meters.area, limits, strict=True):
        if abs(area_m2 - record["area_m2"]) > limit:
            raise ExportError(
                f'No mapa exportado, "{record["rotulo"]}" ficou com área diferente da tabela. '
                "Isso acontece quando a área cruza o meridiano de 180 graus, no Pacífico."
            )


def _plain(value: Any) -> Any:
    """Troca números do numpy pelos do Python, que o JSON sabe gravar."""
    return value.item() if hasattr(value, "item") else value


def _json(content: dict[str, Any], indent: int | None) -> bytes:
    return json.dumps(content, ensure_ascii=False, allow_nan=False, indent=indent).encode()
