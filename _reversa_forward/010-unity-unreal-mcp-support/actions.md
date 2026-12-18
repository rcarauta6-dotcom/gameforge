# Actions: Suporte a Unity & Unreal Engine 5.9 + Servidores MCP (`unity-unreal-mcp-support`)

> Identificador: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`
> Roadmap: `_reversa_forward/010-unity-unreal-mcp-support/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 8 |
| Paralelizáveis (`[//]`) | 0 |
| Maior cadeia de dependência | 5 (`T001 → T002 → T004 → T006 → T008`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Estender `ProjectState` em `src/gameforge/state.py` com campo opcional `mcp_servers` | - | - | `src/gameforge/state.py` | 🟢 | [X] |

## Fase 2, Engines & Scaffolds

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Adicionar perfis `unity` e `unreal-5.9` e sondas de ambiente em `src/gameforge/engine_advisor.py` | T001 | - | `src/gameforge/engine_advisor.py` | 🟢 | [X] |
| T003 | Adicionar scaffolding completo + bridges de editor (`GameForgeMcpBridge.cs` e `gameforge_mcp_bridge.py`) para `unity` e `unreal-5.9` em `src/gameforge/scaffolder.py` | T002 | - | `src/gameforge/scaffolder.py` | 🟢 | [X] |

## Fase 3, Servidor MCP & Integrações

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Implementar `src/gameforge/mcp_server.py` (config/status/bridge + servidor MCP JSON-RPC 2.0 real para `unity` e `unreal-5.9`) | T001, T002 | - | `src/gameforge/mcp_server.py` | 🟢 | [X] |
| T005 | Adicionar skill `gameforge-mcp-engines` (`/mcp-engine`) em `src/gameforge/skills_installer.py` | T004 | - | `src/gameforge/skills_installer.py` | 🟢 | [X] |
| T006 | Expor subcomandos `gameforge mcp list|init|status|serve` em `src/gameforge/cli.py` e integrar Unity, Unreal 5.9 e MCP no `src/gameforge/wizard.py` | T003, T004 | - | `src/gameforge/cli.py` | 🟢 | [X] |

## Fase 4, Testes, Documentação e Fechamento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T007 | Criar testes completos (`tests/test_mcp_server.py`, `tests/test_cli_mcp.py`, expandir `tests/test_scaffolder.py`, `tests/test_engine_advisor.py`, `tests/test_cli_engine_advisor.py`, `tests/test_skills_installer.py`, `tests/test_cli_agents_skills.py`) | T005, T006 | - | `tests/test_mcp_server.py` | 🟢 | [X] |
| T008 | Rodar suíte completa `unittest`, atualizar `README.md` e fechar artefatos Reversa + adendo `010-unity-unreal-mcp-support.md` | T007 | - | `README.md` | 🟢 | [X] |

## Notas de execução

- 2026-12-18: Todas as 8 ações executadas e validadas com suíte completa `unittest`.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-to-do` | reversa |
| 2026-12-18 | Execução concluída (`T001`–`T008`) | reversa |
