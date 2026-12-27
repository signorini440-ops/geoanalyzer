# Método

## Conferência dos arquivos

### O que impede o uso

| Situação | Motivo |
|---|---|
| Arquivo que não é `.geojson` ou `.json`, passa de 20 MB ou tem mais de 20 mil feições | Limites iniciais da especificação |
| JSON quebrado, texto fora de UTF-8, coordenada que não é número | Não dá para saber o que o arquivo queria dizer |
| Contorno que não fecha | A biblioteca fecharia sozinha, sem avisar |
| CRS declarado que não se reconhece | O programa não adivinha CRS |
| Longitude além de 180 ou latitude além de 90 | Quase sempre é arquivo em metros sem CRS |
| Dados longe da região do CRS declarado | O CRS deve estar errado |
| Camada vazia, feição sem geometria, ponto ou linha | A conta é de área |
| Polígono inválido, como um contorno que cruza a si mesmo | A área sairia errada. O conserto fica com o usuário |
| Campo de classe que não existe, ou que guarda listas | Não há como agrupar |

### O que só gera aviso

- O arquivo declara outro CRS conhecido. O GeoJSON atual (RFC 7946) só prevê WGS84, mas arquivos
  antigos podem declarar. O programa usa o que está escrito e avisa.
- Parte dos dados está fora da região indicada para o CRS.
- Há altitude. Ela é descartada.
- Há feições sem classe. Campo nulo e texto em branco contam como sem classe.
- O campo de classe mistura texto e número.

### O que ele não percebe

- Latitude e longitude trocadas, quando os dois números cabem nos limites. No Brasil isso joga a área
  para o meio do oceano, então vale olhar o mapa.
- Um arquivo em metros com valores muito pequenos, que passam por graus.

## Cálculo

### Em que projeção

O programa escolhe o CRS pelo lugar da área:

1. Se ela cabe em uma zona UTM, usa SIRGAS 2000 / UTM. Fora da América Latina, WGS 84 / UTM.
2. Se passa de uma zona e está no Brasil, usa Brazil Albers (EPSG:10857), que preserva área.
3. Nos outros casos, usa EASE-Grid 2.0 (EPSG:6933), que também preserva área.

Dá para pedir outro CRS, desde que seja projetado e em metros. A área calculada é comparada com a
área geodésica, medida sobre o elipsoide, sem projeção. Diferença acima de 0,25% gera aviso; acima
de 1%, o cálculo para. É isso que barra o Web Mercator.

Dentro de uma zona UTM a diferença chega a 0,2%. No quadrado de teste, os 100 ha da projeção são
100,01 ha no terreno. Os percentuais quase não mudam.

O GeoJSON liga dois pontos com uma reta em graus, que vira curva em metros. Por isso arestas com
mais de 0,01° (cerca de 1 km) ganham pontos no meio antes da projeção.

### As contas

- **A** é a área da união da AOI.
- **Cᵢ** é a união do que a classe *i* ocupa dentro da AOI.
- Percentual da classe: 100 × Cᵢ / A.
- Coberto: área da união de todas as classes.
- Sem dados: A menos o coberto.
- Sobreposição: área ocupada por duas ou mais classes. Onde há três, o pedaço conta uma vez.

### Decisões que mudam a leitura do resultado

- Todo percentual é sobre a área inteira, e não sobre a parte coberta.
- Se há sobreposição, a soma das classes passa da parte coberta. O programa avisa e não escolhe qual
  classe vale.
- "Sem classe" quer dizer que há polígono, mas o campo está vazio. "Sem dados" quer dizer que não há
  polígono.
- Uma classe do arquivo que não cai na área aparece com zero.
- Camada que não toca a área é um resultado válido, com 100% sem dados.
- Encostar na borda não conta.

### Tolerância e conferência

Duas contas que deveriam dar igual podem diferir em até 0,1 m², ou um bilionésimo da área quando
isso for maior. Se os números não fecharem entre si, o programa para e não mostra resultado.

Além das respostas à mão, os testes sorteiam retângulos em uma grade de 10 m e contam as células.
São 30 casos, com até três polígonos na AOI, doze na camada e classes sobrepostas. A contagem não
usa nada do código do cálculo. Ainda falta comparar um caso real no QGIS.

## Mapa

O mapa é desenhado no mesmo CRS do cálculo. O desenho ignora detalhes menores que 1/1500 da largura
do mapa, para abrir rápido. Os números vêm do cálculo e não do desenho.
