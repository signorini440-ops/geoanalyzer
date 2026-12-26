# GeoAnalyzer — Agenda de desenvolvimento automático e melhoria contínua
Versão inicial proposta. Este documento organiza a automação do desenvolvimento, não a automação dos dados ambientais em produção. Nenhum agendamento é ativado por este arquivo.

## 1. Objetivo
Executar tarefas pequenas aprovadas, testar, documentar, observar problemas e propor melhorias. O responsável humano aprova escopo, mudanças metodológicas, integração e publicação. Aprender Python, GIS e dados continua sendo objetivo do projeto. O Claude não treina seu próprio modelo: melhora o código e o processo de trabalho.

## 2. Fonte de verdade e arquivos
- CLAUDE.md: regras permanentes do projeto.
- docs/ESPECIFICACAO.md: especificação técnica principal.
- docs/AGENDA_AUTOMACAO.md: este documento.
- docs/BACKLOG.md ou issues do GitHub: escolher uma única fonte oficial de tarefas.
- docs/STATUS.md: fase, último resultado verificável, testes, bloqueios, próxima decisão.
- docs/DECISIONS.md: decisões aprovadas e suas justificativas.
- docs/LEARNING.md: conceitos e exercícios para o responsável.
- docs/RUN_LOG.md ou relatórios da ferramenta: resumo de cada execução.
- Repositório com branch principal protegida; alterações em branches/worktrees separados; PRs para revisão.

## 3. Estados do backlog
PROPOSTA -> APROVADA -> PRONTA -> EM_ANDAMENTO -> EM_REVISAO -> CONCLUIDA.
BLOQUEADA e REJEITADA são estados alternativos. Somente tarefas aprovadas e prontas podem ser implementadas. Uma tarefa deve ter ID único, fase, problema, valor esperado, escopo, fora de escopo, dependências, critérios de aceite, testes e risco. Somente o humano aprova nova fase ou novo escopo. O agente pode sugerir tarefas e registrar evidências. Não mover para concluída sem aceitação e integração confirmadas.
Prioridade: P0 integridade dos dados/segurança; P1 defeito funcional; P2 entrega planejada; P3 UX/performance mensurada; P4 experimentos.

## 4. Agenda proposta (America/Sao_Paulo)
| Dia | Horário | Rotina | Entrega |
|---|---|---|---|
| Segunda | 07:00 | Planejamento + implementação | Uma tarefa aprovada em branch isolada |
| Quarta | 07:00 | Desenvolvimento | Uma tarefa aprovada, com testes |
| Sexta | 07:00 | Auditoria técnica | Diagnóstico, evidências e propostas; correção apenas aprovada |
| Domingo | 18:00 | Revisão estratégica | Resumo, backlog proposto e aprendizado |

Iniciar por duas rotinas semanais se o plano de Claude estiver com uso limitado; duas implementações e dois diagnósticos são uma evolução recomendada, não obrigação. Não criar execuções infinitas. Não iniciar nova implementação enquanto houver execução ativa, PR pendente conflitante ou aprovação faltando. Uma tarefa por execução. Limite operacional de 45 minutos por sessão de implementação como meta, a ser imposto pelo agendador se suportado; se não houver limite real, use escopo e critérios claros de parada. No máximo duas tentativas de correção para uma mesma falha; depois relatar bloqueio. Respeitar cotas e nunca adquirir serviços pagos sem autorização.

## 5. Regras comuns de todas as rotinas
1. Ler CLAUDE.md, especificação, agenda, backlog, status, decisões e alterações recentes relevantes; não presumir estado.
2. Trabalhar apenas na fase aprovada, primeiro R0/R1 local e vetorial. Não iniciar rasters, PostGIS, API, cloud, automação de dados ou novas funcionalidades antes do gate correspondente.
3. Checar estado do Git e execução/PR pendente. Não sobrescrever trabalho, não usar force push e não alterar main. Se houver conflito, apenas relatar. Não operar com arquivos pessoais ou segredos.
4. Selecionar exatamente uma tarefa aprovada e pronta com dependências satisfeitas. Se nenhuma existir, registrar proposta ou bloqueio e encerrar sem alterar código.
5. Registrar plano, critérios de aceite e comandos de teste antes de implementar. Executar testes de baseline e pertinentes; não ignorar falha, mascarar erro, apagar teste ou enfraquecer validação para obter verde. Alteração de testes exige justificativa.
6. Preservar regras GIS: CRS, unidades métricas, geometria, união sem dupla contagem, cobertura, NoData, sobreposições, rastreabilidade. Não alterar metodologia sem revisão específica.
7. Trabalhar em branch isolada; abrir PR somente se integração estiver autorizada e disponível; caso contrário entregar diff/commit local. Nunca fazer merge, deploy, publicação ou migração de produção automaticamente.
8. Não instalar dependências novas, alterar permissões, trocar arquitetura, acessar rede, baixar dados, enviar arquivos, alterar CLAUDE.md ou o agendamento sem aprovação explícita. Consultar metadados e evidências locais; pesquisa externa apenas se permitida.
9. Documentar alterações observadas, comandos e resultado real dos testes, limitações, riscos e próximos passos. Se falhar, não declarar concluído.
10. Se houver dúvida de alto impacto, interromper e solicitar decisão no relatório. Não repetir a execução automaticamente.

