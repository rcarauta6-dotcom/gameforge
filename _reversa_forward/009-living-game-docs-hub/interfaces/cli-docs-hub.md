# Interface CLI: Hub Vivo de Documentação & Retomada (`009-living-game-docs-hub`)

## Comandos novos

- `gameforge hub sync [--max-lines 120] [--json] [--project-dir <dir>]`
- `gameforge hub list [--category mechanic|world|enemy|system|story] [--json] [--project-dir <dir>]`
- `gameforge hub create <category> <slug> --title "<título>" [--summary "<resumo>"] [--active] [--overwrite] [--json] [--project-dir <dir>]`
- `gameforge hub update <category> <slug> [--status planned|in_progress|done|blocked] [--approved "<item>"]... [--done "<item>"]... [--todo "<item>"]... [--note "<nota>"] [--active] [--json] [--project-dir <dir>]`
- `gameforge hub questions <category> [--title "<título>"] [--json]`
- `gameforge story note "<texto>" [--summary "<sinopse>"] [--json] [--project-dir <dir>]`
- `gameforge resume [--json] [--project-dir <dir>]`

## Campos principais do JSON de `gameforge resume --json`

```json
{
  "project_name": "meu-jogo",
  "index_path": "docs/GAME_INDEX.md",
  "story_path": "docs/story/historia.md",
  "selected_engine": "unreal-5.9",
  "current_phase": "implementation",
  "last_checkpoint_id": "20261218-...",
  "active_doc": {
    "key": "enemy:inimigo-tiro",
    "category": "enemy",
    "slug": "inimigo-tiro",
    "title": "Inimigo Atirador",
    "path": "docs/enemies/inimigo-tiro.md",
    "status": "in_progress",
    "approved_items": ["..."],
    "done_items": ["..."],
    "todo_items": ["..."]
  },
  "recommended_read_order": ["docs/GAME_INDEX.md", "docs/enemies/inimigo-tiro.md"],
  "next_command": "...",
  "guidance_ptbr": "..."
}
```
