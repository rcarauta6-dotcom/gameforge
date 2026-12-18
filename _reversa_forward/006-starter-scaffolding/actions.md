# Actions: Gerador de Projetos Starter Jogáveis (`starter-scaffolding`)

> Identificador: `006-starter-scaffolding`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/006-starter-scaffolding/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 7 |
| Paralelizáveis (`[//]`) | 2 |
| Maior cadeia de dependência | 5 (`T001 → T003 → T004 → T006 → T007`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar exceção `ScaffoldConflictError` em `src/gameforge/errors.py` | - | - | `src/gameforge/errors.py` | 🟢 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Criar testes unitários de `web-html5`, `pygame` (rodando testes reais), `godot4-2d`, conflitos, `--dry-run` e rollback em erro de E/S | T001 | - | `tests/test_scaffolder.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | Implementar `src/gameforge/scaffolder.py` com starters jogáveis/testáveis (`web-html5`, `pygame`, `godot4-2d`), inferência de engine e escrita transacional | T001 | - | `src/gameforge/scaffolder.py` | 🟢 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Expor subcomando `gameforge scaffold [perfil] [--dry-run] [--force]` em `src/gameforge/cli.py` | T003 | `[//]` | `src/gameforge/cli.py` | 🟢 | [X] |
| T005 | Atualizar instruções do skill `gameforge-prototype` para orientar uso de `gameforge scaffold` | T003 | `[//]` | `src/gameforge/skills_installer.py` | 🟢 | [X] |
| T006 | Criar teste ponta a ponta via subprocesso (`init → engine select pygame → scaffold → test`) | T004 | - | `tests/test_cli_scaffolder.py` | 🟢 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T007 | Rodar suíte completa (`unittest`), validar latência `< 150ms` e atualizar `README.md` | T002, T005, T006 | - | `README.md` | 🟢 | [X] |

## Notas de execução

- 2026-12-17: Todas as 7 ações executadas com sucesso; 69/69 testes `unittest` aprovados (incluindo execução real de `gameforge test` sobre o starter `pygame` gerado e validação `< 150ms`).

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
