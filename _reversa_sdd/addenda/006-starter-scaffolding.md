# Adendo de Entrega: `006-starter-scaffolding`

> Identificador da feature: `006-starter-scaffolding`
> Data: `2026-12-17T23:25:57-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 6 (v1.1) do GameForge (`starter-scaffolding`), entregando em `src/gameforge/scaffolder.py` e `gameforge scaffold [perfil] [--dry-run] [--force]` a geração transacional de projetos starter jogáveis e testáveis para `web-html5` (6 arquivos, incluindo `electron/main.cjs` e scripts `dev`/`test`/`build`/`package:desktop`), `pygame` (4 arquivos, com `game_core.py` testável headless via `gameforge test`) e `godot4-2d` (4 arquivos Godot 4.x), com inferência automática de `selected_engine`, proteção contra conflitos e atualização do skill `gameforge-prototype`.

- **Ações concluídas:** 7 de 7 (`T001`–`T007`) em `_reversa_forward/006-starter-scaffolding/actions.md` e `progress.jsonl`.
- **Verificação:** 69 de 69 testes automatizados (`unittest`, todos os 6 módulos do GameForge) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | A Fase 3 (`/prototype`) conta agora com geração automática de starter jogável e testável (`gameforge scaffold`) em `src/gameforge/scaffolder.py`, ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/engine-adapter-advisor.md` | `#61-requisitos-principais` | `componente-novo` | Os 3 perfis de referência (`web-html5`, `pygame`, `godot4-2d`) possuem scaffolding alinhado diretamente aos comandos padrão de `run`, `test` e `build`. |
| `_reversa_sdd/sdd/studio-agents-registry.md` | `#61-requisitos-principais` | `componente-novo` | O skill `gameforge-prototype/SKILL.md` foi atualizado para orientar o uso de `gameforge scaffold` ao iniciar a Fase 3. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`, `W004`.
- Detalhes completos em: `_reversa_forward/006-starter-scaffolding/regression-watch.md`.

## Fontes

- `_reversa_forward/006-starter-scaffolding/requirements.md`
- `_reversa_forward/006-starter-scaffolding/roadmap.md`
- `_reversa_forward/006-starter-scaffolding/actions.md`
- `_reversa_forward/006-starter-scaffolding/progress.jsonl`
- `_reversa_forward/006-starter-scaffolding/legacy-impact.md`
- `_reversa_forward/006-starter-scaffolding/regression-watch.md`
