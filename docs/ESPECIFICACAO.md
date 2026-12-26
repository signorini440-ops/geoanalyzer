# GeoAnalyzer — Especificação funcional e técnica
Versão 0.1 | Documento inicial de desenvolvimento | 24/12/2026

## 0. Como usar
Documento de referência para desenvolvimento incremental no Claude Code. É um projeto proposto, não um sistema já construído. Os nomes de tecnologias, limites e estimativas abaixo são decisões iniciais revisáveis. Não iniciar todas as etapas simultaneamente. Executar uma fase, validar, documentar e só então avançar. Antes de adotar qualquer fonte externa, confirmar documentação, cobertura, licença, disponibilidade, método e versão do dado.

## 1. Visão e proposta de valor
Construir um analisador geoespacial reutilizável para receber uma área de interesse (AOI), cruzar dados espaciais, calcular indicadores verificáveis, apresentar resultados em mapa e exportar uma análise auditável.
Público inicial: profissional/estudante de Engenharia Ambiental e GIS que possui uma área e camadas locais. Público posterior: consultorias, planejamento municipal, agro e pesquisa. Não se trata de certificador ambiental, parecer jurídico ou substituto de vistoria.
Problema central: reduzir tarefas manuais repetitivas de preparação, recorte, interseção, cálculo e organização de resultados sem perder rastreabilidade.
Benefício profissional: aprender Python, GeoPandas, SQL, PostGIS, processamento de rasters, testes, automação, API e interfaces conforme a maturidade.

## 2. Escopo e releases
### R0 — Fundação (sem interface)
- Repositório, ambiente virtual, estrutura, configuração, README e testes.
- Fixtures geométricas sintéticas com resultados previamente conhecidos.
- Núcleo Python independente de interface, banco ou internet.
### R1 — MVP local: diagnóstico vetorial
- Importar AOI poligonal e camada temática local em GeoJSON, com CRS conhecido.
- Validar, reprojetar, unir AOI, recortar camada temática, calcular área total/coberta e percentual por classe.
- Uma camada temática por execução e classe selecionada pelo usuário.
- Mostrar mapa, tabela, gráfico simples, metadados e avisos.
- Exportar CSV, GeoJSON (CRS de intercâmbio documentado) e JSON de metadados.
- Uso individual, local, sem login, banco de dados servidor, APIs externas ou cobrança.
### R2 — Ferramenta vetorial completa
- GeoPackage, shapefile ZIP com validação de arquivos, camadas múltiplas, seleção de município de uma base local, desenho da AOI.
- Pontos, linhas, buffers, cruzamentos, distâncias e sobreposições; escolha de parâmetros.
- Exportar GeoPackage, PDF e pacote reproduzível.
### R3 — Rasters e diagnóstico ambiental
- GeoTIFF, estatísticas zonais, classes raster, cobertura válida, NDVI em insumos adequados, comparações temporais.
- Catálogo de bases públicas versionadas, primeiro por importação local; conectores automáticos apenas quando estáveis e autorizados.
### R4 — Plataforma de dados
- PostgreSQL/PostGIS, projetos persistentes, consultas executadas no banco, catálogo, jobs, histórico, cache.
- API FastAPI, interface mais robusta se justificada, autorização/autenticação quando multiusuário.
### R5 — Automação e publicação
- ETL incremental, logs, observabilidade, atualização programada, publicação e demonstração com dados públicos ou sintéticos.
- Segurança de uploads, limites de uso, backups e procedimento de recuperação. Nenhum dado privado em repositório público.

## 3. Fluxo do usuário
1. Criar projeto (nome e finalidade opcionais no MVP).
2. Definir AOI: enviar GeoJSON no R1; posteriormente GPKG, SHP ZIP, desenho ou seleção de município.
3. Inspecionar prévia: tipo, CRS, número de elementos, extensão, áreas e alertas.
4. Adicionar camada temática, conferir atributos e selecionar campo de categoria.
5. Escolher tipo de análise, parâmetros (unidades, datas, distância, quando aplicável), e confirmar metodologia.
6. Sistema valida geometria, CRS, extensão e qualidade; bloqueia entradas incompatíveis com mensagem acionável.
7. Sistema reprojeta para análise, recorta, agrega e calcula dentro da AOI.
8. Apresenta resultado, mapa com camadas alternáveis, tabela, gráfico, cobertura e avisos.
9. Exporta resultados, parâmetros, data, fontes e metodologia.
10. Futuramente: guardar projeto, repetir análise com nova data e comparar históricos.

