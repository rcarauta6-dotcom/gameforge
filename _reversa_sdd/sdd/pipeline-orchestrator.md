# Spec: pipeline-orchestrator (Orquestrador do Pipeline de 7 Fases)

> Selo 🟡 PLANEJADO em todos os itens desta especificação.

**Versão:** 1.0
**Status:** Rascunho
**Autor:** reversa-spec-sdd
**Data:** 2026-12-17
**Reviewers:** Reanto

---

## 1. Resumo

🟡 O componente `pipeline-orchestrator` implementa a máquina de estados e o roteador dos 7 comandos do GameForge (`/start`, `/design-gdd`, `/prototype`, `/art-pipeline`, `/implement-feature`, `/qa-run`, `/polish-release`). Ele controla pré-requisitos entre fases, impõe pausas humanas obrigatórias entre transições e guia o usuário iniciante passo a passo do conceito ao lançamento do jogo.

---

## 2. Contexto e Motivação

**Problema:**
🟡 Quando um iniciante tenta criar um jogo com IA sem um orquestrador sequencial, pula etapas essenciais (como validar o GDD ou o protótipo antes de produzir dezenas de assets e código), resultando em retrabalho constante, jogos quebrados e desperdício da cota diária de tokens.

**Evidências:**
🟡 O `_reversa_sdd/prd.md` e o `_reversa_sdd/personas.md` estabelecem a jornada de 7 passos como o eixo central do GameForge, com aprovações explícitas do usuário em cada marco e implementação de uma feature por vez na Fase 5.

**Por que agora:**
🟡 Sem uma máquina de estados central que valide pré-requisitos e roteie os comandos, cada agente atuaria de forma isolada, reproduzindo exatamente o problema de falta de método que o GameForge busca eliminar.

---

## 3. Goals (Objetivos)

- [ ] 🟡 G-01: Implementar a máquina de estados determinística das 7 fases sequenciais com verificação automática de pré-requisitos antes de autorizar qualquer transição.
- [ ] 🟡 G-02: Mapear e orquestrar os 7 comandos do pipeline (`/start`, `/design-gdd`, `/prototype`, `/art-pipeline`, `/implement-feature <nome>`, `/qa-run`, `/polish-release`), indicando exatamente quais agentes atuam e quais artefatos devem ser lidos e produzidos.
- [ ] 🟡 G-03: Impor pausas humanas obrigatórias (gate de confirmação explícita) ao final de cada fase e de cada feature, garantindo que o usuário mantenha controle do ritmo e do consumo de tokens.
- [ ] 🟡 G-04: Suportar o ciclo iterativo da Fase 5 (`/implement-feature <nome>`) e o retorno controlado da Fase 6 (`/qa-run`) para correção de bugs sem perder o histórico de progresso.

**Métricas de sucesso:**
| Métrica | Baseline atual | Target | Prazo |
|---------|---------------|--------|-------|
| 🟡 Transições inválidas bloqueadas automaticamente | 🟡 0% (sem bloqueio) | 🟡 100% das tentativas de pular pré-requisitos bloqueadas com orientação clara | 🟡 Na entrega da v1 |
| 🟡 Conclusão guiada de todas as 7 fases no jogo piloto | 🟡 0 jogos completos | 🟡 ≥ 1 jogo concluído nas 7 fases em ≤ 30 dias | 🟡 Até 30 dias pós-v1 |
| 🟡 Tamanho máximo de escopo por passo na Fase 5 | 🟡 Jogo inteiro pedido de uma vez | 🟡 1 feature isolada por execução de `/implement-feature` | 🟡 Na entrega da v1 |

---

## 4. Non-Goals (Fora do Escopo)

