# GeoAnalyzer

Você tem o contorno de uma área e um mapa de uso do solo. Quantos hectares são de vegetação,
quantos de agropecuária e quanto da área ficou sem informação? O GeoAnalyzer vai responder isso a
partir de dois arquivos GeoJSON, no seu computador.

É um projeto de estudo em Python e GIS e ainda está no começo. Por enquanto o repositório tem a
base do pacote, um conjunto de áreas inventadas com as respostas calculadas à mão e os testes que
comparam uma coisa com a outra. A leitura dos arquivos é o próximo passo. O resto está no
[plano](docs/PLANO.md).

## Como instalar

Você precisa do Python 3.12 ou mais novo. Foi testado em Linux, com 3.12 e 3.13; no Windows ainda não.
A internet só é usada para baixar as bibliotecas.

No Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest
```

No Linux ou macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest
```

No fim deve aparecer `24 passed`.

## Onde fica cada coisa

- `geoanalyzer/`: o pacote. Hoje só tem o número da versão.
- `tests/fixtures/gerar.py`: desenha as áreas de teste, que ficam em `tests/fixtures/sinteticas/`.
- `tests/fixtures/esperado.json`: as respostas calculadas à mão.
- `docs/`: o plano, as decisões, as anotações de estudo e a especificação.

## Cuidados

As áreas de teste são inventadas e os números delas não descrevem nenhum lugar. Mesmo quando
estiver pronto, o GeoAnalyzer não substitui vistoria nem parecer ambiental ou jurídico.
