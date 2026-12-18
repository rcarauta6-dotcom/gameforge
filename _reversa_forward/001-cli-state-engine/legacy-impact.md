# Legacy Impact: `001-cli-state-engine`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + specs SDD (`_reversa_sdd/sdd/cli-state-engine.md`).
> Data: `2026-12-17`
> Identificador da feature: `001-cli-state-engine`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `pyproject.toml` | `cli-state-engine` | componente-novo | LOW | Configuração de empacotamento Python 3.10+ e entrypoint `gameforge`. |
| `src/gameforge/__init__.py` | `cli-state-engine` | componente-novo | LOW | Inicialização e versão pública do pacote `gameforge`. |
| `src/gameforge/__main__.py` | `cli-state-engine` | componente-novo | LOW | Entrypoint `python3 -m gameforge` com verificação de Python 3.10+ (código `3`). |
| `src/gameforge/errors.py` | `cli-state-engine` | componente-novo | MEDIUM | Hierarquia de exceções amigáveis e códigos de saída padronizados (`0/1/2/3`). |
| `src/gameforge/io_utils.py` | `cli-state-engine` | componente-novo | HIGH | Escrita atômica UTF-8 sem BOM (`tempfile` + `os.replace`) e proteção anti path-traversal. |
| `src/gameforge/state.py` | `cli-state-engine` | componente-novo | HIGH | Schema `ProjectState`, `init_project`, `load_state` (detecção de corrupção `EC-01`) e próximo passo. |
| `src/gameforge/checkpoints.py` | `cli-state-engine` | componente-novo | HIGH | Snapshots imutáveis, rotação de 50 regulares preservando backups (`RN-07`) e rollback seguro (`RN-05`). |
| `src/gameforge/context.py` | `cli-state-engine` | componente-novo | HIGH | Manifesto mínimo de contexto (≤ 4 `.md` na Fase 5), estimativa de tokens e alerta `MISSING` (`EC-03`). |
| `src/gameforge/cli.py` | `cli-state-engine` | componente-novo | HIGH | Interface CLI completa (`init`, `status`, `resume`, `context`, `checkpoint save/list`, `rollback`, `--json`). |
| `tests/__init__.py` | `cli-state-engine` | componente-novo | LOW | Pacote de testes automatizados (`unittest`). |
| `tests/test_io_utils.py` | `cli-state-engine` | componente-novo | LOW | Testes unitários de escrita atômica, permissão e path traversal. |
| `tests/test_state_and_init.py` | `cli-state-engine` | componente-novo | LOW | Testes de inicialização, proteção contra sobrescrita e estado corrompido. |
| `tests/test_checkpoints_and_rollback.py` | `cli-state-engine` | componente-novo | LOW | Testes de checkpoints, rotação (50 regulares + backups) e rollback. |
| `tests/test_context_manifest.py` | `cli-state-engine` | componente-novo | LOW | Testes do limite de 4 arquivos `.md` na Fase 5 e detecção de artefatos ausentes. |
| `tests/test_cli_end_to_end.py` | `cli-state-engine` | componente-novo | LOW | Testes ponta a ponta de subprocesso CLI cobrindo todos os cenários Gherkin. |
| `README.md` | `cli-state-engine` | componente-novo | LOW | Documentação inicial de instalação, comandos e testes do GameForge. |

## Diff conceitual por componente

- **`cli-state-engine` (`_reversa_sdd/sdd/cli-state-engine.md`):** criado do zero como fundação modular do GameForge em `src/gameforge/` usando 100% biblioteca padrão do Python 3.10+. Implementa todos os 6 requisitos funcionais (`RF-01`–`RF-06`), todas as 7 regras de negócio (`RN-01`–`RN-07`), os 4 edge cases (`EC-01`–`EC-04`) e 21 testes automatizados passando integralmente.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
