"""Números no formato brasileiro, para mensagens, tabela e mapa."""


def numero(valor: float, casas: int = 2) -> str:
    """1234.5 vira 1.234,50."""
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))