- 🟡 NG-01: Modo totalmente autônomo sem pausas humanas (estilo "rodar de ponta a ponta sem aprovação") na v1 — a persona iniciante precisa aprovar cada etapa e controlar sua cota diária de tokens.
- 🟡 NG-02: Execução concorrente de múltiplas fases simultâneas no mesmo projeto (ex.: rodar `/polish-release` enquanto `/design-gdd` está incompleto).
- 🟡 NG-03: Integração com ferramentas corporativas de gestão de tarefas (Jira, Linear, Trello) — a fila de features da v1 vive em arquivos Markdown locais do projeto.

---

## 5. Usuários e Personas

**Usuário primário:** 🟡 Criador de Jogos Iniciante (ver `_reversa_sdd/personas.md`): precisa de um guia claro no terminal que diga qual é o próximo passo, impeça erros de ordem e divida a produção em blocos pequenos cabíveis no seu tempo livre.
**Usuário secundário:** 🟡 Agente orquestrador de IA que consulta `gameforge next` / `gameforge phase check` para saber exatamente qual fase pode executar e quais agentes acionar.

**Jornada atual (sem a feature):**
🟡 1. O usuário pede direto para a IA criar um jogo completo sem conceito, GDD ou protótipo.
🟡 2. Quando surgem bugs ou falta coerência, o usuário não sabe voltar de etapa nem corrigir de forma organizada.
🟡 3. O projeto trava antes de virar um jogo jogável.

**Jornada futura (com a feature):**
🟡 1. O usuário executa `/start` e responde sobre o nível de clareza da sua ideia para gerar `game-brief.md`.
🟡 2. O orquestrador valida o artefato, salva checkpoint e informa o próximo comando (`/design-gdd`), repetindo o ciclo guiado até `/polish-release`.
🟡 3. Na Fase 5, o usuário implementa uma feature por vez (`/implement-feature movimento-jogador`), pausa quando atingir seu limite de tempo/tokens e retoma no dia seguinte.

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| 🟡 RF-01 | 🟡 O sistema deve definir a sequência oficial das 7 fases (`ideation`, `design`, `prototype`, `art_audio`, `implementation`, `qa`, `release`) associando cada fase ao seu comando (`/start`, `/design-gdd`, `/prototype`, `/art-pipeline`, `/implement-feature`, `/qa-run`, `/polish-release`), agentes responsáveis e artefatos obrigatórios. | Must | 🟡 Dado o comando `gameforge pipeline show --json`, então o sistema retorna as 7 fases em ordem exata com comando, lista de agentes e artefatos de entrada e saída. |
| 🟡 RF-02 | 🟡 O sistema deve validar pré-requisitos antes de iniciar qualquer fase (`gameforge phase can-enter <fase>`), bloqueando a entrada se a fase anterior não estiver concluída ou se algum artefato obrigatório estiver ausente ou inválido. | Must | 🟡 Dado um projeto sem `gdd.md`, quando o usuário ou agente tenta iniciar `/prototype`, então o sistema retorna bloqueio explícito indicando que `gdd.md` é obrigatório e sugerindo `/design-gdd`. |
| 🟡 RF-03 | 🟡 O sistema deve adaptar a entrevista da Fase 1 (`/start`) ao nível de clareza inicial da ideia do usuário (ideia vaga, ideia parcial ou conceito estruturado), conduzindo perguntas progressivas até produzir `game-brief.md`. | Must | 🟡 Dado um usuário que informa ter apenas uma ideia vaga ao rodar `/start`, então o fluxo apresenta perguntas guiadas sobre gênero 2D, tema, referência e público antes de gerar `game-brief.md`. |
| 🟡 RF-04 | 🟡 O sistema deve gerenciar uma fila ordenada de features na Fase 5 (`docs/features/backlog.md` + estado no `state.json`), garantindo que `/implement-feature <nome>` execute exatamente uma feature por vez e registre conclusão antes da próxima. | Must | 🟡 Dado um backlog com 3 features (`F-01`, `F-02`, `F-03`), quando o usuário inicia `/implement-feature F-01`, então `active_feature` recebe `F-01` e tentar iniciar `F-02` antes de concluir ou pausar `F-01` exibe aviso explícito. |
| 🟡 RF-05 | 🟡 O sistema deve suportar o ciclo de feedback entre Fase 6 (`/qa-run`) e Fase 5 (`/implement-feature`), permitindo registrar bugs críticos que bloqueiam a entrada na Fase 7 (`/polish-release`) até serem corrigidos e retestados. | Must | 🟡 Dado um relatório de QA contendo 1 bug com severidade `blocker`, quando o usuário tenta avançar para `/polish-release`, então o sistema bloqueia a transição e lista o bug pendente para correção. |
| 🟡 RF-06 | 🟡 O sistema deve fornecer o comando `gameforge next` que analisa o estado atual e recomenda uma única ação clara ao usuário (com comando pronto para copiar/executar), evitando que o iniciante precise decorar os 7 comandos. | Must | 🟡 Dado qualquer estado válido do projeto (inclusive pausado no meio de uma feature), quando o usuário executa `gameforge next`, então o sistema exibe exatamente 1 próximo passo recomendado em português simples. |
| 🟡 RF-07 | 🟡 O usuário deve poder reabrir explicitamente uma fase anterior concluída (`gameforge phase reopen <fase>`) para refinar o jogo, registrando o motivo no checkpoint e marcando fases dependentes para revisão. | Should | 🟡 Dado um projeto na Fase 4, quando o usuário reabre a Fase 2 (`design`), então o sistema registra checkpoint de reabertura e sinaliza que artefatos de Fase 3 precisam ser revalidados após alterar `gdd.md`. |

