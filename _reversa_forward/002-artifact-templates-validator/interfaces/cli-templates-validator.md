# Interface Contract: CLI `template`, `validate` e `digest`

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`

## 1. `gameforge template list [--json]`
- Lista os 8 templates oficiais (`type`, `phase`, `default_path`, `description`). Código de saída: `0`.

## 2. `gameforge template init <tipo> [--feature <slug>] [--overwrite] [--project-dir <dir>] [--json]`
- Instancia o template no caminho padrão (para `feature-spec`, exige `--feature <slug>`, gerando `docs/features/<slug>.md`).
- Se o arquivo já existir e `--overwrite` não for passado, preserva o arquivo intacto e retorna código `1` com sugestão explícita.
- Grava atomicamente UTF-8 sem BOM e registra o caminho em `.gameforge/state.json#artifacts` (se o workspace estiver inicializado).

## 3. `gameforge validate [<caminho> --type <tipo> | --all] [--project-dir <dir>] [--json]`
- Valida um arquivo específico (ou todos os artefatos registrados em `state.artifacts` quando `--all` for usado).
- Códigos de saída:
  - `0`: `passed == true` (todas as regras satisfeitas; para `game-brief` e `gdd`, exige `score >= 80`; para `qa-report`, exige `open_blockers == 0`; para `release-checklist`, exige `unchecked_items == 0`).
  - `1`: `passed == false` ou arquivo ausente (`MISSING`) ou argumentos inválidos.
  - `2`: erro de leitura/codificação UTF-8 inválida (`EC-01`) ou violação de segurança de caminho.

## 4. `gameforge digest build [--max-lines 120] [--project-dir <dir>] [--json]`
- Gera `docs/game/context-digest.md` atomicamente com no máximo `--max-lines` linhas (padrão `120`, mínimo aceito `20`).
- Registra `"context-digest": "docs/game/context-digest.md"` em `.gameforge/state.json`.
- Retorna JSON contendo `path`, `lines`, `chars`, `estimated_tokens` e `sources`.
