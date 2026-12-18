# Legacy Impact: `003-studio-agents-registry`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + specs SDD (`_reversa_sdd/sdd/studio-agents-registry.md`).
> Data: `2026-12-17`
> Identificador da feature: `003-studio-agents-registry`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/errors.py` | `studio-agents-registry` | componente-novo | LOW | Novas exceções `SkillInstallConflictError` e `UnknownTargetEngineError`. |
| `src/gameforge/agents.py` | `studio-agents-registry` | componente-novo | HIGH | Catálogo declarativo dos 19 agentes em 3 Tiers, filtro por fase/tier, guia em PT-BR e renderização `.md` com escalonamento Tier 1. |
| `src/gameforge/skills_installer.py` | `studio-agents-registry` | componente-novo | HIGH | Gerador de 8 skills raiz + 19 agentes (`gameforge/agents/*.md`), auditor YAML/250 linhas, instalador transacional SHA-256 e desinstalador limpo. |
| `src/gameforge/cli.py` | `studio-agents-registry` | componente-novo | MEDIUM | Subcomandos `agents list/for-phase/help`, `install-skills` e `uninstall-skills` com `--json`. |
| `tests/test_agents.py` | `studio-agents-registry` | componente-novo | LOW | Testes unitários do catálogo de 19 agentes e escalonamento Tier 1. |
| `tests/test_skills_installer.py` | `studio-agents-registry` | componente-novo | LOW | Testes de auditoria do bundle, conflitos SHA-256, rollback em erro de I/O e preservação de skills de terceiros. |
| `tests/test_cli_agents_skills.py` | `studio-agents-registry` | componente-novo | LOW | Testes ponta a ponta de subprocesso CLI para `agents`, `install-skills` e `uninstall-skills`. |
| `README.md` | `studio-agents-registry` | componente-novo | LOW | Documentação dos comandos do Módulo 3. |

## Diff conceitual por componente

- **`studio-agents-registry` (`_reversa_sdd/sdd/studio-agents-registry.md`):** implementado sobre a base dos Módulos 1 e 2 com 49/49 testes passando. Entrega os 19 agentes em 3 Tiers, empacotamento enxuto de 8 skills raiz + 19 subarquivos (`RN-07`), suporte multi-engine (`antigravity`, `gemini-cli`, `claude-code`, `codex`, `opencode`, `all`, `custom`) e instalação/desinstalação seguras.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
