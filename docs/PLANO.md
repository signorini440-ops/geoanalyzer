# Plano da Fase 0 e próximos passos

Ritmo escolhido pelo responsável: cada fase é feita inteira e o trabalho para no fim dela, à
espera de revisão. Nenhuma rotina automática está ligada.

## Escopo da Fase 0

Entrega: projeto instalável, fixtures sintéticas com resultado conhecido e testes passando.
Fora: leitura e validação (Fase 1), cálculo no núcleo (Fase 2), interface, banco e rasters.

A estrutura da seção 9 da especificação será criada aos poucos. Módulos e pastas vazios não
entram antes da fase que os usa. `.env.example` também espera: ainda não há configuração.

## Dependências

| Pacote | Por que está aqui |
|---|---|
| geopandas | Lê GeoJSON, transforma CRS, recorta e une |
| shapely | Geometria; importado diretamente |
| pyproj | CRS; importado diretamente |
| pytest (dev) | Testes |
| ruff (dev) | Estilo e erros comuns, em uma ferramenta só |

`requirements-lock.txt` fixa as versões que foram testadas. O mínimo é Python 3.12 porque pyproj
3.8 e numpy 2.5 o exigem. Streamlit 1.69 e Folium 1.0, da Fase 3, instalam junto sem conflito;
não foram adicionados.

## Riscos medidos nesta fase

| Risco | Medição na AOI de 100 ha | O que fazer |
|---|---|---|
| GeoJSON sem CRS é lido como WGS84, sem aviso | Arquivo em metros aceito com longitude 333000 | Fase 1: checar o arquivo bruto e os limites das coordenadas |
| Poucas casas decimais mudam a área | 6 casas: +25 m²; 9 casas: +0,02 m² | Fase 4: definir a precisão da exportação |
| A projeção UTM deforma um pouco a área | −0,01% aqui; de −0,08% a +0,2% dentro da zona | Fase 2: escolher o CRS e registrar a diferença |
| Web Mercator infla a área | +19,6% | Proibido pela especificação; há teste |

## Decisões em aberto

1. **CRS de cálculo (antes da Fase 2).** Recomendação: SIRGAS 2000 / UTM da zona para AOI dentro
   de uma zona, e Brazil Albers (EPSG:10857), de área equivalente, para as demais.
2. **Tolerância numérica (antes da Fase 2).** Os testes usam 0,1 m². Recomendação: manter.
3. **Repositório e licença.** Recomendação: repositório privado agora, público quando o MVP
   passar, licença MIT.
4. **Imagens de satélite.** Ver abaixo.

## Diferença entre o objetivo do portfólio e a especificação

O objetivo do projeto pede sensoriamento remoto, com mapas, matriz de confusão e acurácia. Na
especificação, imagens só entram na R3, e nem ali há classificação de imagens ou matriz de
confusão. Seguindo a ordem atual, elas só viriam depois de toda a R2.

Recomendação: terminar o MVP (Fases 1 a 4) e, em seguida, antecipar um recorte pequeno da R3 com
um estudo de classificação Sentinel-2 validado. R2, R4 e R5 ficariam para depois. Isso respeita a
regra de não começar a R3 antes de validar a R1. **Não decidido: nada muda sem o responsável.**

## Critério de pronto da Fase 0

- [x] Instalação do zero seguindo o README
- [x] Testes passando em Python 3.12 e 3.13
- [ ] Revisão do responsável
