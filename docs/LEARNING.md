# Anotações de estudo

## Fase 0

**Ambiente virtual.** A pasta `.venv` guarda as bibliotecas deste projeto, separadas do resto do
computador. Se der problema, apague a pasta e instale de novo.

**Fixture.** É um dado pequeno, feito para teste, com resposta conhecida. Um quadrado de 1.000 m
por 1.000 m tem 1.000.000 m², ou 100 hectares. Se o programa der outro número, o erro é dele.

**CRS.** Diz a que lugar da Terra cada coordenada corresponde. O GeoJSON guarda graus, e não dá
para medir área em graus. Por isso os testes passam tudo para metros com `to_crs(31983)` antes de
usar `.area`.

**União e soma.** Duas áreas de 100 ha com 50 ha em comum somam 200, mas ocupam 150. A união conta
o pedaço em comum uma vez só.

### Exercício (uns 20 minutos)

1. Em `tests/fixtures/esperado.json`, mude a vegetação de `tema_disjunto` de 40 para 41. Rode os
   testes, leia o erro e desfaça.
2. Em `gerar.py`, crie `tema_faixa` com uma classe que vai de 0 a 250 m. Calcule os hectares no
   papel.
3. Rode `python tests/fixtures/gerar.py`, copie sua resposta para `esperado.json` e rode os testes
   de novo. O caso novo entra sozinho.

Resposta do item 2: 250 × 1.000 = 250.000 m², ou 25 ha. Sobram 75 ha sem cobertura.

## Fase 1

**Exceção.** É como uma função diz que não conseguiu fazer o trabalho. `load_vector` levanta
`ReadError` com a explicação, e quem chamou decide o que mostrar. Veja o `try` em
`examples/conferir.py`.

**Tipo.** Em `def class_fields(data: gpd.GeoDataFrame) -> list[str]`, dá para ler o que entra e o
que sai sem abrir a função.

**GeoDataFrame.** É uma tabela em que uma das colunas guarda geometrias. `data["classe"]` devolve
as classes e `data.is_valid` testa cada polígono.

**Atribuir CRS e transformar.** `set_crs` só cola uma etiqueta. `to_crs` refaz as coordenadas. Usar
o primeiro no lugar do segundo põe a área no lugar errado.

### Exercício (uns 30 minutos)

