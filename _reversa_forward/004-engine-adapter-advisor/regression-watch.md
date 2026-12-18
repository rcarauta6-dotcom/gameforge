# Regression Watch: `004-engine-adapter-advisor`

> Identificador da feature: `004-engine-adapter-advisor`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/sdd/engine-adapter-advisor.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡 das specs SDD, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_sdd/sdd/engine-adapter-advisor.md#61` | `RF-01` / `RN-01` / `EC-01`: `env check` somente leitura em `< 2s` com timeout `0.5s` por ferramenta. | Confirmar status `timeout` sem travamento. |
| W002 | `_reversa_sdd/sdd/engine-adapter-advisor.md#14` | `RN-07`: perfil `web-html5` inclui empacotamento desktop Electron/Tauri em `build` e `tech-stack.md`. | Confirmar `package:desktop` e `windows`/`linux`/`macos`. |
| W003 | `_reversa_sdd/sdd/engine-adapter-advisor.md#61` | `RF-03` / `RF-06`: `engine select` grava `selected_engine`, `engine_commands` e `docs/game/tech-stack.md`; `custom` exige 4 flags. | Confirmar erro quando flags faltam em `custom`. |
| W004 | `_reversa_sdd/sdd/engine-adapter-advisor.md#61` | `RF-04` / `RF-05` / `EC-02`–`EC-04`: `env verify` e wrappers transparentes `run`/`test`/`build` sem `shell=True`. | Confirmar bloqueio antes da Fase 3 e sugestão de `env verify` se binário sumir. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
