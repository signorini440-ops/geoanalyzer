# GeoAnalyzer

Você tem o contorno de uma área e um mapa de uso do solo. Quantos hectares são de vegetação,
quantos de agropecuária e quanto da área ficou sem informação? O GeoAnalyzer vai responder isso a
partir de dois arquivos GeoJSON, no seu computador.

É um projeto de estudo em Python e GIS e ainda está no começo. Hoje ele lê os dois arquivos e diz
se dá para usar ou o que precisa ser corrigido. O cálculo das áreas é o próximo passo. O resto está
no [plano](docs/PLANO.md).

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

No fim deve aparecer `74 passed`.

## Como testar um arquivo

Os comandos abaixo são para Linux e macOS. No Windows, troque `.venv/bin/python` por
`.venv\Scripts\python`.

```bash
.venv/bin/python examples/conferir.py tests/fixtures/sinteticas/aoi_quadrada.geojson \
    tests/fixtures/sinteticas/tema_classe_nula.geojson classe
```

O último argumento é o nome do campo que guarda a classe. A resposta deve ser:

```
Área: pode usar
  feições: 1 (Polygon)
  CRS: EPSG:4326
Camada: pode usar
  feições: 2 (Polygon)
  CRS: EPSG:4326
  aviso: 1 de 2 feições estão sem classe em "classe". Elas serão contadas à parte.
```

Com `aoi_metros_sem_crs.geojson` ou `aoi_invalida.geojson` ele recusa o arquivo e explica por quê.
As regras estão em [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Onde fica cada coisa

- `geoanalyzer/io/vector.py`: abre o arquivo.
- `geoanalyzer/geo/crs.py`: descobre o CRS e confere as coordenadas.
- `geoanalyzer/geo/validate.py`: decide se a camada serve.
- `geoanalyzer/config.py`: limites de tamanho.
- `examples/conferir.py`: o comando mostrado acima.
- `tests/fixtures/gerar.py`: desenha as áreas de teste, que ficam em `tests/fixtures/sinteticas/`.
- `tests/fixtures/esperado.json`: as respostas calculadas à mão.
- `docs/`: o plano, as decisões, as regras de validação, as anotações de estudo e a especificação.

## Cuidados

As áreas de teste são inventadas e os números delas não descrevem nenhum lugar. Mesmo quando
estiver pronto, o GeoAnalyzer não substitui vistoria nem parecer ambiental ou jurídico.
