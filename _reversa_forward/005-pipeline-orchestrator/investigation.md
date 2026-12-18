# Investigation: `pipeline-orchestrator`

> Identificador: `005-pipeline-orchestrator`
> Data: `2026-12-17`

## 1. Matriz determinística de gates das 7 fases

| Fase alvo | Fases anteriores obrigatórias | Verificações determinísticas de entrada |
|-----------|-------------------------------|-----------------------------------------|
| `ideation` (`/start`) | nenhuma | Projeto inicializado (`.gameforge/state.json`). |
| `design` (`/design-gdd`) | `ideation` | `docs/game/game-brief.md` validado (`PASS`, `score >= 80`). |
| `prototype` (`/prototype`) | `ideation`, `design` | `docs/game/gdd.md` validado (`PASS`, `score >= 80`). |
| `art_audio` (`/art-pipeline`) | `ideation`, `design`, `prototype` | `selected_engine` configurada, `docs/game/tech-stack.md` presente e `docs/game/prototype-report.md` validado (`PASS`). |
| `implementation` (`/implement-feature`) | `ideation`..`art_audio` | `docs/game/art-audio-plan.md` validado (`PASS`, aceitando `N/A — Justificativa:` em seções não aplicáveis conforme `RN-07`). |
| `qa` (`/qa-run`) | `ideation`..`implementation` | Nenhuma feature em estado `in_progress` ou `pending` bloqueando (ou fila de features concluída) + `implementation` em `completed_phases`. |
| `release` (`/polish-release`) | `ideation`..`qa` | `docs/qa/qa-report.md` validado (`PASS`) com `open_blockers == 0` (`release_ready == true`). |
