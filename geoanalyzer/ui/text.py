"""Textos do arquivo, seguros para mostrar na tela."""

import html
import re


def texto_markdown(texto: str) -> str:
    """Tira o efeito de Markdown de um texto que veio do arquivo.

    Sem isso, uma classe chamada "![x](http://...)" faria a tela buscar uma imagem na internet.
    """
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~$:])", r"\\\1", texto)


def texto_plotly(texto: str) -> str:
    """O Plotly entende um pouco de HTML. Aqui o texto do arquivo aparece como foi escrito."""
    return html.escape(texto, quote=False)