### 6.2 Fluxo Principal (Happy Path)

1. 🟡 O usuário inicia o pipeline executando `/start` e responde às perguntas do Creative Director e Game Designer até aprovar `game-brief.md`.
2. 🟡 O sistema valida `game-brief.md`, salva checkpoint da Fase 1 e orienta o usuário a digitar `/design-gdd`.
3. 🟡 O usuário percorre sequencialmente `/design-gdd` (`gdd.md`), `/prototype` (protótipo jogável mínimo) e `/art-pipeline` (assets 2D e áudio).
4. 🟡 Na Fase 5, o usuário executa `/implement-feature <nome>` uma feature por vez, salvando checkpoint após cada entrega aprovada.
5. 🟡 Concluídas as features do jogo, o usuário executa `/qa-run` para testar e corrigir bugs e finaliza com `/polish-release` para obter build final e checklist de lançamento/loja.

### 6.3 Fluxos Alternativos

**Fluxo Alternativo A — Falha de QA com bugs bloqueantes:**
1. 🟡 Durante `/qa-run`, o QA Lead e o QA Tester registram bugs de severidade `blocker` no relatório de QA.
2. 🟡 O orquestrador impede a entrada em `/polish-release` e gera tarefas pontuais de correção para retorno controlado à Fase 5 até o reteste passar.

**Fluxo Alternativo B — Retorno após vários dias sem usar o projeto:**
1. 🟡 O usuário esqueceu qual comando executar e roda apenas `gameforge next`.
2. 🟡 O orquestrador lê o último checkpoint, resume em 3 linhas o que já foi feito e mostra o comando exato para continuar.

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| 🟡 RNF-01 | 🟡 Determinismo das regras de transição | 🟡 100% das verificações de pré-requisitos executadas pelo CLI Python | 🟡 Não depender apenas da memória do LLM para impedir pulos de fase |
| 🟡 RNF-02 | 🟡 Tempo de validação de fase | 🟡 < 300ms por chamada `phase can-enter` ou `next` | 🟡 Feedback imediato no terminal |
| 🟡 RNF-03 | 🟡 Controle de pausa humana | 🟡 100% das transições entre fases exigem confirmação explícita do usuário | 🟡 Evita avanço descontrolado e estouro da cota de tokens |
| 🟡 RNF-04 | 🟡 Clareza de orientação | 🟡 Máximo 1 próximo comando recomendado por tela de `gameforge next` | 🟡 Reduz carga cognitiva do usuário iniciante |

