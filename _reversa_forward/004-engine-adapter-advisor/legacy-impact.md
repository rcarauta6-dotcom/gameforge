# Legacy Impact: `004-engine-adapter-advisor`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + specs SDD (`_reversa_sdd/sdd/engine-adapter-advisor.md`).
> Data: `2026-12-17`
> Identificador da feature: `004-engine-adapter-advisor`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente (`_reversa_sdd/sdd/`) | Tipo | Severidade | Justificativa |
|-----------------|----------------------------------|------|------------|---------------|
| `src/gameforge/errors.py` | `engine-adapter-advisor` | componente-novo | LOW | Exceções `EngineNotConfiguredError`, `UnknownEngineProfileError`, `EngineCommandError`. |
| `src/gameforge/state.py` | `engine-adapter-advisor` | componente-novo | MEDIUM | Campo opcional retrocompatível `engine_commands: dict[str, str]` em `ProjectState`. |
| `src/gameforge/engine_advisor.py` | `engine-adapter-advisor` | componente-novo | HIGH | Diagnóstico `env check` (timeout 0.5s), perfis 2D (`web-html5` com Electron/Tauri, `pygame`, `godot4-2d`, `custom`), `recommend`, `select`, `docs/game/tech-stack.md`, `env verify` e wrappers `run`/`test`/`build`. |
| `src/gameforge/cli.py` | `engine-adapter-advisor` | componente-novo | MEDIUM | Subcomandos `env check/verify`, `engine profiles/recommend/select`, `run`, `test`, `build`. |
| `tests/test_engine_advisor.py` | `engine-adapter-advisor` | componente-novo | LOW | Testes unitários cobrindo `RF-01`–`RF-06` e `EC-01`–`EC-04`. |
| `tests/test_cli_engine_advisor.py` | `engine-adapter-advisor` | componente-novo | LOW | Testes ponta a ponta de subprocesso CLI para `env`, `engine`, `run`, `test` e `build`. |
| `README.md` | `engine-adapter-advisor` | componente-novo | LOW | Documentação dos comandos do Módulo 4. |

## Diff conceitual por componente

- **`engine-adapter-advisor` (`_reversa_sdd/sdd/engine-adapter-advisor.md`):** implementado com 57/57 testes passando (zero regressão nos Módulos 1–3). Entrega seleção agnóstica de engine 2D com empacotamento desktop Electron/Tauri incluído em `web-html5` (`RN-07`), diagnóstico protegido por timeout e interface uniforme `gameforge run/test/build`.

## Preservadas

_Nenhuma regra 🟢 pré-existente: feature greenfield, sem legado extraído anteriormente._

## Modificadas

_Nenhuma regra 🟢 modificada: feature greenfield, sem legado extraído anteriormente._
