# Requirements: Suporte a Unity & Unreal Engine 5.9 + Servidores MCP Nativos (`unity-unreal-mcp-support`)

> Identificador: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `unity-unreal-mcp-support` (v1.5) expande o GameForge para suportar **Unity** e **Unreal Engine 5.9** de ponta a ponta com:

1. **Perfis Oficiais de Engine (`unity` e `unreal-5.9`):** diagnóstico local (`env check`), recomendação (`engine recommend`), seleção (`engine select unity` / `engine select unreal-5.9`), `docs/game/tech-stack.md` dedicado e wrappers uniformes (`run`, `test`, `build`).
2. **Scaffolds Jogáveis/Estruturados + Bridges de Editor (`gameforge scaffold`):**
   - `unity`: gera `ProjectSettings/ProjectVersion.txt`, `Packages/manifest.json`, `Assets/Scripts/PlayerController.cs`, `Assets/Editor/GameForgeMcpBridge.cs` (ponte de comandos do Editor Unity), `Assets/Tests/EditMode/PlayerControllerTests.cs` e `docs/game/unity-mcp-setup.md`.
   - `unreal-5.9`: gera `<ProjectName>.uproject` (com `EngineAssociation: "5.9"` e `PythonScriptPlugin` habilitado), `Config/DefaultEngine.ini`, `Config/DefaultGame.ini`, `Source/<ProjectName>/<ProjectName>.Build.cs`, `Content/Python/gameforge_mcp_bridge.py` (ponte Python nativa do Editor Unreal Engine 5.9), `Tests/test_unreal_project_structure.py` e `docs/game/unreal-5.9-mcp-setup.md`.
