# Actions: Orquestrador do Pipeline de 7 Fases (`pipeline-orchestrator`)

> Identificador: `005-pipeline-orchestrator`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/005-pipeline-orchestrator/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 8 |
| Paralelizáveis (`[//]`) | 2 |
| Maior cadeia de dependência | 6 (`T001 → T004 → T005 → T006 → T007 → T008`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar exceções de orquestração (`PhaseGateBlockedError`, `FeatureQueueError`) | - | `[//]` | `src/gameforge/errors.py` | 🟡 | [X] |
| T002 | Estender `ProjectState` de forma retrocompatível com `feature_queue` e `needs_revalidation` | - | `[//]` | `src/gameforge/state.py` | 🟢 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | Criar testes unitários dos gates das 7 fases, `start-guide`, fila de 1 feature por vez, blocker de QA, `phase reopen`, `next` e jornada completa | T001, T002 | - | `tests/test_pipeline.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Implementar `show_pipeline`, `can_enter_phase` (integrando Módulo 2, 3 e 4), `get_start_guide` e `reopen_phase` | T001, T002 | - | `src/gameforge/pipeline.py` | 🟢 | [X] |
| T005 | Implementar fila de features (`add`/`list`/`start`/`pause`/`done` sincronizada com `backlog.md`) e `recommend_next_action` (`gameforge next`) | T004 | - | `src/gameforge/pipeline.py` | 🟡 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | Estender `src/gameforge/cli.py` com subcomandos `pipeline show`, `phase can-enter/start-guide/reopen`, `feature add/list/start/pause/done` e `next` | T005 | - | `src/gameforge/cli.py` | 🟡 | [X] |
| T007 | Criar testes ponta a ponta via subprocesso cobrindo jornada completa das 7 fases e `gameforge next` | T006 | - | `tests/test_cli_pipeline.py` | 🟡 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T008 | Rodar suíte completa (`unittest`), validar latência `< 300ms` e finalizar `README.md` da v1 completa do GameForge | T003, T007 | - | `README.md` | 🟡 | [X] |

## Notas de execução

- 2026-12-17: Todas as 8 ações executadas com sucesso; 63/63 testes `unittest` (todos os 5 módulos do GameForge + jornada completa das 7 fases) aprovados e latência < 300ms confirmada.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
