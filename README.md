# GeoAnalyzer

[English version](README.en.md)

[![Testes](https://github.com/signorini440-ops/geoanalyzer/actions/workflows/testes.yml/badge.svg)](https://github.com/signorini440-ops/geoanalyzer/actions/workflows/testes.yml)

Programa em Python que calcula quantos hectares cada classe de um mapa de uso do solo ocupa dentro de
uma área. A entrada são dois arquivos GeoJSON, o limite da área e o mapa. O resultado sai em mapa,
tabela e gráfico, com arquivos que abrem no Excel e no QGIS.

Fiz como projeto de estudo em geoprocessamento e sensoriamento remoto.

## Uso do solo em Rio Claro (SP)

![Imagem de satélite e mapa de uso do solo de Rio Claro](estudo_satelite/resultados/mapa_rio_claro.png)

Classificação de imagens Sentinel-2 de 2022 com Random Forest, usando como referência os pontos de
validação do MapBiomas. As áreas do mapa foram calculadas no GeoAnalyzer.

- Acurácia global de 71% em 786 pontos, com validação cruzada em blocos separados.
- As melhores classes foram água, cana e floresta. A pior foi "outras lavouras", com 34% dos pontos
  identificados.
- As áreas foram conferidas no QGIS, com diferença máxima de 0,1 ha em uma classe de 16.594 ha.

A matriz de confusão, o método e as limitações estão no [relatório](estudo_satelite/README.md).

## Como foi feito

Defini o objetivo e as etapas do projeto, e aprovei cada etapa antes de seguir para a próxima. Decidi
incluir o estudo com satélite porque quero trabalhar nessa área.

O código foi escrito com o Claude Code (assistente de IA), seguindo as regras do
[CLAUDE.md](CLAUDE.md). As decisões, minhas e da IA, estão em [docs/DECISIONS.md](docs/DECISIONS.md).

## Tela do programa

![Mapa, tabela e gráfico do exemplo inventado](docs/img/resultado.png)

*Exemplo com dados inventados.*

## Instalação

Precisa do Python 3.12 ou mais novo. A internet só é usada para baixar as bibliotecas e, no estudo com
satélite, para ler as imagens.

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

O último comando roda os testes e deve terminar com `202 passed, 1 skipped`. O teste pulado é o do
estudo com satélite, pois precisa de outras bibliotecas.

## Uso

Os comandos abaixo são para Linux e macOS. No Windows, troque `.venv/bin/python` por
`.venv\Scripts\python`.

```bash
.venv/bin/python -m streamlit run app.py
```

A tela abre no navegador e roda só no seu computador, sem enviar os arquivos para a internet. Para
testar, ligue "Usar o exemplo inventado".

Depois do cálculo dá para baixar três arquivos:

- **Tabela (CSV)**: hectares, m², km² e percentual de cada classe. Abre no Excel em português.
- **Mapa (GeoJSON)**: uma feição por classe, mais a parte sem dados. Abre no QGIS.
- **Ficha do cálculo (JSON)**: arquivos usados, método, versões, avisos e números sem arredondar,
  para quem quiser repetir o cálculo.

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

Para salvar os três arquivos, coloque o nome de uma pasta no fim do comando, por exemplo `outputs`.
Para só verificar se os arquivos servem, use `examples/conferir.py` com os mesmos argumentos.

As regras e as fórmulas estão em [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Pastas

- `geoanalyzer/`: leitura, validação, cálculo e exportação.
- `app.py`: a tela.
- `examples/`: comandos de terminal e dados de exemplo.
- `estudo_satelite/`: o estudo de Rio Claro.
- `tests/`: testes, com áreas inventadas e respostas calculadas à mão.
- `docs/`: método e decisões.

## Limitações

- O resultado não substitui vistoria nem parecer ambiental ou jurídico.
- "Cana" e "Cana " com espaço no fim contam como duas classes, sem aviso.
- Não exporta áreas que cruzam o meridiano de 180 graus, no Pacífico.
- Falta testar a tela em um computador com Windows e abrir o CSV no Excel.

## Licença

Código com [licença MIT](LICENSE). Os dados do estudo são do MapBiomas (CC BY 4.0), Copernicus
Sentinel-2 e IBGE, com os detalhes no [relatório](estudo_satelite/README.md#dados).