3. **Servidores MCP Reais (Model Context Protocol — JSON-RPC 2.0 sobre `stdio`, 100% Python stdlib):**
   - `gameforge mcp serve --engine unity` (`gameforge-unity-mcp`)
   - `gameforge mcp serve --engine unreal-5.9` (`gameforge-unreal-5.9-mcp`)
   - `gameforge mcp serve --engine auto` (resolve pela engine do `.gameforge/state.json`)
   - Expõe **Resources MCP** (`gameforge://index`, `gameforge://story`, `gameforge://state`, `gameforge://doc/<cat>/<slug>`) e **Tools MCP** (Hub Vivo/Retomada + inspeção de projeto, criação de scripts C# Unity / classes C++ & scripts Python Editor UE 5.9 e fila de comandos de bridge para os editores).
4. **Inicialização & Status de Configuração MCP (`gameforge mcp init|status|list`):** gera `.gameforge/mcp/mcp-config.json` (e snippet compatível com Antigravity, Gemini CLI, Claude Code e Cursor em `.mcp.json` quando solicitado), cria diretórios de bridge `inbox/` e `outbox/` e mantém `docs/GAME_INDEX.md` sincronizado.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/addenda/004-engine-adapter-advisor.md` | `engine_advisor.py` define perfis em `ENGINE_PROFILES`, `PROBED_TOOLS`, `select_engine` e `tech-stack.md`. | 🟢 |
| `_reversa_sdd/addenda/006-starter-scaffolding.md` | `scaffolder.py` gera starters atômicos com rollback em falha e proteção contra sobrescrita (`--dry-run`, `--force`). | 🟢 |
| `_reversa_sdd/addenda/009-living-game-docs-hub.md` | `docs_hub.py` mantém `docs/GAME_INDEX.md` (<= 120 linhas), `docs/story/historia.md`, MDs modulares e `build_resume_brief`. | 🟢 |
| `_reversa_sdd/addenda/003-studio-agents-registry.md` | `skills_installer.py` distribui skills portáveis (`<= 250` linhas) para as plataformas de IA. | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos em Unity ou Unreal Engine 5.9 | Usar IA com MCP oficial do GameForge para criar scripts/classes/comandos no editor sem perder o histórico de mecânicas, inimigos e cenários. | Inicializa projeto (`gameforge init meu-fps`), seleciona `unreal-5.9` ou `unity`, gera scaffold + bridge, roda `gameforge mcp init --engine unreal-5.9` e conecta o servidor `gameforge mcp serve --engine unreal-5.9` no seu cliente de IA (Antigravity/Claude/Cursor/Gemini CLI), mantendo `docs/GAME_INDEX.md` e MDs modulares sempre atualizados via MCP. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01 (Suporte explícito a Unity e Unreal Engine 5.9):** `ENGINE_PROFILES` deve incluir `unity` e `unreal-5.9` com comandos padrão, guias de instalação Linux/Windows/macOS e integração MCP documentada em `docs/game/tech-stack.md`. 🟢
2. **RN-02 (Protocolo MCP JSON-RPC 2.0 padrão sem dependências externas):** `gameforge mcp serve` deve responder a `initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read`, `tools/list` e `tools/call` em JSON-RPC 2.0 sobre `stdin`/`stdout` (line-delimited JSON) usando apenas stdlib Python 3.10+. 🟢
3. **RN-03 (Segurança de caminhos em ferramentas MCP):** todas as ferramentas MCP que criam ou leem arquivos (`unity_create_script`, `unreal_create_cpp_class`, `unreal_create_editor_python_script`, `gameforge_create_doc`, etc.) devem validar caminhos com `safe_resolve_relative()` bloqueando path traversal (`..` ou caminhos absolutos fora do projeto). 🟢
4. **RN-04 (Ponte segura de comandos do Editor):** comandos de editor para Unity e Unreal 5.9 devem ser enfileirados atomicamente em `.gameforge/mcp/<engine>-bridge/inbox/<cmd-id>.json` (lidos pelo `GameForgeMcpBridge.cs` na Unity ou `gameforge_mcp_bridge.py` no Unreal Engine 5.9) sem exigir que o editor esteja aberto durante testes automatizados. 🟢
5. **RN-05 (Sincronização com o Hub Vivo):** inicializar MCP ou gerar scripts/classes ligados a um documento modular deve manter `docs/GAME_INDEX.md` sincronizado e visível como MCP Resource `gameforge://index`. 🟢

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | Adicionar perfis `unity` e `unreal-5.9` em `engine_advisor.py` e sondas de ambiente (`unity`, `unreal-editor`, `dotnet`) em `PROBED_TOOLS`. | Must | `gameforge engine profiles --json` lista os 6 perfis (`web-html5`, `pygame`, `godot4-2d`, `unity`, `unreal-5.9`, `custom`) e `gameforge engine select unreal-5.9` gera `docs/game/tech-stack.md` com instruções de Unreal Engine 5.9 e MCP. | 🟢 |
| RF-02 | Adicionar scaffolding em `scaffolder.py` para `unity` e `unreal-5.9`, incluindo bridge de editor (`Assets/Editor/GameForgeMcpBridge.cs` e `Content/Python/gameforge_mcp_bridge.py`) e arquivos de projeto válidos (`ProjectVersion.txt`, `.uproject` versão `5.9`). | Must | `gameforge scaffold unity` e `gameforge scaffold unreal-5.9` criam arquivos válidos com proteção contra conflito (`--dry-run`, `--force`), e os testes gerados em `unreal-5.9` passam com `unittest`. | 🟢 |
| RF-03 | Implementar `src/gameforge/mcp_server.py` com servidor MCP JSON-RPC 2.0 real (`unity`, `unreal-5.9`, `auto`), Resources (`gameforge://index`, `gameforge://story`, `gameforge://state`, docs do hub) e Tools compartilhadas + específicas de Unity e Unreal Engine 5.9. | Must | Um cliente JSON-RPC 2.0 via subprocesso (`gameforge mcp serve --engine unity` e `--engine unreal-5.9`) executa `initialize`, `resources/list`, `resources/read`, `tools/list` e `tools/call` com respostas válidas. | 🟢 |
| RF-04 | Expor comandos CLI `gameforge mcp list`, `gameforge mcp init --engine <unity|unreal-5.9> [--client ...] [--force]`, `gameforge mcp status` e `gameforge mcp serve --engine <unity|unreal-5.9|auto>`. | Must | `gameforge mcp init --engine unreal-5.9 --json` cria `.gameforge/mcp/mcp-config.json`, registra em `state.json`, cria pastas da bridge e atualiza `docs/GAME_INDEX.md`. | 🟢 |
| RF-05 | Adicionar Agent Skill `gameforge-mcp-engines` (`/mcp-engine`) em `skills_installer.py` e integrar suporte a Unity, Unreal 5.9 e MCP no `wizard.py`. | Must | `audit_skill_bundle()` passa com 10 skills raiz + 19 agentes (`<= 250` linhas por arquivo) e o wizard oferece Unity, Unreal 5.9 e setup MCP nos menus. | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Zero Dependências | Servidor MCP JSON-RPC 2.0 em Python stdlib puro (sem exigir `mcp`/`fastmcp` externos). | Garante funcionamento imediato out-of-the-box em qualquer ambiente com Python 3.10+. | 🟢 |
| Segurança | Bloqueio de path traversal em todos os handlers MCP e CLI. | Previne escrita fora do projeto de jogo. | 🟢 |
| Determinismo | Testes unitários e de protocolo MCP via subprocesso `stdin`/`stdout` sem depender de Unity/Unreal instalados no CI. | Reprodutibilidade total em CI/Linux/Windows/macOS. | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Criar projeto Unreal Engine 5.9 com Docs Hub e MCP (RF-01, RF-02, RF-04)
  Dado uma pasta vazia
  Quando executo "gameforge init fps-ue59", "gameforge engine select unreal-5.9", "gameforge scaffold" e "gameforge mcp init --engine unreal-5.9"
  Então "fps-ue59.uproject" possui EngineAssociation "5.9", "Content/Python/gameforge_mcp_bridge.py" existe, ".gameforge/mcp/mcp-config.json" é gerado e "docs/GAME_INDEX.md" reflete Unreal 5.9 + MCP ativo

Cenário: Operar ferramentas MCP Unity e Unreal 5.9 via JSON-RPC 2.0 stdio (RF-03, RN-02, RN-03)
  Dado um projeto inicializado com "gameforge init"
  Quando envio requisições JSON-RPC 2.0 (initialize, resources/list, resources/read, tools/list, tools/call) para "gameforge mcp serve --engine unity" e "--engine unreal-5.9"
  Então o servidor responde JSON-RPC válido, cria scripts C# Unity / classes C++ UE 5.9, cria/atualiza MDs de mecânicas, enfileira comandos na bridge e bloqueia tentativas de path traversal
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 a RF-05 | Must | Entrega completa do suporte solicitado pelo usuário para Unity, Unreal Engine 5.9 e MCPs integrados ao Hub Vivo. |

## 9. Esclarecimentos

> Nenhuma dúvida `[DÚVIDA]` aberta.

## 10. Lacunas

Nenhuma lacuna pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-requirements` para a feature `010-unity-unreal-mcp-support` | reversa |
