# Legacy Impact: `007-procedural-assets-generator`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + `_reversa_sdd/ideation.md`.
> Data: `2026-12-17`
> Identificador da feature: `007-procedural-assets-generator`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/io_utils.py` | `cli-state-engine` | componente-novo | LOW | Nova função `atomic_write_bytes` para escrita binária atômica. |
| `src/gameforge/errors.py` | `cli-state-engine` | componente-novo | LOW | Nova exceção `AssetPresetNotFoundError`. |
| `src/gameforge/assets_gen.py` | `procedural-assets-generator` | componente-novo | HIGH | Encoder PNG RGBA puro (`struct`+`zlib`) + sintetizador WAV 16-bit PCM puro (`wave`+`math`), 6 sprites x 4 paletas, 6 SFX, `generate_asset_pack` e manifesto. |
| `src/gameforge/cli.py` | `procedural-assets-generator` | componente-novo | MEDIUM | Subcomandos `gameforge assets list/sprite/sfx/generate-pack`. |
| `src/gameforge/skills_installer.py` | `studio-agents-registry` | componente-novo | LOW | Atualização do skill `gameforge-art-pipeline` para indicar `gameforge assets generate-pack`. |
| `tests/test_assets_gen.py` | `procedural-assets-generator` | componente-novo | LOW | Testes unitários validando chunks/CRC32 PNG, WAV PCM, performance `< 300ms`, conflito e path traversal. |
| `tests/test_cli_assets.py` | `procedural-assets-generator` | componente-novo | LOW | Testes ponta a ponta via subprocesso para `gameforge assets`. |
| `README.md` | `procedural-assets-generator` | componente-novo | LOW | Documentação do Módulo 7 (`gameforge assets`). |

## Diff conceitual por componente

- **`procedural-assets-generator` (v1.2):** entrega geração procedural local zero-dependências de sprites 2D PNG RGBA e efeitos WAV 16-bit PCM na Fase 4 com 75/75 testes passando.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
