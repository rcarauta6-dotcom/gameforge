# Interface Contract: CLI `pipeline`, `phase`, `feature` e `next`

> Identificador: `005-pipeline-orchestrator`
> Data: `2026-12-17`

## 1. `gameforge pipeline show [--project-dir <dir>] [--json]`
- Lista as 7 fases com comando, agentes ativos, artefatos esperados, status (`completed`, `current`, `needs_revalidation`, `pending`). Código `0`.

## 2. `gameforge phase can-enter <fase> [--project-dir <dir>] [--json]`
- Retorna código `0` se `allowed == true`, ou código `1` se bloqueado com `missing_prerequisites`, `recommended_command` e `open_blockers` (para `release`).

## 3. `gameforge phase start-guide --clarity <vague|partial|clear> [--json]`
- Retorna o roteiro de perguntas guiadas da Fase 1 (`/start`) adaptado ao nível de clareza da ideia do usuário. Código `0`.

## 4. `gameforge phase reopen <fase> --reason "<motivo>" [--project-dir <dir>] [--json]`
- Reabre fase anterior concluída, grava checkpoint de auditoria, move `current_phase` para `<fase>` e adiciona fases subsequentes concluídas em `needs_revalidation`.

## 5. `gameforge feature add/list/start/pause/done`
- `feature add <slug> --title "<titulo>" [--depends-on F-01]`
- `feature list [--json]`
- `feature start <slug> [--json]` — bloqueia se outra feature estiver `in_progress` (`RN-03`) ou se `<slug>` não existir (`EC-02`).
- `feature pause [--summary "<nota>"] [--json]` — pausa a feature ativa e salva checkpoint.
- `feature done <slug> [--summary "<nota>"] [--json]` — marca `done`, limpa `active_feature` e salva checkpoint.

## 6. `gameforge next [--project-dir <dir>] [--json]`
- Exibe resumo curto (<= 3 linhas) e exatamente 1 próximo comando recomendado (`recommended_command`) em português simples. Código `0`.
