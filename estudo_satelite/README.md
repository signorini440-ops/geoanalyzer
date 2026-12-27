# Uso do solo em Rio Claro (SP) com imagens de satélite

Este estudo classifica imagens gratuitas do Sentinel-2, mede o acerto e usa o GeoAnalyzer para
calcular quantos hectares cada classe ocupa.

O modelo acertou **71% dos 786 pontos** que não tinha visto no treino, com faixa de 95% entre 68% e 74%.
Nos 361 pontos em que os três analistas concordaram, longe da divisa entre dois usos, acertou 83%.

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

São áreas do mapa, e o mapa tem erros. A próxima seção mostra quais. Há também
[uma figura com cada classe separada](resultados/classes_separadas.png), melhor para quem confunde cores.

## Onde o modelo acerta e onde erra

![Matriz de confusão](resultados/matriz_confusao.png)

Cada linha é o que os analistas viram, e cada coluna é o que o modelo disse. A diagonal tem os acertos.

| Classe | Pontos | Encontrou | Acertou quando disse | F1 |
|---|---:|---:|---:|---:|
| Floresta | 123 | 85% | 70% | 0,76 |
| Silvicultura | 86 | 63% | 86% | 0,72 |
| Pastagem e campo | 152 | 71% | 63% | 0,67 |
| Cana | 248 | 82% | 75% | 0,78 |
| Outras lavouras | 119 | 34% | 53% | 0,41 |
| Área urbana ou solo exposto | 41 | 71% | 76% | 0,73 |
| Água | 17 | 94% | 89% | 0,91 |

"Encontrou" é a parte dos pontos da classe que o modelo achou. "Acertou quando disse" é a parte das
vezes em que ele deu o nome da classe e estava certo. O F1 junta os dois, de 0 a 1.

"Outras lavouras" é a classe fraca: de cada três pontos, o modelo achou um. Ela mistura soja, milho,
café e laranja, que são bem diferentes entre si. Os 756 hectares dela em Rio Claro devem ser lidos com
desconfiança.

Para comparar:

| Teste | Acerto |
|---|---:|
| Dizer "Cana" para todos os pontos | 32% |
| O modelo, com blocos separados (resultado principal) | 71% |
| O modelo, com pontos sorteados | 68% |

Pontos sorteados costumam dar um acerto maior, porque vizinhos se parecem. Aqui isso não aconteceu: a
diferença ficou dentro da margem. Os pontos estão longe uns dos outros, cerca de um a cada 100 km².

![Pontos certos e errados na região](resultados/onde_errou.png)

## Como foi feito

1. **Referência.** Os pontos são do MapBiomas. Três analistas olharam cada um e disseram o uso do solo
   em 2022. Ficaram 801 pontos em sete quadros do Sentinel-2, no interior de São Paulo. Quinze saíram
   porque alguma época não tinha nenhuma data limpa (nuvem, sombra ou falha). Desses, 14 eram de floresta.
2. **Imagens.** São 11 datas de 2022, em quatro épocas do ano, somando 77 cenas. A lista está em
   [dados/cenas.json](dados/cenas.json). As nuvens saíram com a máscara que vem com a imagem, e cada
   época virou uma mediana.
3. **Medidas.** Cada ponto tem 44 números: seis cores, três índices e a vizinhança de 5 x 5 pixels, nas
   quatro épocas. O pixel tem 20 metros.
4. **Modelo.** É um Random Forest com 500 árvores. A configuração foi escolhida antes de ver o acerto e
   não mudou depois.
5. **Teste.** A região foi cortada em 119 blocos de uns 25 km. O modelo treinou com quatro quintos dos
   blocos e foi testado no quinto que ficou de fora, cinco vezes.
6. **Mapa.** O modelo final usou todos os pontos e classificou o município inteiro. Manchas menores que
   meio hectare passaram para a vizinha.
7. **Áreas.** O mapa virou 3.679 polígonos e entrou no GeoAnalyzer com o limite do IBGE. Contando os
   pixels direto, os percentuais são os mesmos até a segunda casa. O QGIS também mediu
   o mapa, com [conferir_qgis.py](conferir_qgis.py), e a maior diferença foi de 0,1 hectare.
   A conta usa a zona UTM 23S, que é a do município. As imagens vêm na zona vizinha, a 22S, que
   aumentaria as áreas em 0,2%. O total ficou em 49.886 hectares, 0,09% acima do medido no terreno.

### Um erro no catálogo de imagens

Desde 2022, os números do Sentinel-2 vêm com 1000 a mais. O catálogo usado costuma tirar esses 1000 e
avisa quando tirou. As sete cenas de 23/02/2022 ainda estavam com eles. Em uma cena de 26/10/2022, o
aviso dizia que faltava tirar, mas os números já estavam certos: na faixa em comum com a cena vizinha,
do mesmo dia, a diferença típica foi zero. Por isso o código olha o pixel mais escuro da imagem e
decide sozinho.

## Limites

- Os 71% valem para a região. Rio Claro tem só sete pontos de referência, pouco para medir o acerto
  dentro do município.
- Os analistas olharam pixels de 30 metros do Landsat, e o estudo usa 20 metros. Perto de divisas, parte
  dos "erros" pode vir daí.
- A referência também tem dúvida. O acerto cai de 81% nos pontos em que os três analistas concordaram
  para 55% nos pontos com menos acordo.
- A floresta ao lado da cidade é um horto antigo de eucalipto. O modelo chamou parte de floresta e parte
  de silvicultura, então a área das duas classes ali é incerta.
- "Área urbana ou solo exposto" pode incluir terra sem planta na data da imagem.
- O mapa é um exercício. Não serve para laudo, licença ou decisão sobre um terreno.

## Como refazer

Instale o GeoAnalyzer como está no [README principal](../README.md) e acrescente as bibliotecas do
estudo:

```bash
.venv/bin/python -m pip install -r requirements-satelite.txt
.venv/bin/python estudo_satelite/passo1_amostras.py
.venv/bin/python estudo_satelite/passo2_treinar.py
.venv/bin/python estudo_satelite/passo3_mapa.py
.venv/bin/python estudo_satelite/passo4_figuras.py
```

O passo 1 leva uns cinco minutos e os outros, cerca de um minuto cada. Os passos 1 e 3 usam a internet.
O resultado do passo 1 já está em `dados/`, então dá para começar pelo passo 2. O mapa em GeoJSON tem
14,8 MB e não vai para o Git: o passo 3 cria de novo.

## De onde vêm os dados

- Imagens: contém dados modificados do Copernicus Sentinel de 2022, processados pela ESA e lidos pelo
  catálogo Earth Search.
- Pontos: MapBiomas,
  [pontos de validação](https://brasil.mapbiomas.org/downloads/pontos-de-validacao/), arquivo
  `mapbiomas_85k_points_validation.zip`, licença CC BY 4.0. O arquivo `dados/amostras.csv` traz uma parte
  deles, com as medidas do satélite acrescentadas.
- Limite do município: IBGE, malha municipal. Consulta em 27/12/2026.
