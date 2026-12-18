# Actions: Motor CLI, Estado e Checkpoints (`cli-state-engine`)

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/001-cli-state-engine/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 14 |
| Paralelizáveis (`[//]`) | 8 |
| Maior cadeia de dependência | 8 (`T002 → T003 → T008 → T009 → T010 → T012 → T013 → T014`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Criar `pyproject.toml` (PEP 621, `requires-python = ">=3.10"`, entrypoint `gameforge`) | - | `[//]` | `pyproject.toml` | 🟡 | [X] |
| T002 | Criar `src/gameforge/__init__.py` e `src/gameforge/__main__.py` com verificação de Python 3.10+ | - | `[//]` | `src/gameforge/__init__.py` | 🟡 | [X] |
| T003 | Implementar exceções de domínio e códigos de saída padronizados (`0/1/2/3`) | T002 | - | `src/gameforge/errors.py` | 🟡 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Criar testes unitários de escrita atômica UTF-8 sem BOM, erro de permissão e anti path-traversal | T002 | `[//]` | `tests/test_io_utils.py` | 🟡 | [X] |
| T005 | Criar testes de `init`, proteção contra sobrescrita (`RN-03`), `ProjectState` e estado corrompido (`EC-01`) | T002 | `[//]` | `tests/test_state_and_init.py` | 🟡 | [X] |
| T006 | Criar testes de snapshots, listagem, rotação de 50 regulares + backups (`RN-07`) e rollback (`RN-05`) | T002 | `[//]` | `tests/test_checkpoints_and_rollback.py` | 🟢 | [X] |
| T007 | Criar testes do manifesto mínimo de contexto (`≤ 4 .md` na Fase 5, tokens e `MISSING` em `EC-03`) | T002 | `[//]` | `tests/test_context_manifest.py` | 🟡 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T008 | Implementar escrita atômica (`atomic_write_text`, `atomic_write_json`) e validação de caminho seguro | T003 | - | `src/gameforge/io_utils.py` | 🟡 | [X] |
| T009 | Implementar constantes das 7 fases, `ProjectState`, `init_project`, `load_state`, `save_state` e próximo passo | T008 | - | `src/gameforge/state.py` | 🟡 | [X] |
| T010 | Implementar `CheckpointSnapshot`, gravação, listagem, rotação de 50 regulares + backups e rollback | T009 | `[//]` | `src/gameforge/checkpoints.py` | 🟢 | [X] |
| T011 | Implementar `build_context_manifest` (≤ 4 `.md` na Fase 5, detecção `MISSING` e estimativa de tokens) | T009 | `[//]` | `src/gameforge/context.py` | 🟡 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T012 | Implementar CLI (`init`, `status`, `resume`, `context`, `checkpoint save/list`, `rollback`, `--json`) | T010, T011 | - | `src/gameforge/cli.py` | 🟡 | [X] |
| T013 | Criar testes ponta a ponta de CLI via subprocesso cobrindo códigos `0/1/2/3` e todos os cenários Gherkin | T012 | - | `tests/test_cli_end_to_end.py` | 🟡 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T014 | Validar suíte completa (`unittest`), confirmar latência < 200ms e criar `README.md` inicial do GameForge | T004, T005, T006, T007, T013 | - | `README.md` | 🟡 | [X] |

## Notas de execução

- 2026-12-17: Todas as 14 ações executadas em cenário greenfield; 21/21 testes `unittest` aprovados e latência local < 200ms (init=10.0ms, status=2.3ms, checkpoint=4.0ms, context=3.7ms).

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
