# Actions: Consultor Agnóstico de Engine e Setup (`engine-adapter-advisor`)

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/004-engine-adapter-advisor/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 8 |
| Paralelizáveis (`[//]`) | 2 |
| Maior cadeia de dependência | 6 (`T001 → T004 → T005 → T006 → T007 → T008`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar exceções de engine (`EngineNotConfiguredError`, `UnknownEngineProfileError`, `EngineCommandError`) | - | `[//]` | `src/gameforge/errors.py` | 🟡 | [X] |
| T002 | Estender `ProjectState` de forma retrocompatível com campo opcional `engine_commands` | - | `[//]` | `src/gameforge/state.py` | 🟢 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | Criar testes unitários de `env check` (com timeout `EC-01`), `profiles` (`web-html5` Electron/Tauri), `recommend`, `select`, `custom`, `env verify` e `run`/`test`/`build` (`EC-02`–`EC-04`) | T001, T002 | - | `tests/test_engine_advisor.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Implementar `check_environment`, catálogo `ENGINE_PROFILES` (incluindo Electron/Tauri em `web-html5`), `recommend_engines` e `select_engine` com geração de `docs/game/tech-stack.md` | T001, T002 | - | `src/gameforge/engine_advisor.py` | 🟢 | [X] |
| T005 | Implementar `verify_environment` (com guia copiável por SO) e `run_engine_command` transparente sem `shell=True` | T004 | - | `src/gameforge/engine_advisor.py` | 🟡 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | Estender `src/gameforge/cli.py` com subcomandos `env check/verify`, `engine profiles/recommend/select`, `run`, `test` e `build` | T005 | - | `src/gameforge/cli.py` | 🟡 | [X] |
| T007 | Criar testes ponta a ponta via subprocesso para `env`, `engine`, `run`, `test` e `build` | T006 | - | `tests/test_cli_engine_advisor.py` | 🟡 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T008 | Rodar suíte completa (`unittest`), validar `env check < 2s` e atualizar `README.md` | T003, T007 | - | `README.md` | 🟡 | [X] |

## Notas de execução

- 2026-12-17: Todas as 8 ações executadas com sucesso; 57/57 testes `unittest` (Módulos 1 + 2 + 3 + 4) aprovados e `env check` validado abaixo de 2s.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
