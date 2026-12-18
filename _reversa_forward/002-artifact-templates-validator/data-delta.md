# Data Delta: `artifact-templates-validator`

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`

## 1. Alterações em `.gameforge/state.json`

- **Schema:** permanece `schema_version = "1.0"` (zero migração necessária).
- **Uso do mapa `artifacts`:**
  - `game-brief` → `docs/game/game-brief.md`
  - `gdd` → `docs/game/gdd.md`
  - `prototype-report` → `docs/game/prototype-report.md`
  - `art-audio-plan` → `docs/game/art-audio-plan.md`
  - `backlog` → `docs/features/backlog.md`
  - `feature:<slug>` → `docs/features/<slug>.md`
  - `qa-report` → `docs/qa/qa-report.md`
  - `release-checklist` → `docs/game/release-checklist.md`
  - `context-digest` → `docs/game/context-digest.md`

## 2. Entidade `ArtifactValidationReport` (saída CLI `--json` e API Python)

```json
{
  "file_path": "docs/game/game-brief.md",
  "artifact_type": "game-brief",
  "passed": true,
  "score": 95,
  "min_score_required": 80,
  "score_breakdown": {
    "sections": 50,
    "content_quality": 25,
    "no_placeholders": 20
  },
  "missing_sections": [],
  "empty_sections": [],
  "unfilled_placeholders": [],
  "warnings": [],
  "metrics": {
    "required_sections_total": 5,
    "required_sections_found": 5
  }
}
```

Para `qa-report`, `metrics` inclui adicionalmente: `open_blockers`, `open_majors`, `open_minors`, `closed_bugs`, `release_ready`.
Para `release-checklist`, `metrics` inclui adicionalmente: `checked_items`, `unchecked_items`, `unchecked_labels`.
Para artefatos fora de `game-brief`/`gdd`, `score` e `min_score_required` são `null`.
