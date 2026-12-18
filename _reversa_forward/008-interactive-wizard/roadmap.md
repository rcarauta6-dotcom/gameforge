# Roadmap: Assistente Interativo Guiado no Terminal (`interactive-wizard`)

> Identificador: `008-interactive-wizard`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/008-interactive-wizard/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

A feature `008-interactive-wizard` cria o submódulo `src/gameforge/wizard.py` (100% stdlib, sem `curses`, compatível com Linux/Windows/macOS) que orquestra em menus numerados em português simples todas as funções já implementadas nos Módulos 1 a 7, recebendo `input_fn` e `output_fn` injetáveis para 100% de testabilidade automatizada. A CLI em `src/gameforge/cli.py` expõe `gameforge wizard [--project-dir <dir>]`.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | Todas as operações delegam para os módulos seguros existentes; cancelar no onboarding ou digitar `0`/EOF/Ctrl+C encerra limpo sem modificar disco. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Projetar `run_wizard(project_root, *, input_fn=input, output_fn=print)` como camada fina de diálogo sobre as funções públicas de `state`, `checkpoints`, `context`, `templates`, `validator`, `digest`, `agents`, `skills_installer`, `engine_advisor`, `pipeline`, `scaffolder` e `assets_gen`. | Zero duplicação de lógica de negócio e cobertura determinística em `unittest` sem precisar de TTY real. | Implementar TUI com `curses` ou `rich`/`questionary` (exige dependência externa ou quebra no Windows/CI). | 🟢 |
| D-02 | Envolver cada ação do menu em `try ... except GameForgeError as exc:` exibindo `exc.format_human()` e retornando ao menu principal. | Garante `RN-03` (zero stack trace bruto e experiência acolhedora para iniciantes). | Encerrar o processo ao primeiro erro de pré-requisito. | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente. | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `interactive-wizard` | `_reversa_sdd/personas.md` | componente-novo | Cria `src/gameforge/wizard.py` e testes unitários/CLI em `tests/`. |
| `cli.py` | `_reversa_sdd/addenda/001-cli-state-engine.md` | contrato-alterado | Adiciona subcomando `gameforge wizard [--project-dir <dir>]`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: nenhuma mudança em `.gameforge/state.json` (apenas leitura/escrita via APIs dos Módulos 1–7).
- Detalhe completo em: `_reversa_forward/008-interactive-wizard/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge wizard` | CLI interativa | `_reversa_forward/008-interactive-wizard/interfaces/cli-wizard.md` |

## 8. Plano de migração

n/a — 100% retrocompatível.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Loop infinito se `stdin` fechar (EOF) em automação ou teste | alto | baixo | Capturar `EOFError` e `KeyboardInterrupt` retornando código `0` imediatamente. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes (Módulos 1–7 + Módulo 8) passando 100% em `unittest`
- [ ] Teste ponta a ponta via subprocesso enviando entrada por `stdin` validado
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
