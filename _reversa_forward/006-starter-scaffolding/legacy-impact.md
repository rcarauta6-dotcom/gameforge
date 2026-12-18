# Legacy Impact: `006-starter-scaffolding`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + specs SDD (`_reversa_sdd/sdd/engine-adapter-advisor.md`).
> Data: `2026-12-17`
> Identificador da feature: `006-starter-scaffolding`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/errors.py` | `engine-adapter-advisor` | componente-novo | LOW | Nova exceção `ScaffoldConflictError`. |
| `src/gameforge/scaffolder.py` | `engine-adapter-advisor` | componente-novo | HIGH | Gerador transacional de starters jogáveis e testáveis (`web-html5` com Electron/Tauri, `pygame`, `godot4-2d`), `--dry-run`, proteção contra sobrescrita e checkpoint automático. |
| `src/gameforge/cli.py` | `engine-adapter-advisor` | componente-novo | MEDIUM | Subcomando `gameforge scaffold [perfil] [--dry-run] [--force] [--json]`. |
| `src/gameforge/skills_installer.py` | `studio-agents-registry` | componente-novo | LOW | Atualização do passo a passo do skill `gameforge-prototype` para indicar `gameforge scaffold`. |
| `tests/test_scaffolder.py` | `engine-adapter-advisor` | componente-novo | LOW | Testes unitários dos 3 starters, execução real de testes do starter, conflitos, `--dry-run` e rollback em erro de E/S. |
| `tests/test_cli_scaffolder.py` | `engine-adapter-advisor` | componente-novo | LOW | Teste ponta a ponta via subprocesso (`init -> engine select -> scaffold -> test`). |
| `README.md` | `engine-adapter-advisor` | componente-novo | LOW | Documentação do Módulo 6 (`gameforge scaffold`). |

## Diff conceitual por componente

- **`starter-scaffolding` (extensão v1.1 sobre `engine-adapter-advisor`):** entrega scaffolding imediato e testável na Fase 3 (`/prototype`) com 69/69 testes passando em toda a suíte.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
