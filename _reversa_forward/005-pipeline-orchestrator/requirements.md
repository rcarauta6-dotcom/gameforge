# Requirements: Orquestrador do Pipeline de 7 Fases (`pipeline-orchestrator`)

> Identificador: `005-pipeline-orchestrator`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `pipeline-orchestrator` implementa a máquina de estados determinística das 7 fases do GameForge (`/start`, `/design-gdd`, `/prototype`, `/art-pipeline`, `/implement-feature`, `/qa-run` e `/polish-release`), integrando estado e checkpoints (Módulo 1), validação de artefatos (Módulo 2), catálogo de agentes (Módulo 3) e configuração de engine (Módulo 4). Ele impede pulos inválidos de etapas, gerencia a fila de implementação de uma feature por vez na Fase 5, bloqueia o lançamento enquanto houver bugs bloqueantes em Qualidade (QA), permite reabertura controlada de fases e oferece o comando único `gameforge next` para que o Criador de Jogos Iniciante nunca se perca no terminal.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#4-escopo-in` | Define o pipeline sequencial de 7 fases com checkpoints obrigatórios, comandos dedicados e uma feature por vez na Fase 5. | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona precisa de orientação clara com um único próximo passo recomendado, sem precisar decorar os 7 comandos nem perder progresso entre sessões curtas. | 🟡 |
| `_reversa_sdd/sdd/pipeline-orchestrator.md#6-requisitos-funcionais` | Especifica mapa oficial das 7 fases, verificação determinística de pré-requisitos (`can-enter`), entrevista adaptativa de `/start`, fila ordenada de features, gate de bugs bloqueantes em QA, `gameforge next` e `phase reopen`. | 🟡 |
| `_reversa_sdd/sdd/pipeline-orchestrator.md#14-open-questions` | Dúvida `OQ-01` esclarecida em `/reversa-clarify`: sempre exigir `docs/game/art-audio-plan.md` validado, aceitando `N/A — Justificativa:` nas seções não aplicáveis. | 🟢 |
| `_reversa_sdd/addenda/001-cli-state-engine.md#impacto-por-artefato-da-extracao` | Confirma disponibilidade de `ProjectState`, checkpoints atômicos com rotação e manifesto mínimo de contexto. | 🟢 |
| `_reversa_sdd/addenda/002-artifact-templates-validator.md#impacto-por-artefato-da-extracao` | Confirma disponibilidade de `validate_artifact` (incluindo score >= 80 para `game-brief`/`gdd`, `open_blockers` em `qa-report` e `unchecked_items` em `release-checklist`). | 🟢 |
| `_reversa_sdd/addenda/003-studio-agents-registry.md#impacto-por-artefato-da-extracao` | Confirma disponibilidade de `agents_for_phase` para resolver os agentes de cada uma das 7 fases. | 🟢 |
| `_reversa_sdd/addenda/004-engine-adapter-advisor.md#impacto-por-artefato-da-extracao` | Confirma disponibilidade de `selected_engine`, `docs/game/tech-stack.md` e `verify_environment` necessários na Fase 3 (`/prototype`). | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Avançar do zero até um jogo publicável sabendo exatamente qual é o único próximo comando e sem pular etapas que causam retrabalho. | Retorna dias depois, digita `gameforge next` no terminal, lê um resumo de 3 linhas e executa o comando indicado para continuar. |
| Agente Orquestrador de Inteligência Artificial (IA) | Verificar de forma determinística antes de agir se os pré-requisitos da fase estão satisfeitos e qual feature está ativa na Fase 5. | Chama `gameforge phase can-enter <fase> --json` ou `gameforge feature start <slug> --json` e obedece ao bloqueio ou liberação retornados pela Interface de Linha de Comando (CLI). |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** A sequência oficial das 7 fases (`ideation` → `design` → `prototype` → `art_audio` → `implementation` → `qa` → `release`) só permite entrada em uma fase se todas as fases anteriores estiverem concluídas e se os artefatos obrigatórios de entrada passarem no validador determinístico do Módulo 2. 🟡
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#61-requisitos-principais`
   - Tipo: nova
