# Adendo de Entrega: `010-unity-unreal-mcp-support`

> Identificador da feature: `010-unity-unreal-mcp-support`
> Data: `2026-12-18T10:00:00-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-18.

## Resumo da entrega

Foi implementado o Módulo 10 (v1.5) do GameForge (`unity-unreal-mcp-support`), adicionando suporte completo a **Unity** e **Unreal Engine 5.9** com servidores **MCP (Model Context Protocol — JSON-RPC 2.0 sobre `stdio`)** nativos em Python stdlib:

- **Perfis de Engine (`src/gameforge/engine_advisor.py`):** adicionados perfis oficiais `unity` e `unreal-5.9`, sondas de ambiente `dotnet`, `unity`, `unreal-editor` e instruções MCP automáticas em `docs/game/tech-stack.md`.
- **Scaffolds + Editor Bridges (`src/gameforge/scaffolder.py`):**
  - `unity`: cria estrutura Unity (`ProjectSettings/ProjectVersion.txt`, `Packages/manifest.json`, `Assets/Scripts/PlayerController.cs`, `Assets/Tests/EditMode/PlayerControllerTests.cs`, `docs/game/unity-mcp-setup.md`) e ponte de editor `Assets/Editor/GameForgeMcpBridge.cs`.
  - `unreal-5.9`: cria projeto Unreal Engine 5.9 (`<Nome>.uproject` com `EngineAssociation: "5.9"` e `PythonScriptPlugin`, `Config/DefaultEngine.ini`, `Config/DefaultGame.ini`, `Source/<Nome>/<Nome>.Build.cs`, `Tests/test_unreal_project_structure.py`, `docs/game/unreal-5.9-mcp-setup.md`) e ponte Python Editor `Content/Python/gameforge_mcp_bridge.py`.
- **Servidores MCP Reais (`src/gameforge/mcp_server.py`):** JSON-RPC 2.0 sobre `stdin`/`stdout` (`initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read`, `tools/list`, `tools/call`) expondo os Resources do Hub Vivo (`gameforge://index`, `gameforge://story`, `gameforge://state`, `gameforge://doc/<cat>/<slug>`), 6 ferramentas de documentação/retomada e ferramentas dedicadas para Unity (`unity_inspect_project`, `unity_list_scenes_and_scripts`, `unity_create_script`, `unity_queue_editor_command`) e Unreal Engine 5.9 (`unreal_inspect_project`, `unreal_create_cpp_class`, `unreal_create_editor_python_script`, `unreal_queue_editor_command`).
- **CLI, Agent Skill e Wizard (`cli.py`, `skills_installer.py`, `wizard.py`):** subcomandos `gameforge mcp list|init|status|serve`, 10º skill raiz `gameforge-mcp-engines` (`/mcp-engine`) e menu completo no wizard.

- **Ações concluídas:** 8 de 8 (`T001`–`T008`) em `_reversa_forward/010-unity-unreal-mcp-support/actions.md` e `progress.jsonl`.
- **Verificação:** 93 de 93 testes automatizados (`unittest`, todos os 10 módulos do GameForge) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/sdd/engine-adapter-advisor.md` | `#perfis-engine` | `contrato-alterado` | Adicionados perfis `unity` e `unreal-5.9` e sondas `dotnet`, `unity`, `unreal-editor`. |
| `_reversa_sdd/addenda/006-starter-scaffolding.md` | `#scaffolds` | `contrato-alterado` | Adicionados starters e bridges de editor para `unity` e `unreal-5.9`. |
| `_reversa_sdd/sdd/studio-agents-registry.md` | `#skills` | `contrato-alterado` | Adicionado 10º skill raiz `gameforge-mcp-engines` (`/mcp-engine`), total 10 skills + 19 agentes. |
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | Suporte oficial a Unity, Unreal Engine 5.9 e servidores MCP JSON-RPC 2.0 integrados ao Hub Vivo. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas: `W001`, `W002`, `W003` em `_reversa_forward/010-unity-unreal-mcp-support/regression-watch.md`.

## Fontes

- `_reversa_forward/010-unity-unreal-mcp-support/requirements.md`
- `_reversa_forward/010-unity-unreal-mcp-support/roadmap.md`
- `_reversa_forward/010-unity-unreal-mcp-support/actions.md`
- `_reversa_forward/010-unity-unreal-mcp-support/progress.jsonl`
- `_reversa_forward/010-unity-unreal-mcp-support/legacy-impact.md`
- `_reversa_forward/010-unity-unreal-mcp-support/regression-watch.md`