Estados: sem dados / validando / pronto / processando / concluído com avisos / concluído / erro recuperável. Nunca apresentar valores não calculados como resultados reais. Cancelamento e fila só após jobs assíncronos.

## 4. Requisitos funcionais detalhados
| ID | Requisito | Release | Aceite |
|---|---|---|---|
| F01 | Importar AOI poligonal GeoJSON | R1 | Polígono ou multipolígono não vazio legível; erro para tipo incompatível |
| F02 | Validar CRS e geometria | R1 | CRS confirmado; área não calculada em graus; inválidos tratados segundo regra explícita |
| F03 | Importar camada temática | R1 | Atributos legíveis, campo de classe selecionável, camada poligonal |
| F04 | Dissolver AOI e recortar | R1 | União evita contar sobreposição interna da AOI duas vezes |
| F05 | Indicadores | R1 | Área m², ha, km² e percentuais; cobertura sem dados explícita |
| F06 | Mapa | R1 | AOI e camada recortada com legenda; zoom ao resultado; mapa base opcional |
| F07 | Exportar | R1 | CSV, GeoJSON e metadados com parâmetros, fontes e unidades |
| F08 | Múltiplos formatos | R2 | GPKG com seleção da camada; SHP ZIP de arquivos esperados |
| F09 | Desenho/município | R2 | Área confirmada no mapa; município com ID e edição da base |
| F10 | Hidrografia | R2 | Linhas recortadas, extensão em km; pontos contados por regra de limite documentada |
| F11 | Buffer e sobreposição | R2 | Distância positiva e unidade conhecida; resultado recortado e identificado como cenário técnico |
| F12 | Rasters | R3 | NoData, resolução, CRS, cobertura e método de amostragem explicitados |
| F13 | Comparação temporal | R3 | Mesma AOI, classes e unidade comparáveis; diferenças e matriz de transição quando viável |
| F14 | Catálogo | R3 | Fonte, versão, data, licença, cobertura e método de ingestão |
| F15 | Persistência | R4 | Projeto e execução reabertos com parâmetros, arquivos, status e resultados |
| F16 | API | R4 | Contratos e erros estáveis documentados |
| F17 | Automação | R5 | Ingestão idempotente, registro de falhas, nova versão e atualização rastreável |

## 5. Regras geoespaciais e métodos
### 5.1 AOI e CRS
- GeoJSON padrão conforme convenção de coordenadas longitude/latitude WGS84; não presumir CRS de arquivo desconhecido ou alterado.
- GPKG e shapefile: ler CRS embutido/declarado e exigir confirmação ou rejeitar quando ausente.
- Não usar set_crs como substituto de transformação. Atribuir CRS somente quando origem comprovada; to_crs transforma.
- Rejeitar AOI vazia, geometria não poligonal, NaN, coordenadas impossíveis ou extensão incompatível. Geometria inválida: no MVP rejeitar com diagnóstico; futuramente opção de reparo, registrar alteração e diferença de área.
- Dissolver geometrias poligonais da AOI e preservar origem; não usar soma simples de áreas sobrepostas.
- Para AOI regional pequena, selecionar CRS projetado métrico apropriado com base na localização e área de uso; registrar EPSG e justificativa. Para regiões grandes/multizona, estratégia de área equivalente adequada ou cálculo geodésico validado. Não usar EPSG:3857 para medir áreas. Não calcular em graus.
- Exportar GeoJSON para intercâmbio em WGS84 quando apropriado. Guardar os resultados numéricos em unidades métricas e CRS de cálculo nos metadados.
- Arredondar só na apresentação. Não confundir resolução do dado com precisão da medida.

