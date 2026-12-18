# Data Delta: `010-unity-unreal-mcp-support`

> Identificador: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`

## Alterações em `.gameforge/state.json` (retrocompatível, `schema_version: "1.0"`)

| Campo | Tipo | Default | Descrição |
|-------|------|---------|-----------|
| `mcp_servers` | `dict[str, object]` | `{}` | Metadados dos servidores MCP inicializados no projeto (`unity`, `unreal-5.9`: `server_name`, `config_path`, `bridge_dir`, `initialized_at`). |

## Novos artefatos físicos criados pelo MCP e Scaffolds Unity / Unreal Engine 5.9

- `.gameforge/mcp/mcp-config.json` — Configuração padrão `mcpServers` para clientes de IA (Antigravity, Gemini CLI, Claude Code, Cursor).
- `.gameforge/mcp/<engine>-bridge/{inbox,outbox}/` — Fila de comandos JSON entre o servidor MCP e a bridge do Editor Unity ou Unreal Engine 5.9.
- `.mcp.json` (opcional quando `--client all` ou `--write-root-mcp` / `--client claude|cursor`) — Arquivo raiz de descoberta MCP.
- Unity scaffold: `ProjectSettings/ProjectVersion.txt`, `Packages/manifest.json`, `Assets/Scripts/PlayerController.cs`, `Assets/Editor/GameForgeMcpBridge.cs`, `Assets/Tests/EditMode/PlayerControllerTests.cs`, `docs/game/unity-mcp-setup.md`.
- Unreal Engine 5.9 scaffold: `<ProjectName>.uproject` (`EngineAssociation: "5.9"`), `Config/DefaultEngine.ini`, `Config/DefaultGame.ini`, `Source/<ProjectName>/<ProjectName>.Build.cs`, `Content/Python/gameforge_mcp_bridge.py`, `Tests/test_unreal_project_structure.py`, `docs/game/unreal-5.9-mcp-setup.md`.
