# Adendo de Entrega: `009-living-game-docs-hub`

> Identificador da feature: `009-living-game-docs-hub`
> Data: `2026-12-18T09:51:00-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-18.

## Resumo da entrega

Foi implementado o Módulo 9 (v1.4) do GameForge (`living-game-docs-hub`), entregando em `src/gameforge/docs_hub.py`, `src/gameforge/cli.py`, `src/gameforge/skills_installer.py` e `src/gameforge/wizard.py` a arquitetura viva anti-amnésia de documentação para projetos de jogos em qualquer engine:

- **`docs/GAME_INDEX.md` (sempre `<= 120` linhas):** criado automaticamente no `gameforge init`, mantendo resumo executivo, engine/MCP, ponto exato de retomada e índices dinâmicos com contagem real (`certo`, `feito`, `falta`) lida do disco.
- **`docs/story/historia.md`:** documento vivo para guardar a história, o que foi pensado e decisões criativas, atualizável via `gameforge story note`.
- **MDs modulares guiados (`docs/mechanics/`, `docs/enemies/`, `docs/world/`, `docs/systems/`):** gerenciados via `gameforge hub create|update|list|sync|questions`, incluindo perguntas de alinhamento contextualizadas antes de codar e seções estruturadas de "O que Está Certo", "O que Já Foi Feito" e "O que Ainda Falta Fazer".
- **Retomada Instantânea (`gameforge resume` + skill `gameforge-docs-hub` `/game-doc`):** permite fechar e reabrir o prompt em qualquer nova sessão continuando imediatamente de onde parou a partir do índice mestre.

- **Ações concluídas:** 7 de 7 (`T001`–`T007`) em `_reversa_forward/009-living-game-docs-hub/actions.md` e `progress.jsonl`.
- **Verificação:** 87 de 87 testes automatizados (`unittest`) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | Documentação viva modular (`docs/GAME_INDEX.md`, `docs/story/historia.md`, `docs/{mechanics,enemies,world,systems}/`) e comando `gameforge resume`. |
| `_reversa_sdd/sdd/cli-state-engine.md` | `#modelo-de-estado` | `contrato-alterado` | Campos opcionais retrocompatíveis `active_doc`, `story_summary` e `doc_hub` em `.gameforge/state.json`. |
| `_reversa_sdd/sdd/studio-agents-registry.md` | `#skills` | `contrato-alterado` | Adicionado skill raiz `gameforge-docs-hub` (`/game-doc`) e protocolo anti-amnésia no orquestrador `gameforge/SKILL.md` (9 skills raiz + 19 agentes). |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas: `W001`, `W002`, `W003` em `_reversa_forward/009-living-game-docs-hub/regression-watch.md`.

## Fontes

- `_reversa_forward/009-living-game-docs-hub/requirements.md`
- `_reversa_forward/009-living-game-docs-hub/roadmap.md`
- `_reversa_forward/009-living-game-docs-hub/actions.md`
- `_reversa_forward/009-living-game-docs-hub/progress.jsonl`
- `_reversa_forward/009-living-game-docs-hub/legacy-impact.md`
- `_reversa_forward/009-living-game-docs-hub/regression-watch.md`