### 5.2 Análise vetorial temática
A = área da união da AOI.
C_i = união das geometrias recortadas pertencentes à categoria i.
Área_i = área(C_i).
Cobertura total = área(união de todos C_i).
Sem cobertura = A - cobertura total (tolerância numérica definida).
Percentual_i = 100 * Área_i / A.
Área_m² / 10.000 = hectares; Área_m² / 1.000.000 = km².
Se classes sobrepõem, registrar área de sobreposição; soma dos percentuais por classe pode exceder 100%. Não apresentar gráfico de composição como partição até resolver/documentar a sobreposição. Não redistribuir classes arbitrariamente. Para atributos nulos: categoria não classificada distinta da área sem cobertura.
Elementos de área zero (toque de borda) não contam área. Resultados vazios são válidos e devem ser distinguidos de erro.
Exemplo sintético exclusivo, sem sobreposição: AOI 100 ha, vegetação 40 ha (40%), agropecuária 50 ha (50%), sem cobertura 10 ha (10%).

### 5.3 Operações R2
- Interseção: manter parcela interna e atributos de origem relevantes.
- União e diferença: oferecer parâmetros e definir a finalidade.
- Comprimento de rios: recortar linhas, eliminar duplicações quando pertinente, usar CRS adequado; distinguir extensão cartografada de extensão real.
- Pontos: definir se limite conta (ex. covers) e apresentar contagem/área.
- Buffer: distância explícita em metros, em projeção adequada; unir buffers quando objetivo é área única; recortar na AOI; cenário parametrizado, não delimitação legal de APP por si só.
- Proximidade: menor distância a uma feição, nunca distância rodoviária/tempo; para análises amplas, método geodésico validado.
- Densidade: número ou comprimento / área AOI em km²; unidade visível.
- Relatório de feições: quantidade, classes, cobertura, extensão e limitações.

### 5.4 Rasters R3
- Entrada GeoTIFF e máscara AOI reprojetada para CRS apropriado.
- Dados categóricos: nearest-neighbor se reamostrar; justificar resolução, regra centro de pixel ou interseção ponderada.
- Dados contínuos: estatísticas mín, máx, média, mediana opcional, desvio e quantidade válida. Método de reamostragem escolhido de acordo com semântica.
- Registrar tamanho de pixel e resolução original; área de pixel deve usar unidade métrica/área correta. Para CRS geográfico, não multiplicar graus. NoData e fora da extensão separados de valor zero.
- Cobertura válida por área, pixels válidos, pixels mascarados, ressalva para AOIs pequenas e bordas.
- NDVI = (NIR - Red)/(NIR + Red), somente com bandas e escalas apropriadas, máscara de nuvem/sombra e exclusão de denominador zero.
- Comparação temporal: mesmas classes harmonizadas, mesma AOI, períodos claros, resolução e grades compatíveis para transições; registrar diferenças de sensores/metodologia.
- Rasterizar feições apenas quando necessário, preservando critérios e resolução.

## 6. Dados e catálogo
Fontes candidatas a confirmar antes de integração. No MVP, não depender de API externa.
| Fonte/camada | Aplicação planejada | Cuidado |
|---|---|---|
| IBGE, malhas territoriais | Seleção municipal | Ano, código do município, limites e CRS |
| ANA/SNIRH, bases hidrográficas | Cursos d'água e bacias | Escala, hierarquia, completude |
| MapBiomas | Cobertura e uso da terra | Coleção, ano, classes, licença e resolução |
| INPE/Programa Queimadas | Focos de calor | Registros pontuais não equivalem a área queimada |
| INPE/PRODES | Desmatamento onde cobertura adequada | Período, bioma, metodologia e limitações |
| Sentinel/Landsat | Sensoriamento remoto | Resolução, bandas, data, nuvens e processamento |
| CAR, quando acesso autorizado | Cruzamento cadastral | Dados declaratórios, qualidade, privacidade, limites de uso |
| Modelos digitais de elevação | Altitude e declividade | Unidade, resolução e referência vertical |
Não coletar identificadores privados; preferir dados agregados ou públicos licenciados. Cada item do catálogo deve incluir provider, dataset_id, version, license, source_url, acquired_at, reference_period, coverage, CRS, resolution/scale, checksum, local_path/storage_uri, class_dictionary e limitations. Conectores devem respeitar autorizações, limites, termos e falhas; nunca inventar URL ou dado.

