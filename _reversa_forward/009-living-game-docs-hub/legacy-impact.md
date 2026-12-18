# Legacy Impact: `009-living-game-docs-hub`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + `_reversa_sdd/addenda/001..008`.
> Data: `2026-12-18`
> Identificador da feature: `009-living-game-docs-hub`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente | Tipo | Severidade | Justificativa |
|-----------------|------------|------|------------|---------------|
| `src/gameforge/docs_hub.py` | `living-game-docs-hub` | componente-novo | HIGH | Motor do Hub Vivo (`docs/GAME_INDEX.md` `<= 120` linhas, `docs/story/historia.md`, MDs modulares com descoberta guiada e `build_resume_brief`). |
| `src/gameforge/state.py` | `cli-state-engine` | contrato-alterado | MEDIUM | Campos retrocompatíveis `active_doc`, `story_summary`, `doc_hub` e criação automática do Hub Vivo em `init_project()`. |
| `src/gameforge/context.py` | `cli-state-engine` | contrato-alterado | LOW | Expõe `game_index` e `active_doc` no manifesto de contexto sem quebrar limite `<= 4` de `files` na Fase 5. |
| `src/gameforge/checkpoints.py` | `cli-state-engine` | comportamento-estendido | LOW | Sincroniza automaticamente `docs/GAME_INDEX.md` quando presente após `save_checkpoint`. |
| `src/gameforge/engine_advisor.py` | `engine-adapter-advisor` | comportamento-estendido | LOW | Sincroniza `docs/GAME_INDEX.md` após `select_engine`. |
| `src/gameforge/pipeline.py` | `pipeline-orchestrator` | comportamento-estendido | LOW | Sincroniza `docs/GAME_INDEX.md` após `add_feature` e `start_feature`. |
| `src/gameforge/skills_installer.py` | `studio-agents-registry` | contrato-alterado | MEDIUM | Atualiza `gameforge/SKILL.md` com retomada por `docs/GAME_INDEX.md` e adiciona 9º skill raiz `gameforge-docs-hub` (`/game-doc`). |
| `src/gameforge/cli.py` | `cli-state-engine` | contrato-alterado | MEDIUM | Adiciona `gameforge hub ...`, `gameforge story note` e evolui `gameforge resume`. |
| `src/gameforge/wizard.py` | `interactive-wizard` | comportamento-estendido | LOW | Adiciona opções 4–7 no submenu de Documentos cobrindo Hub Vivo, História e Retomada. |
| `tests/test_docs_hub.py` | `living-game-docs-hub` | componente-novo | LOW | Testes unitários do Hub Vivo, limites de linha, descoberta guiada e retomada instantânea. |
| `tests/test_cli_docs_hub.py` | `living-game-docs-hub` | componente-novo | LOW | Teste ponta a ponta via subprocesso para `init`, `story note`, `hub`, `resume`. |
| `tests/test_skills_installer.py` / `tests/test_cli_agents_skills.py` | `studio-agents-registry` | contrato-alterado | LOW | Atualização da contagem de skills raiz de 8 para 9 (28 arquivos com 19 agentes). |

## Diff conceitual por componente

- **`living-game-docs-hub` (v1.4):** introduz documentação modular viva e índice mestre compacto garantindo continuidade imediata entre sessões de IA em qualquer engine.
