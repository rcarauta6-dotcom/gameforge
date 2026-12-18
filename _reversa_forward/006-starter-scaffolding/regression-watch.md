# Regression Watch: `006-starter-scaffolding`

> Identificador da feature: `006-starter-scaffolding`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/sdd/engine-adapter-advisor.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡 das specs SDD, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_forward/006-starter-scaffolding/requirements.md#5` | `RF-01`: starter `web-html5` gera 6 arquivos com scripts `dev`/`test`/`build`/`package:desktop` e `electron/main.cjs`. | Confirmar `package.json` válido e `node --test` passando quando Node disponível. |
| W002 | `_reversa_forward/006-starter-scaffolding/requirements.md#5` | `RF-02`: starter `pygame` separa `game_core.py` da janela gráfica permitindo `gameforge test` passar imediatamente. | Executar `init -> engine select pygame -> scaffold -> test`. |
| W003 | `_reversa_forward/006-starter-scaffolding/requirements.md#5` | `RF-03`: starter `godot4-2d` cria `project.godot` v5, `scenes/Main.tscn`, `scripts/player.gd` e `tests/test_smoke.gd`. | Confirmar estrutura Godot 4 válida. |
| W004 | `_reversa_forward/006-starter-scaffolding/requirements.md#5` | `RF-04` / `RF-05`: inferência de `selected_engine`, proteção contra conflito sem `--force`, `--dry-run` e rollback em erro de E/S. | Confirmar zero sobrescrita sem `--force` e zero parcial em erro. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
