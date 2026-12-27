"""Cores das classes, as mesmas no mapa e no gráfico."""

from collections.abc import Hashable
from dataclasses import dataclass

from geoanalyzer.models import AnalysisResult

# Cinco cores que continuam diferentes entre si para quem tem daltonismo, em qualquer combinação.
# Com uma sexta isso deixa de valer, então as classes menores vão juntas em "Outras classes".
CLASS_COLORS = ("#f2a600", "#008a17", "#00b894", "#ec4647", "#257de0")
OTHERS_COLOR = "#4a4a4a"
NO_CLASS_COLOR = "#8f8f8f"
NO_DATA_COLOR = "#e3e3e3"
NO_DATA_LABEL = "Sem dados"


@dataclass(frozen=True)
class Group:
    """Uma cor na tela: uma classe, ou várias classes pequenas juntas."""

    label: str
    color: str
    class_ids: tuple[Hashable | None, ...]
    area_m2: float


def color_groups(result: AnalysisResult) -> list[Group]:
    """Distribui as cores, da maior classe para a menor. Classes com área zero não entram."""
    present = [row for row in result.rows if row.area_m2 > 0]
    named = [row for row in present if row.class_id is not None]
    groups = [
        Group(row.label, color, (row.class_id,), row.area_m2)
        for row, color in zip(named, CLASS_COLORS, strict=False)
    ]
    rest = named[len(CLASS_COLORS) :]
    if rest:
        ids = tuple(row.class_id for row in rest)
        label = f"Outras classes ({len(rest)})"
        groups.append(Group(label, OTHERS_COLOR, ids, sum(row.area_m2 for row in rest)))
    for row in present:
        if row.class_id is None:
            groups.append(Group(row.label, NO_CLASS_COLOR, (None,), row.area_m2))
    return groups
