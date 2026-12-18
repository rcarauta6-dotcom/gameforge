# Adendo de Entrega: `003-studio-agents-registry`

> Identificador da feature: `003-studio-agents-registry`
> Data: `2026-12-17T22:59:45-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 3 do GameForge (`studio-agents-registry`), entregando o catálogo declarativo dos 19 agentes de estúdio em 3 Tiers (`src/gameforge/agents.py`) e o gerador, auditor e instalador transacional SHA-256 de Agent Skills (`src/gameforge/skills_installer.py`) no layout enxuto de 8 skills raiz (`gameforge` + 7 comandos de fase) e 19 subarquivos `gameforge/agents/<id>.md`, compatível com `antigravity`, `gemini-cli`, `claude-code`, `codex`, `opencode`, `all` e `custom`, com desinstalação limpa preservando skills de terceiros.

- **Ações concluídas:** 8 de 8 (`T001`–`T008`) em `_reversa_forward/003-studio-agents-registry/actions.md` e `progress.jsonl`.
- **Verificação:** 49 de 49 testes automatizados (`unittest`, Módulos 1 + 2 + 3) aprovados e 27/27 arquivos `.md` de skills/agentes validados no auditor interno.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | Hierarquia de 3 Tiers (19 agentes) e pacote portável de Agent Skills multi-plataforma estão implementados em `src/gameforge/agents.py` e `src/gameforge/skills_installer.py`, ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/studio-agents-registry.md` | `#61-requisitos-principais` | `componente-novo` | Todos os requisitos funcionais `RF-01` a `RF-06` estão implementados e testados com CLI `agents list/for-phase/help`, `install-skills` e `uninstall-skills`. |
| `_reversa_sdd/sdd/studio-agents-registry.md` | `#14-open-questions` | `componente-novo` | A dúvida `OQ-01` foi resolvida e implementada como `RN-07`: instalação de 8 skills raiz (`gameforge` + 7 comandos de fase) com os 19 papéis em `gameforge/agents/*.md`. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`, `W004`, `W005`, `W006`.
- Detalhes completos em: `_reversa_forward/003-studio-agents-registry/regression-watch.md`.

## Fontes

- `_reversa_forward/003-studio-agents-registry/requirements.md`
- `_reversa_forward/003-studio-agents-registry/roadmap.md`
- `_reversa_forward/003-studio-agents-registry/actions.md`
- `_reversa_forward/003-studio-agents-registry/progress.jsonl`
- `_reversa_forward/003-studio-agents-registry/legacy-impact.md`
- `_reversa_forward/003-studio-agents-registry/regression-watch.md`