---

## 8. Design e Interface

**Componentes afetados:** 🟡 Subcomandos `gameforge pipeline`, `gameforge phase`, `gameforge feature`, `gameforge next` e o skill orquestrador principal (`gameforge`).

**Comportamento esperado:**
🟡 Sempre que uma etapa termina, o orquestrador exibe um resumo curto do que foi produzido, o caminho do artefato `.md` gerado e a instrução explícita do próximo comando (aguardando confirmação do usuário).

**Estados da UI (Terminal):**
- 🟡 Estado vazio: projeto recém-criado sem `game-brief.md` orienta imediatamente para `/start`.
- 🟡 Estado de carregamento: ao validar pré-requisitos e artefatos de uma fase, exibe checklist de checagem (`(OK)` / `(PENDENTE)`).
- 🟡 Estado de erro: quando um pré-requisito falha, exibe lista objetiva do que falta e o comando exato para resolver.
- 🟡 Estado de sucesso: exibe barra/indicador de progresso das 7 fases (`Fase X/7 concluída`) e checkpoint gravado.

---

## 9. Modelo de Dados

**Entidades novas ou modificadas:**

```
FeatureQueueItem (docs/features/backlog.md + state.json) {
  feature_id: string            // ex: "F-01"
  slug: string                  // ex: "movimento-jogador"
  title: string
  status: string                // pending | in_progress | paused | done | blocked
  spec_path: string             // ex: "docs/features/F-01-movimento-jogador.md"
  depends_on: array de string
}

PhaseTransitionResult (saída CLI --json) {
  target_phase: string
  allowed: bool
  missing_prerequisites: array de string
  recommended_command: string
}
```

**Migrações necessárias:** 🟡 Não (estrutura greenfield).

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| 🟡 `cli-state-engine` | 🟡 Obrigatória | 🟡 Sem persistência de estado e checkpoint, o orquestrador não consegue controlar a fase ativa. |
| 🟡 `studio-agents-registry` | 🟡 Obrigatória | 🟡 Sem o registro de agentes, o orquestrador não resolve quais agentes acionar em cada fase. |
| 🟡 `artifact-templates-validator` | 🟡 Obrigatória | 🟡 Sem o validador, os gates de saída entre fases não conseguem verificar integridade dos arquivos `.md`. |
| 🟡 `engine-adapter-advisor` | 🟡 Obrigatória (Fase 3) | 🟡 Sem ele, a transição de `/design-gdd` para `/prototype` não consegue validar a engine e o ambiente local. |

---

## 11. Edge Cases e Tratamento de Erros

| Cenário | Trigger | Comportamento esperado |
|---------|---------|----------------------|
| 🟡 EC-01: Tentativa de pular fases fora de ordem | 🟡 Usuário executa `/art-pipeline` ou `/implement-feature` antes de concluir `/prototype` | 🟡 O sistema bloqueia a transição com código `1`, lista os pré-requisitos ausentes e exibe o comando correto da fase pendente. |
| 🟡 EC-02: Feature solicitada inexistente no backlog | 🟡 Usuário executa `/implement-feature nome-errado` que não consta em `docs/features/backlog.md` | 🟡 O sistema lista as features disponíveis no backlog e oferece opção guiada para selecionar uma existente ou cadastrar a nova feature antes de implementar. |
| 🟡 EC-03: Interrupção de sessão durante execução de uma fase | 🟡 Assistente de IA atinge limite diário de tokens antes de encerrar a fase | 🟡 O estado permanece em `phase_status = "in_progress"` com último checkpoint salvo; ao executar `gameforge next` na próxima sessão, o sistema retoma a mesma fase sem perder o progresso anterior. |
| 🟡 EC-04: Falha ou indisponibilidade do validador externo / comando de teste da engine na Fase 6 (`/qa-run`) | 🟡 Runner de testes da engine falha ao iniciar ou excede timeout configurado | 🟡 O orquestrador registra falha de execução de QA no relatório sem travar o CLI, orienta diagnóstico simples do ambiente e mantém o gate da Fase 7 bloqueado até a verificação concluir. |

