# Uso do solo em Rio Claro (SP) com imagens de satélite

Classificação de imagens Sentinel-2 de 2022, com avaliação da acurácia e cálculo da área de cada classe
no programa deste projeto.

A acurácia global foi de **71% em 786 pontos** fora do treino, com intervalo de 95% entre 68% e 74%.
Nos 361 pontos em que os três analistas concordaram e que ficam longe da divisa entre classes, foi de
83%.

![Imagem de satélite e mapa de uso do solo de Rio Claro](resultados/mapa_rio_claro.png)

| Classe | Hectares | % do município |
|---|---:|---:|
| Pastagem e campo | 16.594 | 33,3 |
| Cana | 16.265 | 32,6 |
| Floresta | 9.039 | 18,1 |
| Área urbana ou solo exposto | 5.986 | 12,0 |
| Silvicultura (eucalipto e pinus) | 1.129 | 2,3 |
| Outras lavouras | 756 | 1,5 |
| Água | 117 | 0,2 |

As áreas carregam os erros da classificação, detalhados abaixo. Também há
[uma figura com cada classe separada](resultados/classes_separadas.png).

## Acurácia por classe

![Matriz de confusão](resultados/matriz_confusao.png)

As linhas são a referência (analistas do MapBiomas) e as colunas são a classificação.

| Classe | Pontos | Acurácia do produtor | Acurácia do usuário | F1 |
|---|---:|---:|---:|---:|
| Floresta | 123 | 85% | 70% | 0,76 |
| Silvicultura | 86 | 63% | 86% | 0,72 |
| Pastagem e campo | 152 | 71% | 63% | 0,67 |
| Cana | 248 | 82% | 75% | 0,78 |
| Outras lavouras | 119 | 34% | 53% | 0,41 |
| Área urbana ou solo exposto | 41 | 71% | 76% | 0,73 |
| Água | 17 | 94% | 89% | 0,91 |

A acurácia do produtor é a parte dos pontos da classe que o modelo identificou. A do usuário é a parte
dos pontos classificados naquela classe que estavam certos.

"Outras lavouras" teve o pior resultado, com um em cada três pontos identificado. A classe junta soja,
milho, café e laranja, que são culturas bem diferentes, e se confundiu principalmente com cana e
pastagem. Por isso os 756 hectares dela em Rio Claro são pouco confiáveis.

Comparação com outros testes:

| Teste | Acurácia |
|---|---:|
| Classificar tudo como cana, a classe mais comum | 32% |
| Random Forest, validação em blocos (resultado principal) | 71% |
| Random Forest, validação com pontos sorteados | 68% |

A validação com pontos sorteados costuma dar valor maior, pois pontos vizinhos são parecidos. Neste caso
a diferença ficou dentro da margem, provavelmente porque os pontos são distantes entre si (cerca de um a
cada 100 km²).

![Pontos certos e errados na região](resultados/onde_errou.png)

## Método

1. **Referência.** Os pontos são do MapBiomas. Três analistas interpretaram o uso do solo de cada um
   em 2022. Ficaram 801 pontos em sete quadros do Sentinel-2, no interior de São Paulo. Quinze saíram
   porque alguma época não tinha nenhuma data limpa (nuvem, sombra ou falha). Desses, 14 eram de floresta.
2. **Imagens.** São 11 datas de 2022, em quatro épocas do ano, somando 77 cenas. A lista está em
   [dados/cenas.json](dados/cenas.json). As nuvens foram retiradas com a máscara da própria imagem
   e cada época foi resumida pela mediana.
3. **Variáveis.** São 44 por ponto: seis bandas, três índices e a vizinhança de 5 x 5 pixels, nas quatro
   épocas. O pixel é de 20 metros.
4. **Modelo.** Random Forest com 500 árvores. Os parâmetros foram definidos antes da validação e não
   foram ajustados depois.
5. **Validação.** A região foi dividida em 119 blocos de cerca de 25 km. O modelo treinou com quatro
   quintos dos blocos e foi testado no restante, em cinco rodadas.
6. **Mapa.** O modelo final usou todos os pontos e classificou o município inteiro. Manchas menores que
   meio hectare foram unidas à vizinha.
7. **Áreas.** O mapa virou 3.679 polígonos e entrou no programa com o limite do IBGE. A
   contagem direta dos pixels deu os mesmos percentuais até a segunda casa, e a conferência no QGIS
   ([conferir_qgis.py](conferir_qgis.py)) teve diferença máxima de 0,1 hectare. O cálculo usa a zona UTM
   23S, do município, pois a 22S das imagens aumentaria as áreas em 0,2%. O total ficou em 49.886
   hectares, 0,09% acima da área geodésica.

### Correção no catálogo de imagens

Desde 2022 os valores do Sentinel-2 vêm com 1000 a mais. O catálogo usado costuma descontar esse valor e
informar que descontou, mas nem sempre está certo. As sete cenas de 23/02/2022 ainda estavam com o valor
somado, e uma cena de 26/10/2022 aparecia como não corrigida quando já estava. Por isso o código verifica
o pixel mais escuro de cada imagem antes de decidir se desconta.

## Limitações

- Os 71% valem para a região toda. Rio Claro tem só sete pontos de referência, insuficiente para medir a
  acurácia dentro do município.
- A referência foi feita com pixels de 30 metros do Landsat e o estudo usa 20 metros, o que pode explicar
  parte dos erros perto de divisas.
- A referência também tem incerteza. A acurácia foi de 81% nos pontos em que os três analistas concordaram
  e de 55% nos pontos com menor acordo.
- A floresta ao lado da cidade é um horto antigo de eucalipto. O modelo classificou parte como floresta e
  parte como silvicultura, então a área das duas classes ali é incerta.
- "Área urbana ou solo exposto" pode incluir lavoura sem cobertura na data da imagem.
- É um estudo, sem validade para laudo ou licenciamento.

## Como reproduzir

Instale o programa como está no [README principal](../README.md) e acrescente as bibliotecas do
estudo:

```bash
.venv/bin/python -m pip install -r requirements-satelite.txt
.venv/bin/python estudo_satelite/passo1_amostras.py
.venv/bin/python estudo_satelite/passo2_treinar.py
.venv/bin/python estudo_satelite/passo3_mapa.py
.venv/bin/python estudo_satelite/passo4_figuras.py
```

O passo 1 leva cerca de cinco minutos e os outros cerca de um minuto cada. Os passos 1 e 3 usam a internet. O
resultado do passo 1 já está em `dados/`, então é possível começar pelo passo 2. O mapa em GeoJSON (14,8 MB)
não está no repositório e é gerado no passo 3.

## Dados

- Imagens: contém dados modificados do Copernicus Sentinel de 2022, processados pela ESA e lidos pelo
  catálogo Earth Search.
- Pontos: MapBiomas,
  [pontos de validação](https://brasil.mapbiomas.org/downloads/pontos-de-validacao/), arquivo
  `mapbiomas_85k_points_validation.zip`, licença CC BY 4.0. O arquivo `dados/amostras.csv` traz uma parte
  deles, com as medidas do satélite acrescentadas.
- Limite do município: IBGE, malha municipal. Consulta em 27/12/2026.
