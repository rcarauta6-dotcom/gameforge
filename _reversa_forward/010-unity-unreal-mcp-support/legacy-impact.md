# Legacy Impact: `010-unity-unreal-mcp-support`

> Feature greenfield, sem legado pré-existente. Âncora: `_reversa_sdd/prd.md` + `_reversa_sdd/addenda/001..009`.
> Data: `2026-12-18`
> Identificador da feature: `010-unity-unreal-mcp-support`
> Política de edição do legado no momento da execução: `allowLegacyEdits = true`, `allowedPaths = ["pyproject.toml", "README.md", "src/**", "tests/**", "skills/**"]`

## Arquivos afetados

| Arquivo afetado | Componente | Tipo | Severidade | Justificativa |
|-----------------|------------|------|------------|---------------|
| `src/gameforge/mcp_server.py` | `unity-unreal-mcp-support` | componente-novo | HIGH | Servidor MCP JSON-RPC 2.0 real sobre stdio (Unity e Unreal Engine 5.9), Resources do Hub Vivo, Tools de engine/docs e gestão de config/bridges. |
| `src/gameforge/engine_advisor.py` | `engine-adapter-advisor` | contrato-alterado | MEDIUM | Adiciona perfis `unity` e `unreal-5.9`, sondas `dotnet`/`unity`/`unreal-editor` e notas MCP em `tech-stack.md`. |
| `src/gameforge/scaffolder.py` | `starter-scaffolding` | contrato-alterado | MEDIUM | Adiciona starters completos + bridges de Editor para `unity` (`GameForgeMcpBridge.cs`) e `unreal-5.9` (`.uproject` 5.9 + `gameforge_mcp_bridge.py`). |
| `src/gameforge/state.py` | `cli-state-engine` | contrato-alterado | LOW | Campo opcional retrocompatível `mcp_servers` em `.gameforge/state.json`. |
| `src/gameforge/skills_installer.py` | `studio-agents-registry` | contrato-alterado | MEDIUM | Adiciona 10º skill raiz `gameforge-mcp-engines` (`/mcp-engine`), totalizando 10 skills raiz + 19 agentes = 29 arquivos. |
| `src/gameforge/cli.py` | `cli-state-engine` | contrato-alterado | MEDIUM | Expõe subcomandos `gameforge mcp list|init|status|serve`. |
| `src/gameforge/wizard.py` | `interactive-wizard` | comportamento-estendido | LOW | Adiciona Unity, Unreal Engine 5.9 e opções de setup/status MCP no menu interativo. |
| `README.md` | `docs` | comportamento-estendido | LOW | Documentação atualizada para Módulos 9 e 10 (Hub Vivo + Unity/Unreal 5.9 MCP). |
| `tests/test_mcp_server.py` & `tests/test_cli_mcp.py` | `unity-unreal-mcp-support` | componente-novo | LOW | Cobertura unitária e ponta a ponta JSON-RPC 2.0 stdio para Unity e Unreal Engine 5.9. |
| `tests/test_scaffolder.py`, `tests/test_engine_advisor.py`, `tests/test_cli_engine_advisor.py`, `tests/test_skills_installer.py`, `tests/test_cli_agents_skills.py` | `tests` | contrato-alterado | LOW | Atualização de contagens de perfis/sondas/skills e adição de testes de scaffold Unity e Unreal 5.9. |
