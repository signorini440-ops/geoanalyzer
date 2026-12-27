"""Estruturas de dados que passam de uma etapa para outra."""

from collections.abc import Hashable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import geopandas as gpd

SMALL_OVERLAP = 0.0001  # 0,01% da área; o gráfico escreve os percentuais com uma casa


@dataclass(frozen=True)
class ValidatedLayer:
    """Camada que passou por todas as checagens. O cálculo só deve aceitar este tipo."""

    data: gpd.GeoDataFrame
    original_crs: str
    geometry_types: tuple[str, ...]
    feature_count: int
    warnings: tuple[str, ...] = ()
    class_field: str | None = None


@dataclass(frozen=True)
class AnalysisRequest:
    """O que o usuário pede: dois arquivos e o campo que guarda a classe."""

    aoi_path: Path
    theme_path: Path
    class_field: str
    target_crs: str | int | None = None  # sem valor, o programa escolhe
    source_metadata: Mapping[str, str] = field(default_factory=dict)  # fonte, licença, data...


@dataclass(frozen=True)
class ClassMetric:
    """Uma linha da tabela. `class_id` é None para o que está sem classe."""

    class_id: Hashable | None
    label: str
    area_m2: float
    percent_of_aoi: float
    feature_count: int

    @property
    def area_ha(self) -> float:
        return self.area_m2 / 10_000

    @property
    def area_km2(self) -> float:
        return self.area_m2 / 1_000_000


@dataclass(frozen=True)
class Provenance:
    """De onde o resultado veio. Basta para repetir a conta."""

    aoi_file: str
    aoi_sha256: str
    theme_file: str
    theme_sha256: str
    class_field: str
    aoi_original_crs: str
    theme_original_crs: str
    software_versions: Mapping[str, str]
    created_at_utc: str
    source_metadata: Mapping[str, str]


@dataclass(frozen=True)
class AnalysisResult:
    """Resultado em m², sem arredondar. Quem mostra ou exporta é que arredonda."""

    run_id: str
    aoi_area_m2: float
    aoi_geodesic_area_m2: float
    covered_area_m2: float
    uncovered_area_m2: float
    overlap_area_m2: float
    tolerance_m2: float
    rows: tuple[ClassMetric, ...]
    aoi_geometry: Any
    clipped: gpd.GeoDataFrame
    calc_crs: str
    calc_crs_reason: str
    warnings: tuple[str, ...]
    elapsed_seconds: float
    provenance: Provenance | None = None

    @property
    def classes_are_exclusive(self) -> bool:
        """Só neste caso os percentuais são partes exatas de um todo."""
        return self.overlap_area_m2 <= self.tolerance_m2

    @property
    def overlap_is_small(self) -> bool:
        """Sobreposição que não muda o que o gráfico mostra, como a sobra de um arredondamento."""
        limit = max(self.tolerance_m2, SMALL_OVERLAP * self.aoi_area_m2)
        return self.overlap_area_m2 <= limit