2. **RN-02:** A transição para a Fase 4 (`art_audio`) exige `selected_engine` configurada, `docs/game/tech-stack.md` presente e `docs/game/prototype-report.md` aprovado, garantindo que o protótipo jogável foi validado antes de produzir assets. 🟡
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#10-integracoes-e-dependencias` e `_reversa_sdd/addenda/004-engine-adapter-advisor.md`
   - Tipo: nova
3. **RN-03:** Na Fase 5 (`implementation`), a fila de features mantém no máximo **1 feature em andamento (`in_progress`) por vez**; tentar iniciar outra feature enquanto existe uma ativa sem concluí-la ou pausá-la primeiro deve ser bloqueado com orientação clara. 🟡
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#61-requisitos-principais`
   - Tipo: nova
4. **RN-04:** A entrada na Fase 7 (`release` / `/polish-release`) é bloqueada automaticamente sempre que `docs/qa/qa-report.md` estiver reprovado ou possuir 1 ou mais bugs de severidade `blocker` em estado aberto (`open_blockers > 0`). 🟡
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#61-requisitos-principais` e `_reversa_sdd/addenda/002-artifact-templates-validator.md`
   - Tipo: nova
5. **RN-05:** Toda reabertura de fase anterior (`gameforge phase reopen <fase> --reason "..."`) deve exigir motivo explícito, gravar checkpoint atômico de auditoria e marcar todas as fases posteriores afetadas em `needs_revalidation` para revisão consciente. 🟡
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#61-requisitos-principais`
   - Tipo: nova
6. **RN-06:** O comando `gameforge next` deve sempre apresentar no máximo **1 próximo comando recomendado** em linguagem acessível em português, acompanhado de um resumo curto (até 3 linhas) do que já foi concluído e do estado atual. 🟡
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#7-requisitos-nao-funcionais`
   - Tipo: nova
7. **RN-07:** A Fase 4 (`art_audio` / `/art-pipeline`) nunca é pulada: a entrada na Fase 5 (`implementation`) exige sempre `docs/game/art-audio-plan.md` validado pelo Módulo 2, permitindo que jogos 2D minimalistas utilizem `N/A — Justificativa: <motivo>` nas seções não aplicáveis para manter registro documental mínimo consciente. 🟢
   - Origem no legado: `_reversa_sdd/sdd/pipeline-orchestrator.md#14-open-questions`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve exibir o mapa completo das 7 fases (`gameforge pipeline show [--json]`) associando cada fase a seu comando (`/start` a `/polish-release`), agentes responsáveis (via Módulo 3), artefatos obrigatórios e status atual no projeto. | Must | Dado o comando `gameforge pipeline show --json`, então a saída contém JSON válido com exatamente 7 fases ordenadas contendo `phase`, `command`, `agents`, `required_inputs`, `expected_output` e `status`. | 🟡 |
