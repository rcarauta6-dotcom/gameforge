# Actions: Templates, Memória Documental e Validador (`artifact-templates-validator`)

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/002-artifact-templates-validator/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 10 |
| Paralelizáveis (`[//]`) | 5 |
| Maior cadeia de dependência | 6 (`T001 → T005 → T006 → T008 → T009 → T010`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar exceções de templates e validação (`TemplateNotFoundError`, `ArtifactAlreadyExistsError`, `InvalidArtifactTypeError`) | - | - | `src/gameforge/errors.py` | 🟡 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Criar testes unitários de listagem e inicialização segura dos 8 templates (`--overwrite`, `feature-spec`, `state.json`) | T001 | `[//]` | `tests/test_templates.py` | 🟡 | [X] |
| T003 | Criar testes unitários do validador (acentos, `N/A — Justificativa:`, placeholders, `qa-report`, `release-checklist`, score `0–100` >= 80, encoding inválido) | T001 | `[//]` | `tests/test_validator.py` | 🟢 | [X] |
| T004 | Criar testes unitários de `context-digest.md` (`≤ 120` linhas e seleção automática em `build_context_manifest`) | T001 | `[//]` | `tests/test_digest.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T005 | Implementar catálogo dos 8 templates oficiais, metadados de seções obrigatórias e `init_template` atômico | T001 | - | `src/gameforge/templates.py` | 🟡 | [X] |
| T006 | Implementar `validate_artifact` e `validate_all_artifacts` (normalização, placeholders, `qa-report`, `release-checklist`, score `0–100` >= 80) | T005 | `[//]` | `src/gameforge/validator.py` | 🟢 | [X] |
| T007 | Implementar `build_context_digest` (teto estrito `≤ 120` linhas e registro em `state.artifacts`) | T005 | `[//]` | `src/gameforge/digest.py` | 🟢 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T008 | Estender `src/gameforge/cli.py` com subcomandos `template list/init`, `validate` (`--type` / `--all`) e `digest build` (`--max-lines`) com `--json` | T006, T007 | - | `src/gameforge/cli.py` | 🟡 | [X] |
| T009 | Criar testes ponta a ponta via subprocesso para `template`, `validate` e `digest` | T008 | - | `tests/test_cli_templates_validator.py` | 🟡 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T010 | Rodar suíte completa (`unittest`), validar latência `< 250ms` em arquivo de 500 KB e atualizar `README.md` | T002, T003, T004, T009 | - | `README.md` | 🟡 | [X] |

## Notas de execução

- 2026-12-17: Todas as 10 ações executadas com sucesso; 37/37 testes `unittest` (Módulo 1 + Módulo 2) aprovados, incluindo validação de arquivo de 500 KB abaixo de 250 ms.

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
