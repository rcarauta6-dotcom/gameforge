# Adendo de Entrega: `001-cli-state-engine`

> Identificador da feature: `001-cli-state-engine`
> Data: `2026-12-17T22:35:34-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 1 do GameForge (`cli-state-engine`), entregando a base executável em Python 3.10+ (biblioteca padrão pura, zero dependências externas) em `src/gameforge/` para inicialização de projetos (`gameforge init`), leitura de progresso e retomada (`gameforge status` / `resume`), gravação atômica de checkpoints com rotação automática dos últimos 50 regulares preservando backups (`gameforge checkpoint save` / `list`), restauração segura com backup prévio (`gameforge rollback`) e montagem do manifesto mínimo de contexto (`gameforge context`, ≤ 4 arquivos `.md` na Fase 5), todos com suporte a `--json`.

- **Ações concluídas:** 14 de 14 (`T001`–`T014`) em `_reversa_forward/001-cli-state-engine/actions.md` e `progress.jsonl`.
- **Verificação:** 21 de 21 testes automatizados (`unittest`) aprovados e latência local validada abaixo de 200 ms.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | O item de escopo "CLI modular em Python 3.10+" e "Sistema de memória documental e checkpoints retomáveis" está agora implementado no pacote `src/gameforge/` (`cli-state-engine`), ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/cli-state-engine.md` | `#61-requisitos-principais` | `componente-novo` | Todos os requisitos funcionais `RF-01` a `RF-06` estão implementados e testados em `src/gameforge/` (`io_utils.py`, `state.py`, `checkpoints.py`, `context.py`, `cli.py`), prontos para consumo pelos módulos 2 a 5. |
| `_reversa_sdd/sdd/cli-state-engine.md` | `#9-modelo-de-dados` | `componente-novo` | Os contratos JSON `.gameforge/state.json` (`ProjectState` v1.0) e `.gameforge/checkpoints/<id>.json` (`CheckpointSnapshot` regular e `rollback_backup`) estão materializados com escrita atômica UTF-8 sem BOM. |
| `_reversa_sdd/sdd/cli-state-engine.md` | `#14-open-questions` | `componente-novo` | A dúvida `OQ-01` (retenção de checkpoints) foi resolvida e implementada como `RN-07`: rotação automática mantendo os últimos 50 checkpoints regulares e preservando 100% dos backups de rollback. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`, `W004`, `W005`, `W006`.
- Detalhes completos em: `_reversa_forward/001-cli-state-engine/regression-watch.md`.

## Fontes

- `_reversa_forward/001-cli-state-engine/requirements.md`
- `_reversa_forward/001-cli-state-engine/roadmap.md`
- `_reversa_forward/001-cli-state-engine/actions.md`
- `_reversa_forward/001-cli-state-engine/progress.jsonl`
- `_reversa_forward/001-cli-state-engine/legacy-impact.md`
- `_reversa_forward/001-cli-state-engine/regression-watch.md`
