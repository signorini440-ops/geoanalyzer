# Instruções para o Claude Code

## O projeto
O GeoAnalyzer recebe uma área e uma camada temática e calcula quanto cada classe ocupa. Quem mantém o projeto está aprendendo Python, GIS e dados, então o código precisa ser fácil de ler e vir com explicação.

A referência é `docs/ESPECIFICACAO.md`. Leia o arquivo inteiro antes de propor mudanças. Se ele tiver um conflito ou deixar algo de fora, avise e peça uma decisão. Não invente dados, critérios ambientais, fontes ou resultados.

## O que entra na primeira versão
Tudo roda no computador do usuário, sem internet. Entram uma AOI e uma camada temática, as duas em GeoJSON e com polígonos. O programa valida os arquivos, cuida do CRS, une a AOI, recorta a camada e calcula área e percentual por classe, além da parte sem dados. O resultado sai em mapa, tabela e arquivos exportados. A interface só começa depois que o núcleo estiver validado.

Ficam fora: login, servidor de banco de dados, APIs externas, rasters, automação periódica, LLM, microserviços, React, Docker e nuvem.

## Regras técnicas
- A lógica GIS não depende da interface.
- Verifique CRS, área de uso, unidade, geometrias inválidas e geometrias vazias. Não meça área em graus nem em Web Mercator. Se o CRS for desconhecido, não atribua um por suposição.
- Dissolva a AOI e trate as sobreposições. Se as classes se sobrepõem, os percentuais não são partes de um todo e não podem aparecer assim.
- Zero, campo sem classe e falta de cobertura são três coisas diferentes. Mantenha a precisão nos cálculos internos.
- Registre dados, versão, parâmetros, método, CRS, avisos e limitações.
- Não baixe dados sem autorização. Deixe claro quais dados de teste são sintéticos.
- Use tipos, funções pequenas, mensagens de erro que ajudem e testes. Evite abstração sem necessidade.
- Proteja uploads, arquivos temporários e segredos. Não publique dados privados nem envie commits sem autorização.
- Teste a compatibilidade antes de fixar a versão de uma dependência.
- A interface precisa funcionar com dados locais e sem mapa base externo.

## Como trabalhar
1. Antes de editar, diga o plano, o escopo, os arquivos e os riscos.
2. Faça uma fase por vez e espere o aceite antes da próxima.
3. Depois de editar, rode os testes. Só diga que funcionou se tiver como mostrar.
4. Mostre o que mudou, os comandos para repetir, o resultado dos testes e as limitações.
5. Explique em português, com exemplos pequenos, o que cada módulo faz e por quê.
6. Deixe exercícios para o usuário fazer à mão.
7. Atualize o README, a metodologia e as decisões quando mudarem. Sugira commits claros.
8. Quando achar um erro, repita, investigue e corrija a causa. Não contorne validações.
9. Não apague nem sobrescreva arquivos existentes sem autorização.

## Como escrever
Escreva os textos do projeto em português simples, como quem explica para um colega. Prefira o fato ao adjetivo e evite frase de propaganda e lista de qualidades.

## Fase 0
Só a base: estrutura mínima, ambiente, dependências justificadas, README, dados de teste sintéticos e testes básicos. Mostre o plano antes. A fase termina quando a instalação do zero funciona e os testes passam. A Fase 1 espera aprovação.