---

## 12. Segurança e Privacidade

- 🟡 **Autenticação:** Não aplicável (execução local no terminal do usuário).
- 🟡 **Autorização:** Nenhuma transição destrutiva (como sobrescrever artefatos ou reabrir fase já aprovada) ocorre sem confirmação explícita do usuário.
- 🟡 **Dados sensíveis:** O pipeline manipula apenas especificações de design, backlog e metadados de projeto de jogo, sem PII.
- 🟡 **Auditoria:** Todas as transições de fase, reaberturas e aprovações de gate ficam registradas com timestamp nos checkpoints em `.gameforge/checkpoints/`.

---

## 13. Plano de Rollout

- 🟡 **Estratégia:** Entrega integrada na v1.0 com testes automatizados cobrindo todas as transições válidas e inválidas da máquina de estados das 7 fases.
- 🟡 **Como reverter (rollback):** Reverter versão do pacote `gameforge` ou restaurar checkpoint anterior via `gameforge rollback <id>` preservando todos os documentos `.md` já criados.
- 🟡 **Monitoramento pós-deploy:** Acompanhar durante o jogo piloto se algum gate gera atrito desnecessário ou se alguma fase exige subdivisão extra.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| 🟡 OQ-01 | 🟡 ⚠️ ABERTO: Caso um usuário queira fazer um jogo muito simples (ex.: puzzle minimalista sem história), a fase `/art-pipeline` ou a seção de narrativa do `/design-gdd` deve permitir marcação explícita de "não aplicável / simplificado" mantendo o gate válido? | 🟡 Médio | 🟡 Reanto | 🟡 Antes do `/reversa-plan` |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|---------|
| 🟡 Máquina de estados determinística em Python + execução criativa via Agent Skills | 🟡 Controlar ordem das fases apenas por instruções em prompt | 🟡 Garante que diferentes engines de IA respeitem exatamente os mesmos gates, pré-requisitos e checkpoints. |
| 🟡 Implementação estrita de 1 feature por vez na Fase 5 | 🟡 Implementar múltiplas features em um único turno | 🟡 Mantém contexto enxuto, reduz consumo de tokens e facilita testes isolados para usuários iniciantes. |

---

## Apêndice

### Referências
- 🟡 `_reversa_sdd/prd.md`
- 🟡 `_reversa_sdd/personas.md`
- 🟡 `_reversa_sdd/ideation.md`

### Histórico de Revisões
| Versão | Data | Autor | Mudanças |
|--------|------|-------|---------|
| 1.0 | 2026-12-17 | reversa-spec-sdd | Criação inicial |

---

## Relatório de Avaliação Automática (spec_scorer.py)

```text
============================================================
  SPEC QUALITY REPORT
  Arquivo: /home/renato/Downloads/desenvolvimento/projetos/gemini/_reversa_sdd/sdd/pipeline-orchestrator.md
============================================================

  SCORE TOTAL: 100.0/100  —  ⭐ Excelente — Pronta para implementação

  BREAKDOWN POR DIMENSÃO:
  Dimensão             Score      Peso     Contribuição
  --------------------------------------------------
  Completude           100%       30%     30.0/pt
  Testabilidade        100%       25%     25.0/pt
  Clareza              100%       20%     20.0/pt
  Escopo               100%       15%     15.0/pt
  Edge Cases           100%       10%     10.0/pt

  ✅ PONTOS FORTES:
     ✅ Seção 1 (Resumo) presente e preenchida
     ✅ Seção 2 (Contexto) presente e preenchida
     ✅ Seção 3 (Goals) presente e preenchida
     ✅ Seção 4 (Non-Goals) presente e preenchida
     ✅ Seção 5 (Usuários) presente e preenchida

============================================================
```
