# Interface Contract: CLI `gameforge scaffold`

> Identificador: `006-starter-scaffolding`
> Data: `2026-12-17`

## `gameforge scaffold [perfil] [--dry-run] [--force] [--project-dir <dir>] [--json]`
- `perfil` (opcional): `web-html5 | pygame | godot4-2d`. Quando omitido, usa `state.selected_engine`.
- `--dry-run`: retorna a lista de arquivos planejados sem gravar nada em disco (código `0`).
- `--force`: autoriza sobrescrever arquivos já existentes.
- Códigos de saída: `0` sucesso; `1` engine ausente, perfil `custom`/inválido ou conflito sem `--force`; `2` erro de E/S/permissão (com rollback limpo).
