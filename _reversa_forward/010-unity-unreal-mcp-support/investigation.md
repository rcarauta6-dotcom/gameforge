# Investigation: Suporte a Unity, Unreal Engine 5.9 e Servidores MCP (`unity-unreal-mcp-support`)

> Identificador: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`

## Pontos de integração encontrados

1. `src/gameforge/engine_advisor.py`:
   - `PROBED_TOOLS` tem `("python3", "node", "npm", "godot", "love", "git")` → expandir com `"dotnet"`, `"unity"`, `"unreal-editor"` (com fallback de executáveis conhecidos como `Unity`, `unity-hub`, `UnrealEditor`, `UnrealEditor-Cmd`).
   - `ENGINE_PROFILES` tem 4 perfis → expandir para 6 perfis adicionando `unity` e `unreal-5.9`.
   - `_render_tech_stack_markdown` já renderiza notas extras para `web-html5` → incluir seção de integração MCP para `unity` e `unreal-5.9`.
   - Testes existentes que verificam contagens exatas de perfis/sondas: `tests/test_engine_advisor.py` e `tests/test_cli_engine_advisor.py` (atualizar contagens e registrar no `legacy-impact.md`).

2. `src/gameforge/scaffolder.py`:
   - `SUPPORTED_SCAFFOLD_PROFILES` passa de 3 para 5 (`web-html5`, `pygame`, `godot4-2d`, `unity`, `unreal-5.9`).
   - `tests/test_scaffolder.py` mantém todos os testes dos 3 perfis anteriores intactos e ganha testes dedicados para `unity` e `unreal-5.9`.

3. `src/gameforge/state.py`:
   - Adicionar campo opcional retrocompatível `mcp_servers: dict[str, dict[str, Any]] = field(default_factory=dict)` em `ProjectState`.

4. `src/gameforge/skills_installer.py`:
   - Adicionar 10º skill raiz `gameforge-mcp-engines` (`/mcp-engine`) ensinando a IA a usar os MCPs de Unity e Unreal Engine 5.9 em conjunto com `docs/GAME_INDEX.md`.
   - Atualizar `tests/test_skills_installer.py` e `tests/test_cli_agents_skills.py` para 10 skills raiz + 19 agentes = 29 arquivos.
