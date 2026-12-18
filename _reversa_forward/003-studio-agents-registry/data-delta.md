# Data Delta: `studio-agents-registry`

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`

## 1. Manifesto `.gameforge/skills-manifest.json`

```json
{
  "schema_version": "1.0",
  "gameforge_version": "0.1.0",
  "installed_at": "2026-12-17T22:55:00-03:00",
  "targets": ["antigravity"],
  "files": [
    {
      "path": ".agents/skills/gameforge/SKILL.md",
      "sha256": "<hex>"
    }
  ]
}
```

## 2. Entidade `AgentDefinition` (catálogo em memória e JSON CLI)

- `id`, `display_name`, `tier` (`1|2|3`), `reports_to`, `escalation_director`, `phases`, `required_inputs`, `produced_outputs`, `agent_doc_relpath`, `summary_ptbr`.
