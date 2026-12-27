# Plano

Cada fase é feita inteira e para no fim, à espera de revisão. Nenhuma rotina automática está ligada.

## Fase 0: a base

Nesta fase entram o projeto instalável, as áreas de teste e os testes. Leitura e validação ficam
para a Fase 1, e o cálculo para a Fase 2. As pastas da seção 9 da especificação vão aparecer
conforme forem usadas, para não haver módulo vazio.

Aprovada em 25/12/2026. A instalação do zero funcionou e os testes passaram em Python 3.12 e 3.13.

## Fase 1: ler e conferir

O programa lê a área e a camada temática e barra o que não serve. A meta da especificação é que
entrada ruim não gere resultado. Para isso, o cálculo da Fase 2 só vai aceitar uma camada que
passou pela conferência.

Um arquivo gerado para teste, com 20 mil polígonos e 17 MB, levou menos de 1 segundo e usou cerca
de 230 MB de memória. Os limites da especificação ficam como estão.

Aprovada em 25/12/2026.

## Fase 2: calcular

O programa une a área, recorta a camada e calcula hectares e percentuais por classe, a parte sem
dados e a sobreposição. As regras estão em [METHODOLOGY.md](METHODOLOGY.md).

Um teste com 20 mil polígonos levou menos de 2 segundos, da leitura ao resultado.

Aprovada em 25/12/2026.

## Fase 3: a tela

A tela tem três partes: arquivos, conferência e resultado. O resultado traz os totais, o mapa, a
tabela e o gráfico. Exportar fica para a Fase 4, e por isso ainda não há botão para salvar.

Foi testada no Chromium com o acesso à internet bloqueado, e nenhum pedido externo apareceu. Com
20 mil polígonos, o cálculo e o mapa levaram menos de 3 segundos.

Limitações: o botão de envio aparece em inglês ("Upload"), porque o texto é do Streamlit, e a tela
foi feita para computador, não para celular.

Aprovada em 27/12/2026.

## Fase 4: exportar e documentar

O resultado sai em tabela (CSV), mapa (GeoJSON) e ficha do cálculo (JSON), pela tela ou pelo terminal.
O formato de cada um está em [METHODOLOGY.md](METHODOLOGY.md). O README ganhou uma versão em inglês, e
o projeto passou para a versão 0.1.0.

Além dos testes, 150 mapas sorteados foram exportados e lidos de volta. Todos ficaram com polígonos
válidos e com a mesma área da tabela.

Aprovada em 27/12/2026. A comparação com o QGIS e o teste no
Windows ficaram para a etapa de publicação.

## Bibliotecas

- `geopandas` lê GeoJSON, troca o CRS, recorta e une.
- `shapely` e `pyproj` já vêm com ele, mas o código usa os dois diretamente.
- `streamlit` faz a tela e `plotly` faz o mapa e o gráfico. O cálculo funciona sem os dois.
- `pytest` roda os testes e `ruff` cuida do estilo. Só servem para desenvolver.

O `requirements-lock.txt` guarda as versões testadas. O Python mínimo é 3.12 por causa do pyproj
3.8 e do numpy 2.5.

## Problemas que já apareceram

Medidos no quadrado de teste, que tem 100 ha:

| Problema | Quanto pesa | Quando resolver |
|---|---|---|
| Um GeoJSON sem CRS é lido como WGS84, sem aviso | Um arquivo em metros entrou com longitude 333000 | Resolvido na Fase 1 |
| Gravar com poucas casas decimais muda a área | 25 m² a mais com 6 casas; 0,02 m² com 9 | Resolvido na Fase 4: nove casas, e a área é conferida |
| A projeção UTM deforma um pouco a área | 0,01% a menos aqui; na zona, de 0,08% a menos até 0,2% a mais | Resolvido na Fase 2: a diferença é medida em cada análise |
| Web Mercator aumenta a área | 19,6% a mais | A especificação já proíbe, e há um teste para isso |

## O que falta decidir

1. **Publicação.** A licença MIT está proposta. Abrir o repositório depende do responsável.

## Imagens de satélite

O portfólio precisa mostrar sensoriamento remoto, com mapas, matriz de confusão e acurácia. A
especificação deixa as imagens para a R3 e não fala em classificar imagens.

Decisão de 25/12/2026: depois das Fases 1 a 4, fazer um estudo pequeno de classificação com
Sentinel-2 e medir o acerto. R2, R4, R5 e o restante da R3 ficam para depois.

O estudo está em [estudo_satelite](../estudo_satelite/README.md). O modelo acertou 71% de 786 pontos
do interior de São Paulo que não tinha visto, e depois mapeou Rio Claro. Os hectares saíram do
GeoAnalyzer. O estudo usa a internet e bibliotecas próprias; o programa principal continua sem as duas
coisas. Aprovado em 27/12/2026.

## Preparar a publicação

Entram a licença, a comparação com o QGIS, os testes em Windows e o README para quem chega de fora. O
repositório continua privado até o responsável liberar.
