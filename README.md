# GeoAnalyzer

Analisador geoespacial local, educativo e reproduzível. Vai receber uma área de interesse e uma
camada temática, calcular quanto cada classe ocupa e exportar um resultado que dá para conferir.

> **Situação: Fase 0 (fundação).** Ainda não há análise pronta para usar. Existem a estrutura, os
> dados sintéticos com resultado conhecido e os testes. Veja o [plano](docs/PLANO.md).

## Instalar

Precisa de Python 3.12 ou mais novo. Testado em Linux com 3.12 e 3.13. A instalação usa a
internet para baixar as bibliotecas; depois disso, tudo roda offline.

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest
```

Linux ou macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest
```

Resultado esperado: `24 passed`.

## O que há aqui

| Caminho | Para que serve |
|---|---|
| `geoanalyzer/` | O pacote Python. Por enquanto só tem a versão. |
| `tests/fixtures/gerar.py` | Desenha as áreas sintéticas. |
| `tests/fixtures/sinteticas/` | As áreas, em GeoJSON. Nenhuma é um lugar real. |
| `tests/fixtures/esperado.json` | Os resultados calculados à mão. |
| `tests/test_*.py` | Os testes. |
| `docs/PLANO.md` | Plano, riscos e decisões em aberto. |
| `docs/DECISIONS.md` | O que já foi decidido e por quê. |
| `docs/LEARNING.md` | Conceitos da fase e exercícios. |
| `docs/ESPECIFICACAO.md` | A especificação completa. |

## Limitações

- Não calcula nada para o usuário ainda. As contas dos testes usam GeoPandas diretamente.
- As áreas são inventadas. Os números não descrevem nenhum lugar.
- Não substitui parecer ambiental, jurídico ou vistoria.
