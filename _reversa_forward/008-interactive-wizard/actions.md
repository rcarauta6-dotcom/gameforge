# Actions: Assistente Interativo Guiado no Terminal (`interactive-wizard`)

> Identificador: `008-interactive-wizard`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/008-interactive-wizard/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 5 |
| Paralelizáveis (`[//]`) | 0 |
| Maior cadeia de dependência | 4 (`T002 → T003 → T004 → T005`) |

## Fase 1, Preparação

_Nenhuma preparação extra necessária (todas as APIs e exceções dos Módulos 1–7 já estão prontas)._

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Criar testes unitários de `run_wizard` com `input_fn`/`output_fn` (onboarding, submenus 1–7, erros amigáveis, opção inválida e EOF) | - | - | `tests/test_wizard.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Implementar `src/gameforge/wizard.py` com onboarding guiado e menu principal numerado cobrindo os 7 módulos | - | - | `src/gameforge/wizard.py` | 🟢 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | Expor subcomando `gameforge wizard [--project-dir <dir>]` em `src/gameforge/cli.py` | T002 | - | `src/gameforge/cli.py` | 🟢 | [X] |
| T004 | Criar teste ponta a ponta via subprocesso enviando fluxo completo por `stdin` para `gameforge wizard` | T003 | - | `tests/test_cli_wizard.py` | 🟢 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T005 | Rodar suíte completa (`unittest`) e atualizar `README.md` destacando `gameforge wizard` como porta de entrada para iniciantes | T001, T004 | - | `README.md` | 🟢 | [X] |

## Notas de execução

- 2026-12-17: Todas as 5 ações executadas com sucesso; 80/80 testes `unittest` aprovados (Módulos 1 a 8 completos).

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
