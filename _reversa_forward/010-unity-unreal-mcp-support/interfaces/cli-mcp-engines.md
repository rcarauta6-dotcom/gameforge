# Interface CLI & MCP: Unity + Unreal Engine 5.9 (`010-unity-unreal-mcp-support`)

## Novos comandos CLI

- `gameforge mcp list [--json]` — Lista servidores MCP nativos disponíveis (`unity`, `unreal-5.9`) e suas ferramentas/resources.
- `gameforge mcp init --engine <unity|unreal-5.9> [--client antigravity|gemini-cli|claude|cursor|all] [--force] [--json] [--project-dir <dir>]` — Gera `.gameforge/mcp/mcp-config.json` (e `.mcp.json` se aplicável), cria pastas de bridge e sincroniza `docs/GAME_INDEX.md`.
- `gameforge mcp status [--json] [--project-dir <dir>]` — Reporta servidores MCP configurados, estado das bridges e arquivos de configuração.
- `gameforge mcp serve --engine <unity|unreal-5.9|auto> [--project-dir <dir>]` — Inicia servidor MCP JSON-RPC 2.0 real sobre `stdin`/`stdout`.

## Protocolo MCP JSON-RPC 2.0 (`protocolVersion: "2024-11-05"`)

- Métodos suportados: `initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read`, `tools/list`, `tools/call`.
- Resources: `gameforge://index`, `gameforge://story`, `gameforge://state`, `gameforge://doc/<category>/<slug>`.
- Tools comuns (ambos): `gameforge_get_index`, `gameforge_resume_session`, `gameforge_create_doc`, `gameforge_update_doc`, `gameforge_append_story_note`, `gameforge_sync_index`.
- Tools Unity: `unity_inspect_project`, `unity_list_scenes_and_scripts`, `unity_create_script`, `unity_queue_editor_command`.
- Tools Unreal Engine 5.9: `unreal_inspect_project`, `unreal_create_cpp_class`, `unreal_create_editor_python_script`, `unreal_queue_editor_command`.
