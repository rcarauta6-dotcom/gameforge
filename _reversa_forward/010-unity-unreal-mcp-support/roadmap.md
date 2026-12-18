# Roadmap: Suporte a Unity, Unreal Engine 5.9 e Servidores MCP (`unity-unreal-mcp-support`)

> Identificador: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`
> Requirements: `_reversa_forward/010-unity-unreal-mcp-support/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

Criar `src/gameforge/mcp_server.py` (100% Python stdlib, JSON-RPC 2.0 sobre `stdio`) integrando o Hub Vivo de Documentação (`docs_hub.py`) com ferramentas dedicadas para **Unity** e **Unreal Engine 5.9**, expandir `engine_advisor.py` e `scaffolder.py` com perfis e bridges de editor para ambas as engines, adicionar o skill `gameforge-mcp-engines` e expor `gameforge mcp list|init|status|serve` na CLI e no Wizard.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Zero Dependências | Implementação própria limpa do transporte MCP JSON-RPC 2.0 sobre `stdin`/`stdout` sem dependências externas. | respeita |
| Segurança e Atomicidade | `safe_resolve_relative` + `atomic_write_text`/`atomic_write_json` em todos os handlers MCP e scaffolds. | respeita |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Implementar `GameForgeMcpServer` com dispatch puro (`handle_request(dict) -> dict | None`) separado do loop `stdio` (`serve_stdio`). | Permite testes unitários síncronos ultrarrápidos E testes reais de subprocesso JSON-RPC 2.0 via `stdin`/`stdout`. | Acoplar lógica ao `sys.stdin` dificultando testes. | 🟢 |
| D-02 | Utilizar protocolo de fila atômica em `.gameforge/mcp/<engine>-bridge/{inbox,outbox}` para comunicação desacoplada com `Assets/Editor/GameForgeMcpBridge.cs` (Unity) e `Content/Python/gameforge_mcp_bridge.py` (Unreal Engine 5.9). | Funciona sem abrir portas de rede privilegiadas, sobrevive a reinícios do editor e é 100% auditável e testável offline. | Abrir socket TCP hardcoded sujeito a bloqueio de firewall/sandbox. | 🟢 |
| D-03 | Compartilhar as 6 ferramentas do Hub Vivo (`gameforge_get_index`, `gameforge_resume_session`, `gameforge_create_doc`, `gameforge_update_doc`, `gameforge_append_story_note`, `gameforge_sync_index`) em ambos os servidores MCP (Unity e Unreal 5.9). | Garante que qualquer IA conectada via MCP na Unity ou na Unreal 5.9 mantenha `docs/GAME_INDEX.md` e os MDs de mecânicas/inimigos/cenários atualizados automaticamente. | Separar documentação do MCP da engine. | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente. | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `unity-unreal-mcp-support` | `_reversa_sdd/prd.md` | componente-novo | Cria `src/gameforge/mcp_server.py` + testes `tests/test_mcp_server.py` e `tests/test_cli_mcp.py`. |
| `engine_advisor.py` | `_reversa_sdd/addenda/004-engine-adapter-advisor.md` | contrato-alterado | Adiciona perfis `unity` e `unreal-5.9` e sondas `dotnet`, `unity`, `unreal-editor`. |
| `scaffolder.py` | `_reversa_sdd/addenda/006-starter-scaffolding.md` | contrato-alterado | Adiciona starters + editor bridges para `unity` e `unreal-5.9`. |
| `state.py` | `_reversa_sdd/addenda/001-cli-state-engine.md` | contrato-alterado | Campo opcional retrocompatível `mcp_servers` em `ProjectState`. |
| `skills_installer.py` | `_reversa_sdd/addenda/003-studio-agents-registry.md` | contrato-alterado | Novo skill `gameforge-mcp-engines` (`/mcp-engine`), total 10 skills raiz + 19 agentes. |
| `cli.py` & `wizard.py` | `_reversa_sdd/addenda/008-interactive-wizard.md` | contrato-alterado | Expõe `gameforge mcp list|init|status|serve` e menu Unity/Unreal 5.9/MCP no wizard. |

## 6. Delta no modelo de dados

- Detalhe completo em: `_reversa_forward/010-unity-unreal-mcp-support/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge mcp` + JSON-RPC 2.0 MCP Server | CLI + MCP stdio | `_reversa_forward/010-unity-unreal-mcp-support/interfaces/cli-mcp-engines.md` |

## 8. Plano de migração

Retrocompatível; `.gameforge/state.json` antigos carregam normalmente com `mcp_servers = {}`.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Cliente MCP enviar JSON malformado ou EOF inesperado | médio | média | Retornar erro JSON-RPC `-32700` (Parse error) e encerrar limpo em EOF. |
| Nome de classe C#/C++ com caracteres inválidos ou `..` | alto | baixa | Sanitização estrita de identificadores + `safe_resolve_relative`. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes unitários, MCP JSON-RPC stdio e CLI passando 100%
- [ ] `README.md`, `legacy-impact.md`, `regression-watch.md`, `onboarding.md`, `progress.jsonl` e adendo `010` concluídos

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-plan` | reversa |
