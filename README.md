# GeoAnalyzer

Você tem o contorno de uma área e um mapa de uso do solo. Quantos hectares são de vegetação,
quantos de agropecuária e quanto da área ficou sem informação? O GeoAnalyzer responde isso a
partir de dois arquivos GeoJSON, no seu computador.

É um projeto de estudo em Python e GIS e ainda está no começo. Hoje ele confere os dois
arquivos, calcula as áreas e mostra o resultado em uma tela com mapa, tabela e gráfico. Salvar o
resultado em arquivo é o próximo passo. O resto está no [plano](docs/PLANO.md).

![Mapa, tabela e gráfico do exemplo inventado](docs/img/resultado.png)

*Área e mapa inventados. Os números não descrevem nenhum lugar.*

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

No fim deve aparecer `176 passed`.

## Como usar

Os comandos abaixo são para Linux e macOS. No Windows, troque `.venv/bin/python` por
`.venv\Scripts\python`.

```bash
.venv/bin/python -m streamlit run app.py
```

A tela abre no navegador, e só o seu computador tem acesso a ela. Ligue "Usar o exemplo inventado"
para conhecer, ou envie os seus arquivos. Nada sai do computador e o mapa funciona sem internet,
por isso não há imagem de fundo.

### No terminal

```bash
.venv/bin/python examples/analisar.py tests/fixtures/sinteticas/aoi_quadrada.geojson \
    tests/fixtures/sinteticas/tema_disjunto.geojson classe
```

O último argumento é o nome do campo que guarda a classe. A resposta deve ser:

```
                              hectares         %
agropecuaria                     50,00     50,00
vegetacao                        40,00     40,00
------------------------------------------------
Coberto                          90,00     90,00
Sem dados                        10,00     10,00
Área total                      100,00    100,00

CRS do cálculo: EPSG:31983. A área cabe em uma zona UTM.
```

Para só conferir se os arquivos servem, use `examples/conferir.py` com os mesmos argumentos. Se
houver problema, os dois explicam o que corrigir. Experimente com `aoi_metros_sem_crs.geojson`.
As regras e as fórmulas estão em [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Onde fica cada coisa

- `geoanalyzer/io/vector.py`: abre o arquivo.
- `geoanalyzer/geo/crs.py`: descobre o CRS, confere as coordenadas e escolhe o CRS do cálculo.
- `geoanalyzer/geo/validate.py`: decide se a camada serve.
- `geoanalyzer/geo/vector.py`: une a área e recorta a camada.
- `geoanalyzer/geo/metrics.py`: faz as contas.
- `geoanalyzer/services/analysis.py`: junta tudo em uma análise.
- `geoanalyzer/config.py`: limites de tamanho.
- `app.py`: a tela. Ela chama o pacote e não faz conta de área.
- `geoanalyzer/ui/`: o mapa, o gráfico e as cores.
- `examples/`: os dois comandos de terminal e o exemplo inventado.
- `tests/fixtures/gerar.py`: desenha as áreas de teste, que ficam em `tests/fixtures/sinteticas/`.
- `tests/fixtures/esperado.json`: as respostas calculadas à mão.
- `docs/`: o plano, as decisões, as regras de validação, as anotações de estudo e a especificação.

## Cuidados

As áreas de teste são inventadas e os números delas não descrevem nenhum lugar. Mesmo quando
estiver pronto, o GeoAnalyzer não substitui vistoria nem parecer ambiental ou jurídico.