## 7. UX e interface
Tela A — entrada: projeto/área, botão de upload, tipo aceito, tamanho máximo, demonstração sintética.
Tela B — inspeção: prévia do mapa, sistema de coordenadas, extensão, número de feições, validação, seleção do campo de classes.
Tela C — configuração: análise disponível, parâmetros, camada(s), unidades, metodologia resumida, execução.
Tela D — resultados: área total, coberta e sem cobertura; tabela com classe/área/percentual; gráfico quando dados são mutuamente exclusivos; mapa com zoom e legenda; alertas, fontes e data.
Tela E — exportação: CSV, GeoJSON, metadados; posteriormente PDF e GeoPackage.
Interface inicial clara, em português, responsiva para desktop; mapa visível sem depender de imagens externas. Mapas base opcionais conforme serviço/licença/atribuição. Estados vazios e mensagens de erro úteis. Não mostrar medidores ou botões fictícios.
Relatório: identificação, objetivo, mapa/escala/legenda/norte quando apropriado, dados utilizados, metodologia, indicadores, limitações e anexos técnicos. Resultados demonstrativos rotulados como sintéticos.

## 8. Arquitetura
### MVP
- Python em ambiente virtual, versão compatível escolhida e testada.
- GeoPandas, Shapely, PyProj, Pandas, Pyogrio/Fiona conforme compatibilidade; pytest.
- Streamlit para protótipo local; Folium/Leaflet (ou componente equivalente testado) para mapa; Plotly ou visual nativo simples.
- Núcleo sem dependência de Streamlit: funções de leitura, validação, projeção, overlay, agregação e exportação.
- Armazenamento: pasta temporária de cada execução, arquivos locais; nenhuma publicação automática.
- Configuração de limites, logging sem conteúdo sensível, dependências travadas e documentação.
### Evolução
- Rasterio (R3), PostGIS + PostgreSQL (R4), SQLAlchemy/driver apropriado, FastAPI e worker se processamento assíncrono realmente necessário.
- Frontend React/TypeScript + Leaflet/MapLibre opcional posterior, não obrigatório no MVP. Implementar API antes de separar frontend.
- Nuvem, Docker, object storage e orquestração somente após protótipo validado e justificativa.
### Fluxo de dados
Ingestão -> validação -> normalização -> seleção de CRS -> processamento -> cálculo -> controle de qualidade -> saída -> visualização -> exportação. Falhas devem interromper o resultado que depende delas; estado de erro registrado.

## 9. Estrutura de repositório proposta
```
geoanalyzer/
  CLAUDE.md
  README.md
  pyproject.toml
  .gitignore
  .env.example
  app.py
  geoanalyzer/
    __init__.py
    models.py
    exceptions.py
    config.py
    io/
      vector.py
      export.py
    geo/
      validate.py
      crs.py
      vector.py
      metrics.py
    services/
      analysis.py
    ui/
      map_view.py
      charts.py
  tests/
    fixtures/
    test_validation.py
    test_crs.py
    test_overlay.py
    test_metrics.py
    test_exports.py
    test_analysis.py
  docs/
    ESPECIFICACAO.md
    METHODOLOGY.md
    DECISIONS.md
    DATA_CATALOG.md
  examples/
  data/
    .gitkeep
  outputs/
    .gitkeep
```
Adicionar módulos raster/db/api somente quando fase correspondente começar. Não versionar dados privados, credenciais, dependências locais nem saídas volumosas. Fixtures sintéticas são versionadas.

## 10. Contratos do núcleo
Proposta de modelos tipados (dataclass/Pydantic conforme necessidade):
- AnalysisRequest: aoi_path, theme_path, class_field, analysis_type, optional target_crs, parameters, source_metadata.
- ValidatedLayer: GeoDataFrame, original_crs, geometry_type, feature_count, warnings.
- AnalysisResult: run_id, aoi_area_m2, covered_area_m2, uncovered_area_m2, overlap_area_m2, rows, clipped_geometries, calc_crs, provenance, warnings, elapsed_seconds.
- ClassMetric: class_id, label, area_m2, area_ha, percent_of_aoi, count_optional.
- Provenance: input filenames/IDs e hashes, source/version/date/license quando conhecidas, selected field, CRS original/cálculo, método, versao do código, timestamp UTC, params, warnings.
Funções propostas: load_vector; validate_aoi; validate_theme; choose_analysis_crs; reproject; dissolve_aoi; clip_theme; aggregate_by_class; compute_metrics; run_analysis; export_results.
Cada função tem responsabilidade única, entradas/saídas documentadas e teste. Não acoplar cálculo ao mapa.

