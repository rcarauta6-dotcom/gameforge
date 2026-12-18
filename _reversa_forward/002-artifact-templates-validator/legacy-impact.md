# Legacy Impact: `002-artifact-templates-validator`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + specs SDD (`_reversa_sdd/sdd/artifact-templates-validator.md`).
> Data: `2026-12-17`
> Identificador da feature: `002-artifact-templates-validator`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/errors.py` | `artifact-templates-validator` | componente-novo | LOW | Novas exceções `TemplateNotFoundError`, `ArtifactAlreadyExistsError`, `InvalidArtifactTypeError`. |
| `src/gameforge/templates.py` | `artifact-templates-validator` | componente-novo | HIGH | Catálogo dos 8 templates oficiais das 7 fases e inicialização atômica sem sobrescrita (`RF-01`, `RF-02`). |
| `src/gameforge/validator.py` | `artifact-templates-validator` | componente-novo | HIGH | Validador determinístico com normalização de acentos, `N/A — Justificativa:`, regras QA/Release e score `0–100` (`>= 80`) para `game-brief` e `gdd` (`RF-03`–`RF-05`, `RN-07`). |
| `src/gameforge/digest.py` | `artifact-templates-validator` | componente-novo | MEDIUM | Gerador de `docs/game/context-digest.md` limitado a `<= 120` linhas e registrado em `state.artifacts` (`RF-06`). |
| `src/gameforge/cli.py` | `artifact-templates-validator` | componente-novo | MEDIUM | Novos subcomandos `template list/init`, `validate` (`--type`/`--all`) e `digest build` (`--max-lines`) com `--json`. |
| `tests/test_templates.py` | `artifact-templates-validator` | componente-novo | LOW | Testes unitários do catálogo e inicialização segura de templates. |
| `tests/test_validator.py` | `artifact-templates-validator` | componente-novo | LOW | Testes unitários de validação, score `0–100`, blockers QA, release checklist, encoding e benchmark 500 KB < 250 ms. |
| `tests/test_digest.py` | `artifact-templates-validator` | componente-novo | LOW | Testes unitários de teto de 120 linhas e integração direta com `gameforge context`. |
| `tests/test_cli_templates_validator.py` | `artifact-templates-validator` | componente-novo | LOW | Testes ponta a ponta de subprocesso CLI para `template`, `validate` e `digest`. |
| `README.md` | `artifact-templates-validator` | componente-novo | LOW | Documentação dos comandos do Módulo 2. |

## Diff conceitual por componente

- **`artifact-templates-validator` (`_reversa_sdd/sdd/artifact-templates-validator.md`):** implementado sobre a fundação do Módulo 1 sem quebrar nenhum teste anterior (37/37 passando). Entrega os 8 templates oficiais, o validador determinístico com score `0–100` (`>= 80`) para `game-brief` e `gdd`, contagem de blockers em `qa-report`, checagem de checklist de loja em `release-checklist` e gerador automático de `context-digest.md`.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
