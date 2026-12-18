# Data Delta: `009-living-game-docs-hub`

> Identificador: `009-living-game-docs-hub`
> Data: `2026-12-18`

## Alterações em `.gameforge/state.json` (retrocompatível, `schema_version: "1.0"`)

Novos campos opcionais (default seguro quando ausentes em arquivos antigos):

| Campo | Tipo | Default | Descrição |
|-------|------|---------|-----------|
| `active_doc` | `string \| null` | `null` | Identificador `<category>:<slug>` do MD modular ativo para retomada instantânea (ex.: `enemy:inimigo-tiro`). |
| `story_summary` | `string \| null` | `null` | Sinopse curta (1–3 frases) da história/visão exibida no topo de `docs/GAME_INDEX.md`. |
| `doc_hub` | `list[object]` | `[]` | Lista de entradas de documentos vivos (`category`, `slug`, `title`, `path`, `status`, `updated_at`). |

## Novos artefatos físicos criados no workspace do jogo

- `docs/GAME_INDEX.md` — Índice mestre compacto (`<= 120` linhas), sempre atualizado.
- `docs/story/historia.md` — História viva e diário de decisões/ideias do jogo.
- `docs/mechanics/<slug>.md` — MDs de mecânicas (andar, pular, tiro, inventário, etc.).
- `docs/world/<slug>.md` — MDs de cenários, mapas, biomas e níveis.
- `docs/enemies/<slug>.md` — MDs de inimigos, padrões de ataque e chefes.
- `docs/systems/<slug>.md` — MDs de sistemas transversais (save/load, HUD, áudio, física).
