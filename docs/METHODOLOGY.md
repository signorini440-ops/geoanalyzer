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
de 1%, o cálculo para. O Web Mercator é recusado sempre, porque perto do equador ele deforma menos de
1% e passaria nessa conta.

Dentro de uma zona UTM a diferença chega a 0,2%. No quadrado de teste, os 100 ha da projeção são
100,01 ha no terreno. Os percentuais quase não mudam.

O GeoJSON liga dois pontos com uma reta em graus, que vira curva em metros. Por isso arestas com
mais de 50 m ganham pontos no meio antes da projeção. Em áreas grandes esse limite sobe, até 1 km, para
a conta não ficar lenta. O mesmo vale quando o arquivo
já está em metros e o cálculo usa outra projeção. Sem isso, um lado comprido não encosta nos vizinhos
que têm cantos em outros pontos, e a conta acusa um vão que não existe.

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
  classe vale. O gráfico só aparece se a sobreposição for de até 0,01% da área, com um aviso. Mapas
  gravados com poucas casas decimais quase sempre têm sobras assim.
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
usa nada do código do cálculo. O mapa de Rio Claro também foi
medido no QGIS 3.34, com `estudo_satelite/conferir_qgis.py`. A maior diferença em uma classe foi de 0,1
hectare em 16.594. No município inteiro foi de 0,18 hectare, porque o GeoAnalyzer põe pontos no meio das
linhas longas antes de trocar de projeção e o QGIS troca só os cantos.

## Arquivos exportados

Os três arquivos de uma análise têm o mesmo código no nome.

**Tabela (CSV).** Usa ponto e vírgula entre as colunas e vírgula nos decimais, como o Excel em
português espera. A coluna `tipo` separa as classes das linhas que o programa acrescenta: `coberto`,
`sem_dados`, `sobreposicao` e `total`. Não some a coluna inteira. Para o total, use a linha `total`.
Um nome de classe que começa com `=`, `+`, `-` ou `@` ganha um apóstrofo na frente, para a planilha
não tratar o nome como fórmula. A tabela arredonda m² em duas casas.

**Mapa (GeoJSON).** Está em WGS84, como manda a norma, com nove casas decimais, cerca de 0,1 mm. Lados
retos ganham um ponto a cada 100 m para continuar no lugar em graus. Antes de entregar o arquivo, o
programa mede o mapa pronto e compara com a tabela. A diferença aceita é de 0,1 m² mais 1 mm para
cada metro de contorno. Classe com área zero aparece só na tabela.

**Ficha (JSON).** Traz os números sem arredondar, o CRS, a tolerância, os avisos, as versões das
bibliotecas e o SHA-256 dos dois arquivos de entrada. O SHA-256 é um código calculado do conteúdo: se
o arquivo mudar, o código muda. A fonte dos dados só aparece se for preenchida.

## Desempenho

Medido em 27/12/2026 no Linux, com 4 núcleos, 16 GB de memória e Python 3.13. A camada tinha 19.800
polígonos sintéticos e sete classes.

| Etapa | Tempo |
|---|---|
| Ler, conferir e calcular | 1,9 s |
| Gerar os três arquivos | 1,6 s |

O programa usou no máximo 318 MB de memória, contando a criação da camada de teste.

## Mapa

O mapa é desenhado no mesmo CRS do cálculo. O desenho ignora detalhes menores que 1/1500 da largura
do mapa, para abrir rápido. Os números vêm do cálculo e não do desenho.
