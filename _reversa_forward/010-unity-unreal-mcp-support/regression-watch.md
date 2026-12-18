# Regression Watch: `010-unity-unreal-mcp-support`

> Identificador da feature: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + adendos `001`–`009`)

## Watch principal (regras 🟢)

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_forward/010-unity-unreal-mcp-support/requirements.md#5` | `RF-01` / `RF-02`: perfis e scaffolds `unity` e `unreal-5.9` (`.uproject` versão `5.9` + bridges de editor). | `tests/test_engine_advisor.py` + `tests/test_scaffolder.py` |
| W002 | `_reversa_forward/010-unity-unreal-mcp-support/requirements.md#5` | `RF-03` / `RN-02` / `RN-03`: servidor MCP JSON-RPC 2.0 stdio para Unity e Unreal 5.9 com validação anti path-traversal. | `tests/test_mcp_server.py` + `tests/test_cli_mcp.py` |
| W003 | `_reversa_forward/010-unity-unreal-mcp-support/requirements.md#5` | `RF-05`: 10 skills raiz + 19 agentes passando em `audit_skill_bundle()`. | `tests/test_skills_installer.py` + `tests/test_cli_agents_skills.py` |
