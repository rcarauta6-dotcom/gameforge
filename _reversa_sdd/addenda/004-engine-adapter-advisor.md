# Adendo de Entrega: `004-engine-adapter-advisor`

> Identificador da feature: `004-engine-adapter-advisor`
> Data: `2026-12-17T23:09:11-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 4 do GameForge (`engine-adapter-advisor`), entregando diagnóstico local somente leitura (`gameforge env check` com timeout de 0,5s por ferramenta), perfis 2D de referência (`web-html5` já incluindo empacotamento desktop Electron/Tauri no `build`, `pygame`, `godot4-2d`) + modo agnóstico `custom`, recomendação ranqueada por ambiente/gênero (`engine recommend`), geração automática de `docs/game/tech-stack.md` (`engine select`), verificação com guias de instalação por SO (`env verify`) e wrappers transparentes (`gameforge run`, `test`, `build`).

- **Ações concluídas:** 8 de 8 (`T001`–`T008`) em `_reversa_forward/004-engine-adapter-advisor/actions.md` e `progress.jsonl`.
- **Verificação:** 57 de 57 testes automatizados (`unittest`, Módulos 1 + 2 + 3 + 4) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#7-dependencias-externas` | `componente-novo` | Escolha agnóstica de engine 2D sob demanda pelo *Technical Director*, diagnóstico local e setup guiado estão implementados em `src/gameforge/engine_advisor.py`, ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/engine-adapter-advisor.md` | `#61-requisitos-principais` | `componente-novo` | Todos os requisitos funcionais `RF-01` a `RF-06` e os wrappers `env`, `engine`, `run`, `test`, `build` estão implementados e testados ponta a ponta. |
| `_reversa_sdd/sdd/engine-adapter-advisor.md` | `#14-open-questions` | `componente-novo` | A dúvida `OQ-01` foi resolvida e implementada como `RN-07`: o perfil `web-html5` inclui empacotamento desktop Electron/Tauri no comando padrão `build` (`npm run build && npm run package:desktop`) e documentação dedicada em `docs/game/tech-stack.md`. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`, `W004`.
- Detalhes completos em: `_reversa_forward/004-engine-adapter-advisor/regression-watch.md`.

## Fontes

- `_reversa_forward/004-engine-adapter-advisor/requirements.md`
- `_reversa_forward/004-engine-adapter-advisor/roadmap.md`
- `_reversa_forward/004-engine-adapter-advisor/actions.md`
- `_reversa_forward/004-engine-adapter-advisor/progress.jsonl`
- `_reversa_forward/004-engine-adapter-advisor/legacy-impact.md`
- `_reversa_forward/004-engine-adapter-advisor/regression-watch.md`
