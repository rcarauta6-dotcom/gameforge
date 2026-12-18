# Legacy Impact: `008-interactive-wizard`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + `_reversa_sdd/personas.md`.
> Data: `2026-12-17`
> Identificador da feature: `008-interactive-wizard`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/wizard.py` | `interactive-wizard` | componente-novo | HIGH | Assistente interativo guiado com onboarding e 7 áreas operacionais integrando os Módulos 1–7 sem dependências externas. |
| `src/gameforge/cli.py` | `interactive-wizard` | componente-novo | LOW | Exposição do subcomando `gameforge wizard [--project-dir <dir>]`. |
| `tests/test_wizard.py` | `interactive-wizard` | componente-novo | LOW | Testes unitários determinísticos com `ScriptedIO` cobrindo onboarding, submenus 1–7, erros amigáveis e EOF. |
| `tests/test_cli_wizard.py` | `interactive-wizard` | componente-novo | LOW | Teste ponta a ponta via subprocesso enviando entrada por `stdin`. |
| `README.md` | `interactive-wizard` | componente-novo | LOW | Destaque de `gameforge wizard` como porta de entrada principal para iniciantes. |

## Diff conceitual por componente

- **`interactive-wizard` (v1.3):** fecha a experiência ponta a ponta para o Criador de Jogos Iniciante com 80/80 testes passando.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
