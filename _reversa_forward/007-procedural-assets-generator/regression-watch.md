# Regression Watch: `007-procedural-assets-generator`

> Identificador da feature: `007-procedural-assets-generator`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_forward/007-procedural-assets-generator/requirements.md#5` | `RF-01` / `RF-02`: 6 sprites x 4 paletas em PNG RGBA 8-bit com chunks/CRC32 válidos e escala `1..16`. | Validar assinatura PNG + CRC32 + dimensões exatas. |
| W002 | `_reversa_forward/007-procedural-assets-generator/requirements.md#5` | `RF-03`: 6 efeitos sonoros WAV 16-bit PCM mono 22050 Hz legíveis por `wave.open`. | Validar canais, sample width, taxa e frames > 0. |
| W003 | `_reversa_forward/007-procedural-assets-generator/requirements.md#5` | `RF-04` / `RF-05`: `generate-pack` gera 6 PNGs + 6 WAVs + `assets-manifest.json` + checkpoint em `< 300ms` sem sobrescrever sem `--force`. | Confirmar bloqueio sem `--force` e tempo `< 300ms`. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
