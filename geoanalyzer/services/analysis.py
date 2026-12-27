"""A análise completa, do arquivo ao resultado."""

import hashlib
import time
import uuid
from dataclasses import replace
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import shapely

from geoanalyzer.config import DEFAULT_LIMITS, Limits
from geoanalyzer.exceptions import CalculationError, CrsError
from geoanalyzer.formatting import numero
from geoanalyzer.geo import metrics
from geoanalyzer.geo.crs import (
    choose_analysis_crs,
    datum_warning,
    longest_side,
    parse_target_crs,
    reproject,
)
from geoanalyzer.geo.validate import validate_aoi, validate_theme
from geoanalyzer.geo.vector import clip_theme, dissolve_aoi
from geoanalyzer.io.vector import load_vector
from geoanalyzer.models import AnalysisRequest, AnalysisResult, Provenance, ValidatedLayer

# UTM dentro da zona chega a 0,2%. Acima disso a projeção merece aviso; acima de 1%, não serve.
WARN_DISTORTION = 0.0025
MAX_DISTORTION = 0.01


def run_analysis(request: AnalysisRequest, limits: Limits = DEFAULT_LIMITS) -> AnalysisResult:
    """Lê, confere e calcula. Qualquer problema vira um GeoAnalyzerError com a explicação."""
    aoi = validate_aoi(*load_vector(request.aoi_path, limits))
    data, warnings = load_vector(request.theme_path, limits)
    theme = validate_theme(data, request.class_field, warnings)
    try:
        result = analyze(aoi, theme, request.target_crs)
    except shapely.errors.GEOSException as error:
        raise CalculationError(f"A conta entre os polígonos falhou ({error}).") from error
    return replace(result, provenance=_provenance(request, aoi, theme))


def analyze(
    aoi: ValidatedLayer, theme: ValidatedLayer, target_crs: str | int | None = None
) -> AnalysisResult:
    """Calcula a partir de camadas já conferidas."""
    start = time.perf_counter()
    if target_crs is None:
        crs, reason = choose_analysis_crs(aoi.data)
    else:
        crs, reason = parse_target_crs(target_crs), "Escolhido pelo usuário."

    aoi_union = dissolve_aoi(reproject(aoi.data, crs, longest_side(aoi.data)))
    geodesic_m2 = metrics.geodesic_area(aoi_union, crs)
    distortion = aoi_union.area / geodesic_m2 - 1
    if abs(distortion) > MAX_DISTORTION:
        raise CrsError(
            f"{crs.name} muda o tamanho desta área em "
            f"{numero(100 * distortion, 1)}%. Escolha outro CRS."
        )

    clipped = clip_theme(theme.data, aoi.data, aoi_union, crs)
    all_classes = dict.fromkeys(metrics.class_ids(theme.data[theme.class_field]))
    numbers = metrics.compute_metrics(aoi_union, clipped, theme.class_field, all_classes)

    warnings = [f"Área: {w}" for w in aoi.warnings] + [f"Camada: {w}" for w in theme.warnings]
    warnings += datum_warning(aoi.data.crs, "A área") + datum_warning(theme.data.crs, "A camada")
    if abs(distortion) > WARN_DISTORTION:
        warnings.append(f"A projeção muda o tamanho da área em {numero(100 * distortion)}%.")
    warnings += _result_warnings(numbers)

    return AnalysisResult(
        run_id=str(uuid.uuid4()),
        aoi_area_m2=numbers.aoi_m2,
        aoi_geodesic_area_m2=geodesic_m2,
        covered_area_m2=numbers.covered_m2,
        uncovered_area_m2=numbers.uncovered_m2,
        overlap_area_m2=numbers.overlap_m2,
        tolerance_m2=numbers.tolerance_m2,
        rows=numbers.rows,
        aoi_geometry=aoi_union,
        clipped=clipped,
        calc_crs=crs.to_string(),
        calc_crs_reason=reason,
        warnings=tuple(warnings),
        elapsed_seconds=time.perf_counter() - start,
    )


def _result_warnings(m: metrics.AreaMetrics) -> list[str]:
    warnings = []
    if m.covered_m2 == 0:
        warnings.append("A camada não cobre nenhuma parte da área.")
    if m.overlap_m2 > m.tolerance_m2:
        percent = 100 * m.overlap_m2 / m.aoi_m2
        share = "menos de 0,01%" if percent < 0.01 else f"{numero(percent)}%"
        warnings.append(
            f"Há classes sobrepostas em {numero(m.overlap_m2, 1)} m² "
            f"({share} da área). "
            "A soma dos percentuais passa da parte coberta."
        )
    if m.repeated_m2 > m.tolerance_m2:
        warnings.append(
            f"Há polígonos da mesma classe sobrepostos ({numero(m.repeated_m2, 1)} m² repetidos). "
            "O trecho repetido foi contado uma vez."
        )
    return warnings


def _provenance(request: AnalysisRequest, aoi: ValidatedLayer, theme: ValidatedLayer) -> Provenance:
    packages = ("geoanalyzer", "geopandas", "shapely", "pyproj")
    return Provenance(
        aoi_file=Path(request.aoi_path).name,
        aoi_sha256=_sha256(request.aoi_path),
        theme_file=Path(request.theme_path).name,
        theme_sha256=_sha256(request.theme_path),
        class_field=request.class_field,
        aoi_original_crs=aoi.original_crs,
        theme_original_crs=theme.original_crs,
        software_versions={name: version(name) for name in packages},
        created_at_utc=datetime.now(UTC).isoformat(timespec="seconds"),
        source_metadata=dict(request.source_metadata),
    )


def _sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
