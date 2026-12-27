# GeoAnalyzer

[English version](README.en.md)

[![Testes](https://github.com/signorini440-ops/geoanalyzer/actions/workflows/testes.yml/badge.svg)](https://github.com/signorini440-ops/geoanalyzer/actions/workflows/testes.yml)

Você tem o contorno de uma área e um mapa de uso do solo. Quantos hectares são de vegetação,
quantos de agropecuária e quanto da área ficou sem informação? O GeoAnalyzer responde isso a
partir de dois arquivos GeoJSON, no seu computador.

É um projeto de estudo em Python e GIS. Ele confere os dois arquivos, calcula as áreas, mostra o
resultado em uma tela com mapa, tabela e gráfico, e grava tudo em arquivos que abrem no Excel e no
QGIS.

## O estudo com satélite

![Imagem de satélite e mapa de uso do solo de Rio Claro](estudo_satelite/resultados/mapa_rio_claro.png)

O mapa acima saiu de imagens gratuitas do Sentinel-2 de 2022. Um modelo aprendeu com pontos conferidos
por analistas do MapBiomas, e os hectares foram calculados pelo GeoAnalyzer.

- Acertou 71% de 786 pontos, em lugares que não viu no treino. Dizer sempre a classe mais comum daria 32%.
- Vai bem em água, cana e floresta. Vai mal em "outras lavouras", em que achou 34% dos pontos.
- As áreas de Rio Claro batem com o QGIS: a maior diferença em uma classe foi de 0,1 hectare em 16.594.

O [relatório](estudo_satelite/README.md) tem a matriz de confusão, o método, os limites e os comandos
para refazer.

## Como foi feito

Eu defini o objetivo e a ordem das etapas, e só segui para a próxima depois de aprovar a anterior.
Também decidi incluir o estudo com satélite, porque é a área em que quero trabalhar.

O código foi escrito com o Claude Code, um assistente de IA, seguindo as regras de
[CLAUDE.md](CLAUDE.md). As principais decisões, e de quem foi cada uma, estão em
[docs/DECISIONS.md](docs/DECISIONS.md).

## A tela

![Mapa, tabela e gráfico do exemplo inventado](docs/img/resultado.png)

*Área e mapa inventados. Os números não descrevem nenhum lugar.*

## Como instalar

Você precisa do Python 3.12 ou mais novo. Os testes rodam em Linux e Windows, com 3.12 e 3.13. O
programa só precisa da internet para baixar as bibliotecas; o estudo com satélite usa também para ler
as imagens.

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

No fim deve aparecer `202 passed, 1 skipped`. O teste pulado é o do estudo com satélite, que precisa de
mais bibliotecas.

## Como usar

Os comandos abaixo são para Linux e macOS. No Windows, troque `.venv/bin/python` por
`.venv\Scripts\python`.

```bash
.venv/bin/python -m streamlit run app.py
```

A tela abre no navegador, e só o seu computador tem acesso a ela. Ligue "Usar o exemplo inventado"
para conhecer, ou envie os seus arquivos. Nada sai do computador e o mapa funciona sem internet,
por isso não há imagem de fundo.

Depois do cálculo aparecem três botões para baixar:

- **Tabela (CSV)**: hectares, m², km² e percentual de cada classe. Abre no Excel em português.
- **Mapa (GeoJSON)**: uma feição por classe, mais a parte sem dados. Abre no QGIS.
- **Ficha do cálculo (JSON)**: arquivos usados, método, versões, avisos e números sem arredondar.
  Com ela, outra pessoa consegue refazer a conta.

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

Para gravar os três arquivos, escreva uma pasta no fim do comando, por exemplo `outputs`. O programa
cria a pasta se precisar e não sobrescreve nada.

Para só conferir se os arquivos servem, use `examples/conferir.py` com os mesmos argumentos. Se
houver problema, os dois explicam o que corrigir. Experimente com `aoi_metros_sem_crs.geojson`.
As regras e as fórmulas estão em [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Onde fica cada coisa

- `geoanalyzer/io/vector.py`: abre o arquivo.
- `geoanalyzer/geo/crs.py`: descobre o CRS, confere as coordenadas e escolhe o CRS do cálculo.
- `geoanalyzer/geo/validate.py`: decide se a camada serve.
- `geoanalyzer/geo/vector.py`: une a área e recorta a camada.
- `geoanalyzer/geo/metrics.py`: faz as contas.
- `geoanalyzer/io/export.py`: grava a tabela, o mapa e a ficha.
- `geoanalyzer/services/analysis.py`: junta tudo em uma análise.
- `geoanalyzer/config.py`: limites de tamanho.
- `app.py`: a tela. Ela chama o pacote e não faz conta de área.
- `geoanalyzer/ui/`: o mapa, o gráfico e as cores.
- `examples/`: os dois comandos de terminal e o exemplo inventado.
- `tests/fixtures/gerar.py`: desenha as áreas de teste, que ficam em `tests/fixtures/sinteticas/`.
- `tests/fixtures/esperado.json`: as respostas calculadas à mão.
- `estudo_satelite/`: o estudo com o Sentinel-2, com relatório e resultados.
- `docs/`: o método e as decisões.

## Cuidados

As áreas de teste são inventadas e os números delas não descrevem nenhum lugar. O GeoAnalyzer não
substitui vistoria nem parecer ambiental ou jurídico.

O que ainda falta resolver:

- "Cana" e "Cana " com espaço no fim contam como duas classes, sem aviso.
- Uma área que cruza o meridiano de 180 graus, no Pacífico, não pode ser exportada.
- A tela não foi aberta em um computador com Windows, nem o CSV no Excel. Os testes automáticos rodam lá.

## Licença

O código usa a [licença MIT](LICENSE). Os dados do estudo têm as regras de quem os produziu: MapBiomas
(CC BY 4.0), Copernicus Sentinel-2 e IBGE. Os detalhes estão no
[relatório](estudo_satelite/README.md#de-onde-vêm-os-dados).
