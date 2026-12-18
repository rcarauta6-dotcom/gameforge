# Legacy Impact: `005-pipeline-orchestrator`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + specs SDD (`_reversa_sdd/sdd/pipeline-orchestrator.md`).
> Data: `2026-12-17`
> Identificador da feature: `005-pipeline-orchestrator`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/errors.py` | `pipeline-orchestrator` | componente-novo | LOW | Exceções `PhaseGateBlockedError` e `FeatureQueueError`. |
| `src/gameforge/state.py` | `pipeline-orchestrator` | componente-novo | MEDIUM | Campos opcionais retrocompatíveis `feature_queue` e `needs_revalidation` em `ProjectState`. |
| `src/gameforge/checkpoints.py` | `pipeline-orchestrator` | componente-novo | LOW | Limpeza automática de `needs_revalidation` ao concluir uma fase reaberta. |
| `src/gameforge/pipeline.py` | `pipeline-orchestrator` | componente-novo | HIGH | Máquina de estados das 7 fases, gates determinísticos (Módulos 2–4), guia adaptativo `/start`, fila de 1 feature por vez sincronizada com `backlog.md`, reabertura auditada e `gameforge next`. |
| `src/gameforge/cli.py` | `pipeline-orchestrator` | componente-novo | MEDIUM | Subcomandos `pipeline show`, `phase can-enter/start-guide/reopen`, `feature add/list/start/pause/done` e `next`. |
| `tests/test_pipeline.py` | `pipeline-orchestrator` | componente-novo | LOW | Testes unitários da jornada completa das 7 fases, gates, blockers QA, fila e reabertura. |
| `tests/test_cli_pipeline.py` | `pipeline-orchestrator` | componente-novo | LOW | Testes ponta a ponta de subprocesso CLI atravessando as 7 fases completas. |
| `README.md` | `pipeline-orchestrator` | componente-novo | LOW | Documentação completa da v1 do GameForge (5/5 módulos implementados). |

## Diff conceitual por componente

- **`pipeline-orchestrator` (`_reversa_sdd/sdd/pipeline-orchestrator.md`):** implementado fechando o ciclo completo dos 5 módulos do GameForge com 63/63 testes passando. Integra estado/checkpoints (Módulo 1), validação/templates (Módulo 2), agentes/skills (Módulo 3) e consultor agnóstico de engine (Módulo 4) em uma única experiência guiada de 7 fases.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