| RF-02 | O sistema deve validar determinísticamente a entrada em qualquer fase (`gameforge phase can-enter <fase> [--json]`) verificando conclusão de fases anteriores e aprovação dos artefatos de pré-requisito no validador, bloqueando pulos inválidos com código de saída `1`. | Must | Dado um projeto sem `docs/game/gdd.md` validado, quando `gameforge phase can-enter prototype --json` é executado, então retorna `allowed = false`, lista os pré-requisitos ausentes, indica `recommended_command = "/design-gdd"` e encerra com código `1`. | 🟡 |
| RF-03 | O sistema deve fornecer guia adaptativo da Fase 1 (`gameforge phase start-guide --clarity <vague\|partial\|clear> [--json]`) retornando o roteiro de perguntas do Creative Director e Game Designer adequado ao nível de clareza da ideia do usuário. | Must | Dado o comando `gameforge phase start-guide --clarity vague --json`, então retorna perguntas guiadas sobre gênero 2D, tema, referência e público-alvo para construção de `game-brief.md`. | 🟡 |
| RF-04 | O sistema deve gerenciar a fila ordenada de features da Fase 5 (`gameforge feature add`, `list`, `start <slug>`, `pause`, `done <slug>`) persistida em `.gameforge/state.json` e sincronizada com `docs/features/backlog.md`, garantindo no máximo 1 feature `in_progress` por vez. | Must | Dado um backlog com 2 features (`F-01`, `F-02`), quando `feature start` inicia `F-01` e tenta iniciar `F-02` sem concluir ou pausar `F-01`, então o sistema bloqueia com código `1` informando a feature ativa; após `feature done` ou `feature pause`, `F-02` pode ser iniciada. | 🟡 |
| RF-05 | O sistema deve integrar a verificação de bugs bloqueantes da Fase 6 (`qa-report.md`) ao gate da Fase 7 (`release`), bloqueando `phase can-enter release` quando houver `open_blockers > 0` e listando a ação corretiva de retorno à Fase 5. | Must | Dado um `docs/qa/qa-report.md` com 1 bug `blocker` aberto, quando `gameforge phase can-enter release --json` é executado, então retorna `allowed = false`, `open_blockers = 1` e recomenda corrigir o bug antes do lançamento. | 🟡 |
| RF-06 | O sistema deve oferecer o comando único `gameforge next [--json]` que analisa estado, checkpoints, fila de features e gates pendentes, exibindo um resumo curto do projeto e exatamente 1 próximo passo recomendado pronto para execução. | Must | Dado qualquer estado válido do projeto (início, meio de fase, feature pausada, bug bloqueante ou concluído), quando `gameforge next` é executado, então exibe exatamente 1 próximo comando claro em português simples em menos de 300 milissegundos. | 🟡 |
| RF-07 | O usuário deve poder reabrir explicitamente uma fase anterior concluída (`gameforge phase reopen <fase> --reason "<motivo>"`), salvando checkpoint atômico de auditoria e registrando as fases subsequentes em `needs_revalidation`. | Should | Dado um projeto na Fase 4, quando o usuário executa `gameforge phase reopen design --reason "Ajustar controles"`, então `current_phase` volta para `design`, um checkpoint é gravado e `prototype` é marcada em `needs_revalidation`. | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Determinismo | 100% das verificações de pré-requisitos, gates de saída e bloqueio de features concorrentes devem ser executadas pelo código local sem depender da memória do modelo de IA. | `_reversa_sdd/sdd/pipeline-orchestrator.md#7-requisitos-nao-funcionais` (RNF-01). | 🟡 |
| Desempenho | Os comandos `gameforge phase can-enter`, `gameforge pipeline show` e `gameforge next` devem responder em menos de 300 milissegundos. | `_reversa_sdd/sdd/pipeline-orchestrator.md#7-requisitos-nao-funcionais` (RNF-02). | 🟡 |
| Controle humano | 100% das transições entre fases e reaberturas devem ocorrer por confirmação explícita e gravar rastreabilidade em `.gameforge/checkpoints/`. | `_reversa_sdd/sdd/pipeline-orchestrator.md#7-requisitos-nao-funcionais` (RNF-03) e `#12-seguranca-e-privacidade`. | 🟡 |
| Usabilidade | A saída de `gameforge next` deve recomendar no máximo 1 próximo comando por tela em português acessível para iniciantes. | `_reversa_sdd/sdd/pipeline-orchestrator.md#7-requisitos-nao-funcionais` (RNF-04). | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Exibir mapa completo das 7 fases integrando agentes e comandos (RF-01)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge pipeline show --json"
  Então a saída lista exatamente as 7 fases em ordem com comandos "/start" a "/polish-release" e seus agentes ativos

Cenário: Bloquear tentativa de pular fases fora de ordem (RF-02, RN-01, EC-01)
  Dado um projeto na Fase 1 sem "docs/game/gdd.md"
  Quando o usuário executa "gameforge phase can-enter prototype --json"
  Então o sistema retorna allowed igual a false, código de saída 1 e recommended_command igual a "/start" ou "/design-gdd"

