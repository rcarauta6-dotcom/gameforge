# Onboarding: Como usar Unity & Unreal Engine 5.9 + MCP (`010-unity-unreal-mcp-support`)

> Identificador: `010-unity-unreal-mcp-support`
> Data: `2026-12-18`

```bash
# Unreal Engine 5.9 + Hub Vivo + MCP
PYTHONPATH=src python3 -m gameforge init meu-jogo-ue59
PYTHONPATH=src python3 -m gameforge engine select unreal-5.9 --rationale "Jogo 3D na Unreal Engine 5.9"
PYTHONPATH=src python3 -m gameforge scaffold
PYTHONPATH=src python3 -m gameforge mcp init --engine unreal-5.9 --client all
PYTHONPATH=src python3 -m gameforge test
PYTHONPATH=src python3 -m gameforge mcp status

# Unity + Hub Vivo + MCP
PYTHONPATH=src python3 -m gameforge engine select unity --rationale "Jogo 2D/3D na Unity"
PYTHONPATH=src python3 -m gameforge scaffold unity
PYTHONPATH=src python3 -m gameforge mcp init --engine unity --client all
```
