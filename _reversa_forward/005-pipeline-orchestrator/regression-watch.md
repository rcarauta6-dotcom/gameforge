# Regression Watch: `005-pipeline-orchestrator`

> Identificador da feature: `005-pipeline-orchestrator`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/sdd/pipeline-orchestrator.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡 das specs SDD, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_sdd/sdd/pipeline-orchestrator.md#61` | `RF-01` / `RF-02` / `RN-01` / `RN-07`: 7 fases com gates determinísticos; `art-audio-plan.md` sempre exigido para Fase 5 (aceitando `N/A — Justificativa:`). | Confirmar bloqueio de pulo de fases e aprovação de minimalista com `N/A`. |
| W002 | `_reversa_sdd/sdd/pipeline-orchestrator.md#61` | `RF-03`: `phase start-guide` adapta perguntas para `vague`, `partial` e `clear`. | Confirmar número de perguntas por nível. |
| W003 | `_reversa_sdd/sdd/pipeline-orchestrator.md#61` | `RF-04` / `RN-03`: fila de features garante máximo 1 `in_progress` por vez e sincroniza `docs/features/backlog.md`. | Confirmar bloqueio de feature concorrente e pausa/retomada. |
| W004 | `_reversa_sdd/sdd/pipeline-orchestrator.md#61` | `RF-05` / `RN-04`: bugs `blocker` em `qa-report.md` bloqueiam `phase can-enter release`. | Confirmar `allowed = false` com `open_blockers > 0`. |
| W005 | `_reversa_sdd/sdd/pipeline-orchestrator.md#61` | `RF-06` / `RN-06`: `gameforge next` exibe resumo curto e exatamente 1 próximo comando. | Confirmar resposta em `< 300ms` para todos os estados. |
| W006 | `_reversa_sdd/sdd/pipeline-orchestrator.md#61` | `RF-07` / `RN-05`: `phase reopen` grava checkpoint e marca fases posteriores já iniciadas/concluídas em `needs_revalidation`. | Confirmar limpeza automática de `needs_revalidation` ao reconcluir. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