## 6. Prompts para as quatro rotinas
### Rotina de segunda: planejar e implementar
"Execute o ciclo semanal de planejamento e desenvolvimento do GeoAnalyzer. Leia CLAUDE.md e os documentos de especificação, agenda, backlog, status e decisões. Verifique a fase e o último código integrado. Proponha a prioridade da semana, mas não aprove novos itens por conta própria. Escolha no máximo uma tarefa APROVADA e PRONTA da fase atual, sem dependências pendentes. Se existir PR conflitante ou tarefa em andamento, encerre com diagnóstico. Em branch isolada, implemente o menor incremento que satisfaça os critérios de aceite. Execute os testes existentes e os novos testes necessários, preserve as regras geoespaciais e registre os resultados. Prepare PR para revisão se autorizado, sem merge automático. Atualize o status da tarefa para EM_REVISAO ou BLOQUEADA e gere um relatório curto com conceitos que devo estudar. Se não houver tarefa aprovada, apenas proponha as próximas tarefas e aguarde."

### Rotina de quarta: desenvolvimento funcional
"Leia o estado atual do GeoAnalyzer e as regras permanentes. Verifique alterações desde a última execução e se há tarefa aprovada e pronta na fase atual. Respeite a prioridade definida no backlog e não duplique uma tarefa nem avance fases. Implemente uma tarefa pequena em branch própria, com critérios de aceite, testes, documentação e revisão do diff. Se houver trabalho em revisão que possa conflitar, não escreva código. Ao terminar, prepare entrega para revisão humana e explique o que o código faz. Não faça merge, não publique, não instale dependências sem aprovação e não altere metodologia GIS por conta própria."

### Rotina de sexta: auditoria e automelhoria
"Faça uma auditoria do GeoAnalyzer na versão integrada atual. Verifique os testes, erros reproduzíveis, cálculo de áreas e percentuais, CRS, validações, sobreposições, cobertura de dados, exports, regressões, qualidade de documentação, desempenho observado e segurança de uploads. Se o projeto ainda não tem uma função, marque como não aplicável; não invente execução. Liste até cinco achados por prioridade, com arquivo/teste/evidência, reprodução e sugestão de correção. Compare com o relatório anterior para identificar regressões. Não altere critérios de aceite, testes ou código principal; se uma correção já estiver explicitamente APROVADA e PRONTA, implemente no máximo uma em branch isolada, com testes. Caso contrário registre as propostas no backlog. Não altere CLAUDE.md nem permissões; sugira mudanças de processo para revisão."

### Rotina de domingo: produto e aprendizado
"Faça uma retrospectiva da semana do GeoAnalyzer. Leia o histórico integrado, tarefas em aberto, PRs, testes, documentação e status. Diferencie o que foi concluído, o que está em revisão, o que está bloqueado e o que foi apenas proposto. Avalie progresso da fase atual SEM aprovar automaticamente a mudança de fase. Proponha até três tarefas concretas para a próxima semana, com valor, esforço estimado, dependências, critérios de aceite e riscos. Sugira até uma melhoria de experiência do usuário ou GeoEvidence compatível com a fase. Apresente um plano de aprendizado de 30–45 min, com dois conceitos e um exercício prático. Mostre decisões que precisam da minha aprovação. Não modifique código funcional, permissões, agenda ou escopo. Apresente o relatório para minha revisão."

## 7. Modelo de tarefa
ID: GA-001
Título: Validar AOI GeoJSON
Fase: R1
Estado: PROPOSTA (mudar para APROVADA/PRONTA somente após aprovação humana)
Prioridade: P1
Objetivo: impedir entradas inválidas antes de cálculos.
Escopo: Polygon/MultiPolygon não vazio; diagnóstico; confirmação de CRS; fixtures sintéticas.
Fora de escopo: reparos automáticos, outros formatos, interface avançada.
Aceite: AOI válida aceita; inválida rejeitada; CRS desconhecido bloqueia ou exige confirmação; testes sintéticos passam.
Evidência: lista dos testes, comandos, entradas controladas e resultados observados.
Riscos: erro de coordenadas, cálculo em unidade incorreta.
Dependências: R0 aprovado.

## 8. Relatório de execução obrigatório
Data e rotina:
Fase atual:
Tarefa/ID e critério de aceite:
Branch/PR (quando disponível):
Arquivos alterados e motivação:
Testes executados (comando e resultado real):
Validação GIS e limitações:
Problemas/decisões pendentes:
Status real (em revisão, bloqueada, sem tarefa, concluída após aceite):
Aprendizado (conceito, exemplo, exercício):
Próximo passo sugerido:
Medidas: tempo observado, testes passados/falhos, regressões, tarefas aprovadas/entregues. Não inventar métricas.

## 9. Controle humano
Revisar resultado e diff; reproduzir ao menos um teste; entender operação geoespacial implementada; aceitar/rejeitar PR. Revisão semanal de 30–45 minutos e exercício manual. Decidir novas tarefas e fase; manter o trabalho sob controle. A rotina pode propor alterações nas regras de colaboração mas só o responsável aprova e altera. Distinguir software melhorado de modelo de IA treinado.

## 10. Ativação sugerida
- Se projeto está apenas local: configurar tarefas recorrentes no Claude Desktop somente com acesso à pasta do projeto e permissões restritas. A máquina precisa estar disponível quando a execução ocorrer.
- Se repositório está no GitHub: usar tarefas agendadas na nuvem do Claude Code, quando disponíveis para a conta, associadas ao repositório correto e ambiente controlado. Usar /schedule no CLI ou interface de agendamento. Escolher horários, fuso, prompts e revisar os próximos disparos. Habilitar proteção de branch, revisão e testes CI; manter dados pessoais fora do repo.
- GitHub Actions para testes determinísticos em PR e push; automação de IA por cron ou evento apenas depois de validar as rotinas. Não confundir /loop (sessão em execução) com agendamento permanente.
- Antes de habilitar qualquer mudança automática, executar cada prompt manualmente uma vez, revisar permissões e confirmar que relatórios e testes são produzidos. Não ativar sem acesso e aprovação do responsável.
