# Regression Watch: `009-living-game-docs-hub`

> Identificador da feature: `009-living-game-docs-hub`
> Data: `2026-12-18`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + adendos `001`–`008`)

## Watch principal (regras 🟢)

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_forward/009-living-game-docs-hub/requirements.md#5` | `RF-01` / `RN-01`: `gameforge init` sempre cria `docs/GAME_INDEX.md` (`<= 120` linhas) e `docs/story/historia.md`. | `tests/test_docs_hub.py::test_init_project_creates_game_index_and_story_automatically` |
| W002 | `_reversa_forward/009-living-game-docs-hub/requirements.md#5` | `RF-02` / `RF-03` / `RN-03`: criação e atualização de MDs modulares (`mechanic`, `enemy`, `world`, `system`) com checklists reais lidos do disco. | `tests/test_docs_hub.py::test_create_and_update_mechanic_enemy_world_docs_and_sync_index` |
| W003 | `_reversa_forward/009-living-game-docs-hub/requirements.md#5` | `RF-05` / `RN-06`: retomada instantânea (`gameforge resume`) mantendo teto `<= 4` arquivos em `context.files` na Fase 5. | `tests/test_docs_hub.py` + `tests/test_context_manifest.py` |
