# Adendo de Entrega: `002-artifact-templates-validator`

> Identificador da feature: `002-artifact-templates-validator`
> Data: `2026-12-17T22:50:25-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 2 do GameForge (`artifact-templates-validator`), entregando os 8 templates Markdown oficiais das 7 fases (`src/gameforge/templates.py`), o validador determinístico local (`src/gameforge/validator.py`) com normalização de acentos/caixa, suporte a `N/A — Justificativa:`, detecção de placeholders, métricas de bugs bloqueantes em `qa-report.md`, contagem de itens pendentes em `release-checklist.md` e score determinístico `0–100` (`>= 80`) para `game-brief.md` e `gdd.md`, além do gerador compacto `docs/game/context-digest.md` (`<= 120` linhas em `src/gameforge/digest.py`) integrado ao CLI (`template list/init`, `validate`, `digest build`).

- **Ações concluídas:** 10 de 10 (`T001`–`T010`) em `_reversa_forward/002-artifact-templates-validator/actions.md` e `progress.jsonl`.
- **Verificação:** 37 de 37 testes automatizados (`unittest`, Módulo 1 + Módulo 2) aprovados, incluindo benchmark de arquivo 500 KB abaixo de 250 ms.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | Templates Markdown das 7 fases, validação determinística de artefatos e resumo documental compacto estão implementados em `src/gameforge/` (`templates.py`, `validator.py`, `digest.py`), ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/artifact-templates-validator.md` | `#61-requisitos-principais` | `componente-novo` | Todos os requisitos funcionais `RF-01` a `RF-06` estão implementados e cobertos por testes unitários e de subprocesso CLI (`tests/test_templates.py`, `tests/test_validator.py`, `tests/test_digest.py`, `tests/test_cli_templates_validator.py`). |
| `_reversa_sdd/sdd/artifact-templates-validator.md` | `#14-open-questions` | `componente-novo` | A dúvida `OQ-01` foi resolvida e implementada como `RN-07`: score determinístico `0–100` (40 pts seções + 40 pts densidade/clareza + 20 pts sem placeholders) exigindo `score >= 80` para aprovação de `game-brief` e `gdd`. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`, `W004`, `W005`, `W006`.
- Detalhes completos em: `_reversa_forward/002-artifact-templates-validator/regression-watch.md`.

## Fontes

- `_reversa_forward/002-artifact-templates-validator/requirements.md`
- `_reversa_forward/002-artifact-templates-validator/roadmap.md`
- `_reversa_forward/002-artifact-templates-validator/actions.md`
- `_reversa_forward/002-artifact-templates-validator/progress.jsonl`
- `_reversa_forward/002-artifact-templates-validator/legacy-impact.md`
- `_reversa_forward/002-artifact-templates-validator/regression-watch.md`
