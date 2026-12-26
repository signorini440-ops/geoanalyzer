# Como os arquivos são conferidos

Vale para a Fase 1. As regras de cálculo entram aqui na Fase 2.

## O que impede o uso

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

## O que só gera aviso

- O arquivo declara outro CRS conhecido. O GeoJSON atual (RFC 7946) só prevê WGS84, mas arquivos
  antigos podem declarar. O programa usa o que está escrito e avisa.
- Parte dos dados está fora da região indicada para o CRS.
- Há altitude. Ela é descartada.
- Há feições sem classe. Campo nulo e texto em branco contam como sem classe.
- O campo de classe mistura texto e número.

## O que ele não percebe

- Latitude e longitude trocadas, quando os dois números cabem nos limites. No Brasil isso joga a área
  para o meio do oceano, então vale olhar o mapa.
- Um arquivo em metros com valores muito pequenos, que passam por graus.
- Polígonos sobrepostos. Isso é tratado na Fase 2.
