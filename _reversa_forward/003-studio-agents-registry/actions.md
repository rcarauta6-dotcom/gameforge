# Actions: Hierarquia de Agentes e Agent Skills (`studio-agents-registry`)

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/003-studio-agents-registry/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 8 |
| Paralelizáveis (`[//]`) | 2 |
| Maior cadeia de dependência | 6 (`T001 → T004 → T005 → T006 → T007 → T008`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar exceções de instalação de skills (`SkillInstallConflictError`, `UnknownTargetEngineError`) | - | - | `src/gameforge/errors.py` | 🟡 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T002 | Criar testes unitários do catálogo dos 19 agentes (3 Tiers, `for-phase`, escalonamento Tier 1, `agents help`) | T001 | `[//]` | `tests/test_agents.py` | 🟡 | [X] |
| T003 | Criar testes unitários do bundle de 8 skills + 19 agentes, auditor YAML/250 linhas, conflito SHA-256, rollback em erro e desinstalação limpa | T001 | `[//]` | `tests/test_skills_installer.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Implementar catálogo declarativo dos 19 agentes em 3 Tiers, filtros por tier/fase, renderizador `.md` e `render_agents_help` | T001 | - | `src/gameforge/agents.py` | 🟡 | [X] |
| T005 | Implementar gerador dos 8 skills raiz + 19 agentes em `gameforge/agents/*.md`, auditor, instalador transacional SHA-256 e `uninstall_skills` | T004 | - | `src/gameforge/skills_installer.py` | 🟢 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T006 | Estender `src/gameforge/cli.py` com subcomandos `agents list/for-phase/help`, `install-skills` e `uninstall-skills` com `--json` | T005 | - | `src/gameforge/cli.py` | 🟡 | [X] |
| T007 | Criar testes ponta a ponta via subprocesso para `agents`, `install-skills` e `uninstall-skills` | T006 | - | `tests/test_cli_agents_skills.py` | 🟡 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T008 | Rodar suíte completa (`unittest`), validar auditoria do bundle de skills e atualizar `README.md` | T002, T003, T007 | - | `README.md` | 🟡 | [X] |

## Notas de execução

- 2026-12-17: Todas as 8 ações executadas com sucesso; 49/49 testes `unittest` (Módulos 1 + 2 + 3) aprovados e 27/27 arquivos `.md` de skills/agentes auditados (`<= 250` linhas, YAML válido, escalonamento Tier 1).

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
