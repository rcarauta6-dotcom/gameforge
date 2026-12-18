# Actions: Hub Vivo de Documentação de Jogos & Retomada Instantânea (`living-game-docs-hub`)

> Identificador: `009-living-game-docs-hub`
> Data: `2026-12-18`
> Roadmap: `_reversa_forward/009-living-game-docs-hub/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 7 |
| Paralelizáveis (`[//]`) | 0 |
| Maior cadeia de dependência | 5 (`T001 → T002 → T003 → T005 → T007`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Estender `ProjectState` em `src/gameforge/state.py` com campos retrocompatíveis (`active_doc`, `story_summary`, `doc_hub`) e criação automática do Hub Vivo no `init_project` | - | - | `src/gameforge/state.py` | 🟢 | [X] |

## Fase 2, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Implementar `src/gameforge/docs_hub.py` (`init_docs_hub`, `create_hub_doc`, `update_hub_doc`, `append_story_note`, `list_hub_docs`, `sync_game_index`, `get_discovery_questions`, `build_resume_brief`, `refresh_game_index_if_present`) | T001 | - | `src/gameforge/docs_hub.py` | 🟢 | [X] |

## Fase 3, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | Integrar atualização automática do índice mestre e contexto em `context.py`, `checkpoints.py`, `pipeline.py` e `engine_advisor.py` | T002 | - | `src/gameforge/context.py` | 🟢 | [X] |
| T004 | Atualizar `src/gameforge/skills_installer.py` com protocolo anti-amnésia em `gameforge/SKILL.md` e novo skill `gameforge-docs-hub` (`/game-doc`) | T002 | - | `src/gameforge/skills_installer.py` | 🟢 | [X] |
| T005 | Expor subcomandos `gameforge hub ...`, `gameforge story note` e `gameforge resume` em `src/gameforge/cli.py` e integrar menu no `src/gameforge/wizard.py` | T002 | - | `src/gameforge/cli.py` | 🟢 | [X] |

## Fase 4, Testes e Verificação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | Criar testes unitários completos (`tests/test_docs_hub.py`) e ponta a ponta CLI (`tests/test_cli_docs_hub.py`), atualizando contagem de skills em `tests/test_skills_installer.py` e `tests/test_cli_agents_skills.py` | T003, T004, T005 | - | `tests/test_docs_hub.py` | 🟢 | [X] |
| T007 | Rodar suíte completa `unittest` e fechar artefatos Reversa (`legacy-impact.md`, `regression-watch.md`, `onboarding.md`, `progress.jsonl`, adendo `009`) | T006 | - | `_reversa_sdd/addenda/009-living-game-docs-hub.md` | 🟢 | [X] |

## Notas de execução

- 2026-12-18: Todas as 7 ações executadas com sucesso; 87/87 testes `unittest` aprovados.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-to-do` | reversa |
| 2026-12-18 | Execução concluída (`T001`–`T007`) e verificada com 87 testes | reversa |
