"""Limites de entrada. São valores iniciais da especificação (seção 13), para proteger a memória."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    max_bytes: int = 20 * 1024 * 1024
    max_features: int = 20_000


DEFAULT_LIMITS = Limits()
