# Decisões

## Rumo do projeto

Decisões do autor.

| Data | Decisão | Por quê |
|---|---|---|
| 25/12/2026 | Fazer uma etapa por vez e só seguir depois de aprovar a anterior | Ter tempo de revisar e aprender |
| 25/12/2026 | Incluir um estudo com satélite logo depois da primeira versão | Área de interesse profissional |
| 27/12/2026 | Revisar tudo antes de publicar | Achar e corrigir erros antes de mostrar o projeto |
| 27/12/2026 | Abrir o repositório, com licença MIT | Usar como portfólio |

## Escolhas técnicas

Propostas pela IA e aprovadas junto com cada etapa. Estão listadas só as que afetam o resultado.

| Escolha | Por quê |
|---|---|
| Respostas dos testes calculadas à mão | Se o próprio código gerasse as respostas, um erro passaria despercebido |
| Arquivo sem CRS conhecido é recusado | Supor o CRS pode deslocar a área e mudar o cálculo |
| Cálculo em UTM dentro de uma zona, e em projeção que preserva área no resto | A diferença para o terreno fica pequena e registrada |
| Web Mercator é recusado sempre | Na altura de São Paulo ele aumenta a área em cerca de 20% |
| Sem gráfico quando há classes sobrepostas | A soma passaria da área coberta. Até 0,01% da área, aparece com aviso |
| Pontos do MapBiomas como referência | Interpretação visual feita por três analistas |
| Sete quadros do Sentinel-2, e não só Rio Claro | O município tem apenas sete pontos conferidos |
| Teste em blocos de 0,25 grau | Pontos vizinhos são parecidos e inflariam a acurácia |
| Parâmetros do modelo definidos antes da validação | Ajustar pelo resultado do teste inflaria a acurácia |
| Rio Claro medido na zona 23S | É a zona do município. A das imagens aumentava as áreas em 0,2% |
