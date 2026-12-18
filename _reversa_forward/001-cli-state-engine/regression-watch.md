# Regression Watch: `001-cli-state-engine`

> Identificador da feature: `001-cli-state-engine`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/sdd/cli-state-engine.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: nenhuma regra 🟢 foi extraída de código existente ainda. Os requisitos abaixo ganham peso de regressão quando uma futura extração `/reversa` sobre o código criado os confirmar como 🟢._

## Observações (itens 🟡 das specs SDD, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_sdd/sdd/cli-state-engine.md#61` | `RF-01` / `RN-03`: `gameforge init` cria estrutura modular e recusa sobrescrever projeto já existente. | Confirmar ausência de sobrescrita e criação de `.gameforge/state.json` + `docs/`. |
| W002 | `_reversa_sdd/sdd/cli-state-engine.md#61` | `RF-02` / `RN-02` / `RN-07`: gravação atômica de checkpoints + rotação dos últimos 50 regulares preservando backups de rollback. | Confirmar uso de escrita atômica UTF-8 sem BOM e preservação de `backup-*.json`. |
| W003 | `_reversa_sdd/sdd/cli-state-engine.md#61` | `RF-03` / `EC-01`: `gameforge status` exibe progresso `N/7` e detecta `state.json` corrompido sem sobrescrevê-lo. | Confirmar sugestão de `gameforge rollback <id>` em estado corrompido. |
| W004 | `_reversa_sdd/sdd/cli-state-engine.md#61` | `RF-04` / `RN-04` / `EC-03`: `gameforge context` limita a ≤ 4 `.md` na Fase 5 e sinaliza artefatos ausentes como `MISSING`. | Confirmar corte de features não relacionadas e estimativa de tokens. |
| W005 | `_reversa_sdd/sdd/cli-state-engine.md#61` | `RF-05` / `RN-05`: `gameforge rollback <id>` cria backup pré-rollback antes de restaurar snapshot anterior. | Confirmar criação de `backup-*.json` antes de substituir `state.json`. |
| W006 | `_reversa_sdd/sdd/cli-state-engine.md#61` | `RF-06`: `--json` emite exclusivamente JSON válido com código de saída `0` nos comandos de leitura. | Confirmar parse JSON estrito em `status`, `context` e `checkpoint list`. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
