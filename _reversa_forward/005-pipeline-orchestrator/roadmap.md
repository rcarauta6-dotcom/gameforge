# Roadmap: Orquestrador do Pipeline de 7 Fases (`pipeline-orchestrator`)

> Identificador: `005-pipeline-orchestrator`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/005-pipeline-orchestrator/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O Módulo 5 cria `src/gameforge/pipeline.py` como a camada integradora final dos 4 módulos já entregues (`state.py`/`checkpoints.py`/`context.py`, `templates.py`/`validator.py`, `agents.py` e `engine_advisor.py`). Ele estende `ProjectState` de forma retrocompatível com `feature_queue` e `needs_revalidation`, implementa a máquina de estados determinística das 7 fases com gates rigorosos (incluindo `art-audio-plan.md` sempre exigido na entrada da Fase 5 conforme `RN-07` e `open_blockers == 0` na entrada da Fase 7), gerencia a fila estrita de 1 feature por vez sincronizada com `docs/features/backlog.md`, suporta reabertura auditada de fases (`phase reopen`) e expõe o comando único `gameforge next` na CLI.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | Reabertura de fases e gestão de fila de features nunca apagam artefatos `.md` anteriores; gravam checkpoints de auditoria e preservam 100% da retrocompatibilidade do `state.json`. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual; nenhum princípio adicional registrado. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Estender `ProjectState` em `src/gameforge/state.py` com campos opcionais `feature_queue: list[dict]` e `needs_revalidation: list[str]` (defaults `[]`). | Mantém 100% de retrocompatibilidade com snapshots e projetos criados pelos Módulos 1–4. | Criar um segundo arquivo JSON separado de backlog propenso a dessincronização. | 🟢 |
| D-02 | Delegar todas as verificações de artefatos nos gates (`can_enter_phase`) diretamente para `validate_artifact` (Módulo 2) e consulta de agentes para `agents_for_phase` (Módulo 3). | Elimina duplicação de regras: score `>= 80` em `game-brief`/`gdd`, `open_blockers` em `qa-report` e `N/A — Justificativa:` em `art-audio-plan` funcionam de forma única em todo o sistema. | Reimplementar checagens ad-hoc só de existência de arquivo. | 🟢 |
| D-03 | Sincronizar `docs/features/backlog.md` automaticamente de forma atômica sempre que `feature add/start/pause/done` atualizar `state.feature_queue`. | Garante que o humano e a IA enxerguem o mesmo estado de backlog tanto no Markdown quanto no JSON, mantendo o `backlog.md` sempre válido no validador do Módulo 2. | Exigir edição manual duplicada do backlog em Markdown. | 🟡 |
| D-04 | Consolidar no `recommend_next_action` (`gameforge next`) uma prioridade clara de decisão: (1) fase reaberta/pendente de revalidação, (2) bug blocker em QA, (3) feature `in_progress` ou `paused` na Fase 5, (4) próxima feature `pending`, (5) comando da fase atual. | Garante exatamente 1 próximo comando inequívoco em português simples para qualquer estado do projeto (`RN-06`). | Exibir listas longas de múltiplos comandos que confundem o iniciante. | 🟡 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente (`RN-07` fechada em `/reversa-clarify`). | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `pipeline-orchestrator` | `_reversa_sdd/sdd/pipeline-orchestrator.md` | componente-novo | Cria `src/gameforge/pipeline.py` e suítes de testes unitários e ponta a ponta em `tests/`. |
| `cli-state-engine` (`state.py`, `cli.py`) | `_reversa_sdd/addenda/001-cli-state-engine.md` | delta-de-dados / contrato-alterado | Adiciona `feature_queue` e `needs_revalidation` em `ProjectState` e subcomandos `pipeline`, `phase`, `feature` e `next` em `cli.py`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: acréscimo retrocompatível de `feature_queue` e `needs_revalidation` em `.gameforge/state.json`, mais geração sincronizada de `docs/features/backlog.md`.
- Detalhe completo em: `_reversa_forward/005-pipeline-orchestrator/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge pipeline`, `phase`, `feature` e `next` | CLI / arquivo | `_reversa_forward/005-pipeline-orchestrator/interfaces/cli-pipeline-orchestrator.md` |

## 8. Plano de migração

n/a — 100% retrocompatível com `.gameforge/state.json` v1.0.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Gate muito rígido impedir testes ou confusão sobre por que o avanço foi bloqueado | médio | médio | `phase can-enter` retorna lista detalhada de cada pré-requisito faltante e exatamente o comando que resolve o bloqueio. |
| Reabrir uma fase antiga deixar o usuário sem saber o que revalidar | médio | baixo | `needs_revalidation` aparece no `gameforge next` e `gameforge pipeline show` com explicação clara até cada fase afetada salvar novo checkpoint concluído. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes (Módulos 1 + 2 + 3 + 4 + 5) passando 100% em `unittest`
- [ ] Teste de jornada completa das 7 fases (`/start` até `/polish-release` concluído) validado ponta a ponta
- [ ] Latência de `pipeline show`, `phase can-enter` e `next` confirmada `< 300ms`
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