## 11. Banco de dados posterior (R4)
Tabelas propostas: projects, datasets, dataset_versions, areas_of_interest, analysis_runs, analysis_metrics, result_artifacts, job_logs. Separar usuário/organização quando houver multiusuário.
- IDs UUID, FKs, timestamps, hashes, status, versão e parâmetros JSON quando adequado.
- Geometria AOI e dados vetoriais com SRID conhecido, índices GiST apropriados.
- ST_Intersects para candidatos, ST_Intersection para recorte, ST_Union ou método de união para evitar duplicatas, ST_Transform e cálculo métrico comprovado.
- Evitar comparação entre SRIDs, não confiar no SRID se origem não confirmada; medir desempenho e validar resultados contra o núcleo.
- Migrações versionadas, restrições de integridade, operações transacionais, backups.
- Não armazenar rasters no banco por padrão sem medir trade-offs; catálogo pode referenciar arquivos/object storage.

## 12. API posterior (R4)
Endpoints propostos: POST /projects, POST /projects/{id}/areas, POST /datasets, POST /analyses, GET /analyses/{id}, GET /analyses/{id}/metrics, GET /analyses/{id}/artifacts. Contratos JSON, validação de esquemas, códigos de erro, paginação; autorizações se multiusuário. Execução longa vira job somente com mecanismo e retry adequados. Não expor caminho local, token ou stack trace ao cliente.

## 13. Segurança, qualidade e desempenho
- Upload allowlist; limitar tamanho, número de feições, duração, extensão e recursos. Valores provisórios R1: 20 MB por GeoJSON e 20 mil feições, baixar limites se testes locais exigirem; são metas de proteção, não promessa de desempenho.
- SHP ZIP posterior: limitar expansão, recusar arquivos fora do diretório, nomes suspeitos e conteúdo não esperado; extrair em temporário isolado.
- Arquivos temporários isolados por execução, cleanup; sem shell em função de upload, sem execução de conteúdo fornecido.
- Não mostrar dados privados em logs, usar .env fora do Git, nenhum segredo no README.
- Dados de fontes externas: hash e versão; tentativas limitadas; falha não pode gerar dado inventado.
- Índice espacial, recorte prévio, operações em lote e cache por hash quando necessário. Medir tempo/memória em casos pequeno/médio/grande; não supor que uma base nacional caiba na RAM.
- Testes: cobertura dos caminhos críticos e regressões; não tratar uma porcentagem global de cobertura como garantia de precisão.
- Acessibilidade: contraste, rótulos, navegação, alertas não só por cor, legenda consistente.
- Reprodutibilidade: mesma entrada/versão/parâmetros produz métricas equivalentes dentro da tolerância documentada.

## 14. Plano de testes e aceite
T01 AOI 1.000 x 1.000 m em CRS métrico apropriado: 1.000.000 m², 100 ha, 1 km².
T02 Cobertura disjunta de 40+50 ha: 90 ha cobertos, 10 ha sem cobertura, 40% + 50%.
T03 Classes sobrepostas: união <= AOI; alerta; soma classes pode ultrapassar cobertura.
T04 AOIs sobrepostas: união e não soma.
T05 Camada externa/sem interseção: zero coberto e 100% sem cobertura.
T06 AOI inválida, ausente ou não poligonal: diagnóstico e bloqueio.
T07 CRS desconhecido/incompatível: bloquear; reprojeção validada comparando referência.
T08 Campo nulo: categoria não classificada separada.
T09 Limite de feição e classes vazias: comportamento documentado.
T10 GeoJSON/CSV/JSON exportados podem ser lidos; valores consistentes com UI; encoding UTF-8.
T11 Casos contagem de pontos/linhas e buffers na R2; comparação controle manual QGIS.
T12 Raster na R3: matriz pequena conhecida, NoData, resolução, bordas; comparação com cálculo manual e QGIS apropriado.
T13 Upload malformado, arquivo excedente, aviso, limpeza.
T14 Performance: benchmark documentado (hardware/fixture/tempo/uso de memória).
T15 Reprodutibilidade: execução repetida; metadados e versão.
Aceite R1: todos testes críticos passam; demonstração reproduzível offline; um caso sintético validado manualmente; exportação; README de instalação e limitações; nenhuma dependência de API externa; mapa e métricas coerentes. Comprovar em QGIS pelo menos um caso real não sensível antes da divulgação profissional.