Cenário: Gerar roteiro adaptativo de entrevista para ideia vaga na Fase 1 (RF-03)
  Dado um usuário que não tem detalhes do jogo definidos
  Quando o sistema executa "gameforge phase start-guide --clarity vague --json"
  Então retorna lista estruturada de perguntas guiadas sobre gênero 2D, tema, referências e escopo

Cenário: Controlar fila de features garantindo uma feature por vez na Fase 5 (RF-04, RN-03)
  Dado um projeto com duas features cadastradas "movimento-jogador" e "sistema-pontos"
  Quando o usuário inicia "movimento-jogador" e tenta iniciar "sistema-pontos" antes de concluir ou pausar
  Então o sistema bloqueia a segunda feature com código de saída 1 indicando que "movimento-jogador" está ativa
  E após pausar ou concluir "movimento-jogador", permite iniciar "sistema-pontos"

Cenário: Tratar feature inexistente no backlog com sugestão guiada (RF-04, EC-02)
  Dado um projeto com backlog preenchido sem a feature "voo-espacial"
  Quando o usuário executa "gameforge feature start voo-espacial"
  Então o sistema retorna código de saída 1, lista as features existentes e orienta cadastrá-la via "gameforge feature add"

Cenário: Bloquear entrada na Fase 7 quando houver bug blocker aberto em QA (RF-05, RN-04)
  Dado um projeto na Fase 6 cujo "docs/qa/qa-report.md" contém 1 bug blocker em status open
  Quando o sistema executa "gameforge phase can-enter release --json"
  Então retorna allowed igual a false com open_blockers igual a 1 e orienta corrigir o bug antes de "/polish-release"

Cenário: Orientar retomada com exatamente 1 próximo comando em gameforge next (RF-06, RN-06)
  Dado um projeto pausado no meio da feature "movimento-jogador" na Fase 5
  Quando o usuário retorna dias depois e executa "gameforge next"
  Então o terminal exibe um resumo curto do progresso e exatamente 1 próximo comando recomendado para retomar "movimento-jogador"

Cenário: Reabrir fase anterior com motivo e sinalizar fases dependentes para revalidação (RF-07, RN-05)
  Dado um projeto que já concluiu as fases 1, 2 e 3
  Quando o usuário executa "gameforge phase reopen design --reason 'Refinar controles'"
  Então o sistema grava um checkpoint de auditoria, retorna current_phase para "design" e marca "prototype" em needs_revalidation
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 e RF-02 (Mapa oficial das 7 fases e validação determinística `can-enter`) | Must | Núcleo de governança que impede pulos de fase e integra os Módulos 1–4. |
| RF-04 e RF-05 (Fila de 1 feature por vez na Fase 5 e gate de blockers de QA para Fase 7) | Must | Garante controle de tokens durante a produção e qualidade antes do lançamento. |
| RF-06 (Comando único `gameforge next`) | Must | Principal ponto de entrada para o Criador de Jogos Iniciante nunca se perder no terminal. |
| RF-03 (Guia adaptativo de clareza em `/start`) | Must | Adapta a entrevista inicial desde ideias vagas até conceitos estruturados. |
| RF-07 (Reabertura controlada `phase reopen`) | Should | Permite refinar decisões anteriores com rastreabilidade sem quebrar a integridade do pipeline. |

## 9. Esclarecimentos

### Sessão 2026-12-17

- **Q:** Sobre `RN-07`: em jogos 2D minimalistas, como a Fase 4 (`art_audio` / `/art-pipeline`) deve se comportar no gate da Fase 5?
  **R:** Sempre exigir `docs/game/art-audio-plan.md` validado (permitindo `N/A — Justificativa:` nas seções não aplicáveis) — garante registro mínimo mesmo em jogos minimalistas.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para o módulo `pipeline-orchestrator` | reversa |
| 2026-12-17 | Dúvida `RN-07` esclarecida via `/reversa-clarify` (sempre exigir `art-audio-plan.md` validado aceitando `N/A — Justificativa:`) | reversa-clarify |
