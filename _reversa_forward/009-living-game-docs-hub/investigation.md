# Investigation: Hub Vivo de Documentação de Jogos (`living-game-docs-hub`)

> Identificador: `009-living-game-docs-hub`
> Data: `2026-12-18`

## Pontos de integração encontrados no código existente

1. `src/gameforge/state.py`:
   - `ProjectState` possui `schema_version`, `project_name`, `current_phase`, `phase_status`, `active_feature`, `selected_engine`, `engine_commands`, `completed_phases`, `needs_revalidation`, `feature_queue`, `artifacts`, `last_checkpoint_id`.
   - Podemos adicionar campos opcionais 100% retrocompatíveis com `from_dict()`:
     - `active_doc: str | None = None` (ex.: `"mechanic:andar"` ou caminho relativo do MD modular ativo para retomada instantânea)
     - `doc_hub: list[dict[str, Any]] = field(default_factory=list)` (registro de docs modulares: `category`, `slug`, `title`, `path`, `status`, `updated_at`)
     - `story_summary: str | None = None` (sinopse curta exibida no `docs/GAME_INDEX.md`)
   - `init_project()` cria `docs/game/`, `docs/features/`, `docs/qa/` — estender para criar também `docs/story/`, `docs/mechanics/`, `docs/world/`, `docs/enemies/`, `docs/systems/` e chamar `init_docs_hub()`.

2. `src/gameforge/context.py`:
   - `test_context_manifest.py` valida que na Fase 5 `total_files <= 4` e que `game-brief.md`, `context-digest.md` e `movimento-jogador.md` estejam presentes.
   - Portanto, `build_context_manifest()` deve manter o comportamento exato de `"files"` e acrescentar `"game_index"` como metadado de primeira classe (path, chars, estimated_tokens, status) + `"active_doc"` quando houver foco ativo no hub.

3. `src/gameforge/skills_installer.py`:
   - `test_skills_installer.py` e `test_cli_agents_skills.py` verificam `root_skills_count` e `installed_count`.
   - Adicionando o novo skill raiz `gameforge-docs-hub` (`/game-doc`), o pacote passa de 8 para 9 skills raiz (+ 19 agentes = 28 arquivos). Os testes correspondentes devem ser atualizados e registrados em `legacy-impact.md`.

4. `src/gameforge/checkpoints.py`, `src/gameforge/pipeline.py`, `src/gameforge/engine_advisor.py`:
   - Podem invocar um helper seguro `refresh_game_index_if_present(project_root)` após alterações de estado para manter `docs/GAME_INDEX.md` sempre atualizado sem quebrar projetos antigos.
