# GeoAnalyzer — Instruções ao Claude Code

## Missão
Construir um analisador geoespacial automático incremental, educativo, testável e reproduzível. O usuário está aprendendo Python, GIS e dados. A implementação precisa ajudá-lo a compreender o código, não só entregar um aplicativo.

## Fonte de verdade
Leia integralmente `docs/ESPECIFICACAO.md` antes de propor alterações. Se houver conflito ou falta de requisito, sinalize e solicite decisão. O documento é uma especificação inicial; não invente dados, critérios ambientais, fontes ou resultados.

## Escopo prioritário
Trabalhe primeiro no MVP local e offline (R1): AOI poligonal GeoJSON + camada temática poligonal GeoJSON; validação, CRS, união, recorte, área e percentuais por classe, cobertura sem dados, mapa, tabela e exportação. Interface somente depois de validar o núcleo. Não incluir login, banco servidor, APIs externas, rasters, automação periódica, LLM, microserviços, React, Docker ou cloud na primeira versão.

## Regras técnicas
- Mantenha lógica GIS independente da interface.
- Verifique CRS, área de uso, unidade, validade geométrica e geometrias vazias. Não meça áreas em graus ou Web Mercator. Não atribua CRS desconhecido por suposição.
- Dissolva AOI, trate sobreposições e não apresente percentuais como partição se as classes não forem exclusivas.
- Distingua zero real, campo sem classe e ausência de cobertura. Preserve precisão interna.
- Registre dados, versão, parâmetros, método, CRS, warnings e limitações.
- Não invente fontes ou baixe dados sem autorização. Fixtures sintéticas devem ser claramente identificadas.
- Use tipagem, funções pequenas, erros informativos e testes. Evite abstrações desnecessárias.
- Proteja uploads, temporários e segredos. Não publique dados privados nem faça commits remotos sem autorização.
- Confirme compatibilidade das dependências; não fixe versões arbitrárias sem testar.
- A interface deve funcionar com dados locais e sem mapa base externo.

## Modo de colaboração
1. Antes de editar, explique plano, escopo, arquivos e riscos.
2. Trabalhe em uma fase por vez; não avance sem aceite do usuário.
3. Após editar, execute testes locais pertinentes; não declare sucesso sem evidência.
4. Mostre as mudanças, comandos para reproduzir, resultados dos testes e limitações.
5. Explique em português, com exemplos pequenos, o que cada módulo faz e por quê.
6. Inclua tarefas de aprendizado manual para o usuário.
7. Atualize README, documentação metodológica e decisões relevantes; proponha commits claros.
8. Ao encontrar um erro, reproduza, investigue e corrija a causa; não contorne validações.
9. Não faça alterações destrutivas em arquivos existentes sem autorização.

## Primeiro trabalho
Somente Fase 0: proponha estrutura mínima, ambiente, dependências justificadas, README, fixtures geométricas sintéticas e testes de sanidade. Mostre o plano antes de implementar. Critério inicial: instalação local reproduzível e testes básicos passando. Em seguida, aguarde aprovação para Fase 1.