1. Rode `examples/conferir.py` com `aoi_invalida.geojson`. Em [geojson.io](https://geojson.io), abra
   o arquivo e ache o ponto onde o contorno se cruza.
2. Em `geoanalyzer/config.py`, mude `max_features` para 1 e confira `tema_disjunto.geojson` como se
   fosse a área. Leia a mensagem e desfaça.
3. Em `tests/test_validation.py`, escreva um teste com três feições em que uma tem a classe `""`.
   Quantas o aviso deve contar?

Resposta do item 3: uma, com a mensagem começando em "1 de 3 feições".

## Fase 2

**Interseção.** É o pedaço que duas formas têm em comum. O recorte da camada pela área é uma
interseção para cada polígono.

**Agrupar.** `aggregate_by_class` junta os polígonos da mesma classe em um dicionário e une cada
grupo. A união vem antes da área para não contar duas vezes o que se repete.

**Projeção e área.** Nenhum mapa plano mostra a Terra sem deformar. O UTM erra pouco dentro da zona
dele, e o Web Mercator erra cerca de 20% na altura de São Paulo.

**Conferir com outro método.** `tests/test_metrics.py` conta quadradinhos de 10 m em uma matriz. Se
dois caminhos bem diferentes chegam ao mesmo número, fica difícil os dois estarem errados.

### Exercício (uns 40 minutos)

1. Rode `examples/analisar.py` com `tema_sobreposto.geojson`. As classes somam 100%, mas ainda há 10%
   sem dados. Explique por quê.
2. Em `geoanalyzer/geo/vector.py`, troque `aoi.geometry.union_all()` por `aoi.geometry.iloc[0]`. Rode
   os testes, veja quais falham e desfaça.
3. Abra `aoi_quadrada.geojson` e `tema_disjunto.geojson` no QGIS. Meça a área de cada classe com
   `area(transform($geometry, 'EPSG:4326', 'EPSG:31983')) / 10000` e compare com o programa.

Resposta do item 1: 10 ha têm as duas classes ao mesmo tempo e entram na conta de cada uma. As
classes somam 100 ha, mas ocupam 90.

## Fase 3

**Separar tela e cálculo.** `app.py` pede os arquivos, chama `run_analysis` e mostra o que voltou.
Dá para trocar a tela inteira sem mexer em nenhuma conta. Um teste garante que o núcleo não importa
Streamlit nem Plotly.

**Estado.** O Streamlit roda `app.py` do começo ao fim a cada clique. O que precisa sobreviver de um
clique para o outro fica em `st.session_state`. O resultado é guardado com uma chave feita dos
arquivos e das opções. Se a chave muda, ele não aparece mais.

**Texto que vem de fora.** Um nome de classe pode conter Markdown ou HTML. `texto_markdown` e
`texto_plotly` fazem esse texto aparecer como foi escrito, sem virar link ou imagem.

### Exercício (uns 30 minutos)

1. Abra a tela com o exemplo e dê dois cliques em "Água" na legenda. Depois passe o mouse sobre o rio.
2. Em `geoanalyzer/ui/colors.py`, troque a ordem de duas cores em `CLASS_COLORS`. Veja o mapa e o
   gráfico mudarem juntos e desfaça.
3. Em `app.py`, na função `_tabela`, acrescente uma coluna "km²". Um hectare é 0,01 km².

Resposta do item 3: `"km²": numero(m2 / 1_000_000, 4)`.

## Fase 4

**Formato de arquivo.** CSV é texto com um separador entre as colunas. O computador não sabe qual é o
separador nem se o decimal é ponto ou vírgula, então quem grava escolhe e avisa.

**Codificação.** Um arquivo guarda bytes, e não letras. UTF-8 é a regra que liga os dois. Três bytes no
começo do CSV avisam o Excel de que ele é UTF-8. Sem isso, "Água" pode aparecer como "Ãgua".

**Ida e volta.** Os testes gravam o arquivo, leem de novo e comparam com o resultado. Um arquivo que
grava sem erro ainda pode estar errado.

**SHA-256.** É um código calculado do conteúdo do arquivo. Se uma letra muda, o código muda.

### Exercício (uns 30 minutos)

1. Rode `examples/analisar.py` com o exemplo e `outputs` no fim. Abra a tabela no Excel e o mapa no
   QGIS. No QGIS, pinte as feições pelo campo `rotulo`.
2. Em `geoanalyzer/io/export.py`, mude `COORDINATE_DECIMALS` para 6. Rode os testes, leia a mensagem
   do erro e desfaça.
3. Na função `_properties`, acrescente a área em km² ao mapa.

Resposta do item 3: `"area_km2": area_m2 / 1_000_000,`.

## Estudo com satélite

**Banda e refletância.** O satélite mede várias cores, e algumas o olho não vê. Cada cor é uma banda.
Refletância é a parte da luz que o chão devolveu, de 0 a 1.

**NDVI.** É a conta `(infravermelho - vermelho) / (infravermelho + vermelho)`. Planta viva devolve muito
infravermelho e pouco vermelho, então o valor chega perto de 1.

**Treino e teste.** O modelo aprende com uns pontos e é medido em outros. Se os dois grupos forem
vizinhos, a prova fica fácil demais. Por isso eles são separados por blocos.

**Matriz de confusão.** A tabela cruza a resposta certa com a do modelo. Ela mostra com quem cada classe
é confundida, o que um percentual só não conta.

### Exercício (uns 30 minutos)

1. Na matriz do relatório, some a linha de "Silvicultura" e calcule quanto o modelo encontrou.
2. Em `estudo_satelite/passo2_treinar.py`, mude `BLOCO_GRAUS` para 1.0 e rode o passo 2. Veja se o
   acerto muda e desfaça. Rode de novo para voltar aos arquivos originais.
3. Calcule o NDVI de um pixel com infravermelho 0,40 e vermelho 0,05.

Respostas: item 1, 54 / 86 = 63%; item 3, 0,35 / 0,45 = 0,78.
