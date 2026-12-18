# Regression Watch: `008-interactive-wizard`

> Identificador da feature: `008-interactive-wizard`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/personas.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_forward/008-interactive-wizard/requirements.md#5` | `RF-01` / `RF-02`: onboarding automático em pasta vazia criando projeto + instalando Agent Skills. | Testar `ScriptedIO` em pasta vazia e cancelamento com nome vazio. |
| W002 | `_reversa_forward/008-interactive-wizard/requirements.md#5` | `RF-03`–`RF-05`: menu numerado 1–7 + resiliência contra `GameForgeError`, opção inválida e EOF sem stack trace. | Rodar fluxo completo em `tests/test_wizard.py` e `tests/test_cli_wizard.py`. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
