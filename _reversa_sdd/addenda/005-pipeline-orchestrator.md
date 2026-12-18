# Adendo de Entrega: `005-pipeline-orchestrator`

> Identificador da feature: `005-pipeline-orchestrator`
> Data: `2026-12-17T23:19:03-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 5 e último módulo da v1 do GameForge (`pipeline-orchestrator`), entregando em `src/gameforge/pipeline.py` a máquina de estados oficial das 7 fases (`/start` até `/polish-release`), verificação determinística de gates (`gameforge phase can-enter`, sempre exigindo `art-audio-plan.md` validado na entrada da Fase 5 aceitando `N/A — Justificativa:`, e bloqueando a Fase 7 enquanto houver `open_blockers > 0` em `qa-report.md`), roteiro adaptativo de entrevista inicial (`phase start-guide`), fila estrita de 1 feature por vez sincronizada com `docs/features/backlog.md` (`feature add/list/start/pause/done`), reabertura auditada de fases (`phase reopen`) e o comando único `gameforge next`.

- **Ações concluídas:** 8 de 8 (`T001`–`T008`) em `_reversa_forward/005-pipeline-orchestrator/actions.md` e `progress.jsonl`.
- **Verificação:** 63 de 63 testes automatizados (`unittest`, todos os 5 módulos do GameForge + jornada ponta a ponta das 7 fases) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | Todos os 5 componentes do escopo da v1 do GameForge estão implementados e integrados em `src/gameforge/` (zero dependências externas, 63 testes passando), ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/pipeline-orchestrator.md` | `#61-requisitos-principais` | `componente-novo` | Todos os requisitos funcionais `RF-01` a `RF-07` estão implementados e testados em `src/gameforge/pipeline.py` e `src/gameforge/cli.py`. |
| `_reversa_sdd/sdd/pipeline-orchestrator.md` | `#14-open-questions` | `componente-novo` | A dúvida `OQ-01` foi resolvida e implementada como `RN-07`: a Fase 4 (`art_audio`) sempre exige `docs/game/art-audio-plan.md` validado na entrada da Fase 5, aceitando `N/A — Justificativa:` em seções não aplicáveis para jogos 2D minimalistas. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`, `W004`, `W005`, `W006`.
- Detalhes completos em: `_reversa_forward/005-pipeline-orchestrator/regression-watch.md`.

## Fontes

- `_reversa_forward/005-pipeline-orchestrator/requirements.md`
- `_reversa_forward/005-pipeline-orchestrator/roadmap.md`
- `_reversa_forward/005-pipeline-orchestrator/actions.md`
- `_reversa_forward/005-pipeline-orchestrator/progress.jsonl`
- `_reversa_forward/005-pipeline-orchestrator/legacy-impact.md`
- `_reversa_forward/005-pipeline-orchestrator/regression-watch.md`
