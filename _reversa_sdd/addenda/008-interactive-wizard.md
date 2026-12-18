# Adendo de Entrega: `008-interactive-wizard`

> Identificador da feature: `008-interactive-wizard`
> Data: `2026-12-17T23:50:40-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 8 (v1.3) do GameForge (`interactive-wizard`), entregando em `src/gameforge/wizard.py` e no comando `gameforge wizard` um assistente interativo com menus numerados em português simples que integra todos os 7 módulos anteriores (onboarding automático com instalação de Agent Skills, próximo passo e contexto mínimo, templates/validação/digest, escolha agnóstica de engine 2D + `scaffold`, geração procedural de sprites PNG e efeitos WAV, gestão de features/checkpoints, execução `run`/`test`/`build` e guia dos 19 agentes), com tratamento resiliente de erros e `EOF`/`Ctrl+C`.

- **Ações concluídas:** 5 de 5 (`T001`–`T005`) em `_reversa_forward/008-interactive-wizard/actions.md` e `progress.jsonl`.
- **Verificação:** 80 de 80 testes automatizados (`unittest`, todos os 8 módulos do GameForge) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | A experiência guiada para iniciantes no terminal foi consolidada no assistente interativo `gameforge wizard` (`src/gameforge/wizard.py`), ver `legacy-impact.md` da feature. |
| `_reversa_sdd/personas.md` | `#persona-1-criador-de-jogos-iniciante` | `componente-novo` | Todos os 7 passos da jornada da persona iniciante agora podem ser conduzidos por menus numerados sem decorar flags ou subcomandos. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`.
- Detalhes completos em: `_reversa_forward/008-interactive-wizard/regression-watch.md`.

## Fontes

- `_reversa_forward/008-interactive-wizard/requirements.md`
- `_reversa_forward/008-interactive-wizard/roadmap.md`
- `_reversa_forward/008-interactive-wizard/actions.md`
- `_reversa_forward/008-interactive-wizard/progress.jsonl`
- `_reversa_forward/008-interactive-wizard/legacy-impact.md`
- `_reversa_forward/008-interactive-wizard/regression-watch.md`
