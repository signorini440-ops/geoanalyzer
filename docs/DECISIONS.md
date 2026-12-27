# Decisões

## Rumo do projeto

Estas foram minhas.

| Data | Decisão | Por quê |
|---|---|---|
| 25/12/2026 | Fazer uma etapa por vez e só seguir depois de aprovar a anterior | Ter tempo de revisar e aprender |
| 25/12/2026 | Incluir um estudo com satélite logo depois da primeira versão | É a área em que quero trabalhar |
| 27/12/2026 | Revisar tudo antes de publicar | Achar e corrigir erros antes de mostrar o projeto |
| 27/12/2026 | Abrir o repositório, com licença MIT | Qualquer pessoa pode conferir e usar |

## Escolhas técnicas

Foram propostas pela IA durante o desenvolvimento e entraram com a aprovação de cada etapa. Ficaram
aqui as que mudam o resultado.

| Escolha | Por quê |
|---|---|
| Respostas dos testes calculadas à mão | Se o código gerasse as respostas, o mesmo erro estaria nos dois lados |
| Arquivo sem CRS conhecido é recusado | Adivinhar o CRS põe a área no lugar errado |
| Cálculo em UTM dentro de uma zona, e em projeção que preserva área no resto | A diferença para o terreno fica pequena e registrada |
| Web Mercator é recusado sempre | Na altura de São Paulo ele aumenta a área em cerca de 20% |
| Com classes sobrepostas, o gráfico some | A soma passaria da parte coberta e enganaria. Até 0,01% da área, ele aparece com aviso |
| Pontos do MapBiomas como referência | Foram vistos por três analistas e não saem de outro modelo |
| Sete quadros do Sentinel-2, e não só Rio Claro | O município tem apenas sete pontos conferidos |
| Teste em blocos de 0,25 grau | Pontos vizinhos se parecem; separar por bloco evita um acerto inflado |
| Modelo fixado antes de ver o acerto | Ajustar olhando o teste melhora o número sem melhorar o mapa |
| Rio Claro medido na zona 23S | É a do município. A zona da imagem aumentava as áreas em 0,2% |