## 15. Roadmap, esforço e gates
Estimativas de horas de trabalho ativo incluindo aprendizado e revisão, não garantia. O plano original reserva 2 h/semana ao portfólio; para acelerar, 5–6 h/semana dedicadas ao projeto seriam mais realistas.
| Fase | Horas estimadas | Entrega | Gate |
|---|---:|---|---|
| 0 | 3–5 | Requisitos, repo, ambiente e fixtures | Instalação e testes básicos |
| 1 | 6–10 | Leitura e validação | Entradas ruins não geram resultado |
| 2 | 8–14 | Overlay, CRS, métricas | Valores conhecidos e sobreposição |
| 3 | 7–12 | Interface local e mapa | Fluxo ponta a ponta |
| 4 | 6–10 | Exportação, testes e documentação | MVP publicável |
| 5 | 15–25 | Vetores avançados e fontes locais | R2 |
| 6 | 20–35 | Rasters e temporal | R3 |
| 7 | 25–40 | Banco e API | R4 |
| 8 | 20–35 | ETL, publicação e segurança | R5 |
MVP: 30–51 h (~5–9 semanas a 6h/semana; 15–26 semanas a 2h/semana). Projeto evoluído: 110–186 h (~19–31 semanas a 6h/semana). Estimativas podem crescer com dados complexos, erros de dependências e aprendizado. Não sacrificar qualidade por prazo.
Definição de pronto de cada fase: teste automatizado + demonstração + documentação + commit revisado pelo usuário. Não antecipar R3/R4 antes de validar R1.

## 16. Aprendizado em cada fase
F0: ambiente, git, arquivos e dependências.
F1: tipos, funções, exceções, GeoDataFrames e CRS.
F2: algoritmos, interseção, agrupamento, área e percentuais.
F3: interface, estado, separação núcleo/UI, visualização.
F4: testes, exportação, metadados e README bilingue.
F5: análise espacial avançada e catálogo.
F6: raster, transformações, estatística e comparações.
F7: SQL, índices, PostGIS, API e persistência.
F8: ETL, observabilidade, automatização, deploy.
Após cada fase, explicar o código em linguagem simples, registrar o que aprendeu e fazer alteração curta manualmente. Não permitir que Claude Code esconda decisões ou invente testes.

## 17. Portfólio
README em português e inglês, demo com dados sintéticos/públicos licenciados, diagrama, metodologia, como reproduzir, limitações, resultados testados, screenshots reais, instruções de execução. Publicar sem dados confidenciais; código e licença escolhidos conscientemente. Evidenciar contribuições próprias, testes, comparações com QGIS e documentação das decisões. GitHub Releases por versão.
Métricas de projeto: tempo de execução em benchmark, diferença entre resultado manual e automático, número de testes críticos, quantidade de formatos/operações realmente testados e tempo operacional economizado em comparação demonstrada. Não anunciar ganhos não medidos.

## 18. Primeira sessão no Claude Code
1. Criar pasta vazia geoanalyzer e copiar este documento para docs/ESPECIFICACAO.md; copiar CLAUDE.md para a raiz.
2. Abrir a pasta no Claude Code. Pedir análise em modo planejamento antes de quaisquer alterações.
3. Solicitar exclusivamente Fase 0: estrutura mínima, dependências justificadas, .gitignore, README inicial, fixtures sintéticas e testes mínimos; não desenvolver interface nem banco.
4. Verificar ambiente, ler diffs, executar comandos e testes; revisar o relatório de alterações.
5. Pedir Fase 1 somente após validar Fase 0; interromper se houver decisão de CRS/dados não resolvida.
Prompt recomendado: "Leia CLAUDE.md e docs/ESPECIFICACAO.md integralmente. Proponha o plano da Fase 0 e liste decisões, dependências, arquivos e testes. Mantenha o escopo offline e vetorial. Após minha aprovação implemente apenas Fase 0, execute testes, explique mudanças e mostre instruções de execução. Não use credenciais nem dados externos; não prossiga automaticamente à próxima fase."
