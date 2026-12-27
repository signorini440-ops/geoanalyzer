# Decisões

As técnicas podem ser revistas a qualquer momento. As demais são do responsável pelo projeto.

| Data | O que ficou decidido | Por quê | Tipo |
|---|---|---|---|
| 25/12/2026 | Parar no fim de cada fase, sem rotina diária | Dar tempo de revisar e aprender | Responsável |
| 25/12/2026 | Python 3.12 ou mais novo, com versões fixas | pyproj 3.8 e numpy 2.5 pedem isso | Técnica |
| 25/12/2026 | Respostas dos testes calculadas à mão | Se o código gerasse as respostas, o mesmo erro estaria nos dois lados | Técnica |
| 25/12/2026 | Áreas de teste desenhadas em EPSG:31983 e gravadas em WGS84, com 10 casas | A conta em metros fica redonda e o arquivo segue o padrão GeoJSON | Técnica |
| 25/12/2026 | Estudo com satélite logo depois da primeira versão, antes da R2 | O portfólio precisa mostrar sensoriamento remoto | Responsável |
| 25/12/2026 | Repositório privado no GitHub | Guardar o histórico e facilitar a revisão | Responsável |
| 25/12/2026 | Textos reescritos em linguagem mais natural | Os anteriores soavam artificiais | Responsável |
| 25/12/2026 | Fase 0 aprovada | Base testada e textos revistos | Responsável |
| 25/12/2026 | O GeoJSON é aberto como JSON, sem o leitor do GeoPandas | Aquele leitor assume WGS84 sem avisar quando falta o CRS | Técnica |
| 25/12/2026 | CRS antigo, declarado no arquivo e conhecido, é aceito com aviso | O arquivo diz qual é; ninguém está supondo | Técnica |
| 25/12/2026 | Texto em branco conta como sem classe | Um espaço não é nome de classe | Técnica |
| 25/12/2026 | Fase 1 aprovada | Conferência testada | Responsável |
| 25/12/2026 | Cálculo em UTM dentro de uma zona e em projeção que preserva área no resto | É o que a especificação pede, e a diferença para o terreno fica registrada | Técnica |
| 25/12/2026 | Tolerância de 0,1 m² | Fica bem abaixo do que os dados conseguem medir | Técnica |
| 25/12/2026 | Projeção que muda a área em mais de 1% é recusada | Evita Web Mercator e escolhas erradas | Técnica |
| 25/12/2026 | Classe sem área na AOI aparece com zero | Mostra que ela foi procurada e não estava lá | Técnica |
| 25/12/2026 | Fase 2 aprovada | Contas conferidas por dois caminhos | Responsável |
| 25/12/2026 | Mapa em Plotly, e não em Folium | O Folium busca partes dele na internet, e a tela precisa abrir sem rede | Técnica |
| 25/12/2026 | Até cinco cores; as classes menores vão juntas em "Outras classes" | Com seis ou mais, algumas cores se confundem para quem tem daltonismo. A tabela mostra todas | Técnica |
| 25/12/2026 | Com classes sobrepostas não há gráfico | A soma passa da parte coberta e o gráfico enganaria | Técnica |
| 25/12/2026 | Mudar um arquivo ou uma opção apaga o resultado da tela | Evita ler um número que já não vale | Técnica |
| 27/12/2026 | Fase 3 aprovada | Tela testada sem internet | Responsável |
| 27/12/2026 | CSV com ponto e vírgula e vírgula decimal | Abre direto no Excel em português. Quem usa pandas informa `sep=";", decimal=","` | Técnica |
| 27/12/2026 | Mapa exportado com uma feição por classe, em WGS84 e nove casas | Repete a tabela, segue a norma e muda menos de 0,1 mm | Técnica |
| 27/12/2026 | O mapa pronto é medido de novo antes de sair | Trocar de projeção e arredondar poderia mudar a área sem ninguém ver | Técnica |
| 27/12/2026 | Gravar nunca substitui um arquivo existente | Evita perder um resultado antigo | Técnica |
| 27/12/2026 | Cada fase vem com uma aula detalhada | Aprender com o projeto | Responsável |
| 27/12/2026 | Fase 4 aprovada e início do estudo com satélite | Exportação testada | Responsável |
| 27/12/2026 | Estudo em pasta própria, com bibliotecas à parte | O programa principal continua pequeno e sem internet | Técnica |
| 27/12/2026 | Região de sete quadros no interior de São Paulo, ano de 2022 | Um município só tem poucos pontos conferidos: Rio Claro tem sete | Técnica |
| 27/12/2026 | Pontos do MapBiomas como referência | São vistos por três analistas, livres para uso com citação, e não saem de outro modelo | Técnica |
| 27/12/2026 | Teste em blocos de 0,25 grau | Pontos vizinhos se parecem; separar por bloco evita um acerto inflado | Técnica |
| 27/12/2026 | Modelo fixado antes de ver o acerto, sem ajuste depois | Ajustar olhando o teste melhora o número sem melhorar o mapa | Técnica |
| 27/12/2026 | O desconto de 1000 é decidido pela imagem, e não pelo aviso do catálogo | O aviso está errado em uma das 77 cenas | Técnica |
| 27/12/2026 | Estudo com satélite aprovado e publicação em preparo | O portfólio já tem mapa e medida de acerto | Responsável |
| 27/12/2026 | Testes automáticos no GitHub, em Linux e Windows | Não havia computador com Windows para testar. Rodam só quando o código muda | Técnica |
| 27/12/2026 | Revisão completa antes de publicar | Achar e corrigir erros antes de mostrar o projeto | Responsável |
| 27/12/2026 | Lados compridos ganham pontos antes da troca de projeção | Sem eles aparecia um vão falso entre vizinhos | Técnica |
| 27/12/2026 | Web Mercator é recusado pelo nome, e não só pela deformação | Perto do equador ele deforma menos de 1% e passava | Técnica |
| 27/12/2026 | Rio Claro medido na zona 23S, que é a do município | A zona da imagem aumentava as áreas em 0,2% | Técnica |
| 27/12/2026 | Com sobreposição de até 0,01% da área, o gráfico aparece com aviso | Mapas arredondados quase sempre têm sobras de poucos m², que não mudam as barras | Técnica |
| 27/12/2026 | Repositório aberto ao público, com licença MIT | O portfólio está pronto para ser visto | Responsável |
