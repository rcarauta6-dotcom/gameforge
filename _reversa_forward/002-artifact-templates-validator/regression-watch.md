# Regression Watch: `002-artifact-templates-validator`

> Identificador da feature: `002-artifact-templates-validator`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/sdd/artifact-templates-validator.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡 das specs SDD, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_sdd/sdd/artifact-templates-validator.md#61` | `RF-01` / `RF-02` / `RN-02`: 8 templates oficiais versionados e inicialização sem sobrescrever sem `--overwrite`. | Confirmar `template list` == 8 e erro código 1 em init repetido. |
| W002 | `_reversa_sdd/sdd/artifact-templates-validator.md#61` | `RF-03` / `RN-03` / `RN-04`: normalização de acentos/caixa nos títulos, detecção de placeholders e aceitação de `N/A — Justificativa:`. | Confirmar `PASS` sem acentos e `FAIL` com linha do placeholder. |
| W003 | `_reversa_sdd/sdd/artifact-templates-validator.md#14` | `RN-07`: score determinístico `0–100` exigindo `score >= 80` para `game-brief` e `gdd`. | Confirmar bloqueio de rascunho raso com score `< 80`. |
| W004 | `_reversa_sdd/sdd/artifact-templates-validator.md#61` | `RF-04` / `RN-05`: contagem de bugs `blocker` abertos em `qa-report.md` (`release_ready = false`). | Confirmar `open_blockers > 0` => `passed = false`. |
| W005 | `_reversa_sdd/sdd/artifact-templates-validator.md#61` | `RF-05`: contagem de itens `[ ]` desmarcados em `release-checklist.md`. | Confirmar `unchecked_items > 0` => `passed = false`. |
| W006 | `_reversa_sdd/sdd/artifact-templates-validator.md#61` | `RF-06` / `RN-06`: `context-digest.md` com `<= 120` linhas e seleção automática por `gameforge context`. | Confirmar limite de linhas e substituição do GDD completo na Fase 5. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
