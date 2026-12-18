# Roadmap: Hub Vivo de Documentação de Jogos & Retomada Instantânea (`living-game-docs-hub`)

> Identificador: `009-living-game-docs-hub`
> Data: `2026-12-18`
> Requirements: `_reversa_forward/009-living-game-docs-hub/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

Criar `src/gameforge/docs_hub.py` como motor central de documentação viva anti-amnésia do GameForge:
- Gera automaticamente `docs/GAME_INDEX.md` (`<= 120` linhas) e `docs/story/historia.md` no `gameforge init`.
- Gerencia MDs modulares categorizados (`mechanic`, `world`, `enemy`, `system`, `story`) com perguntas guiadas de descoberta e listas vivas ("O que Está Certo", "O que Já Foi Feito", "O que Ainda Falta Fazer").
- Calcula progresso real lendo checkboxes diretamente dos arquivos `.md` em disco.
- Expõe `gameforge hub ...`, `gameforge story note ...`, `gameforge resume` e integra com `skills_installer.py` (`gameforge-docs-hub` + `gameforge/SKILL.md`) e `wizard.py`.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive | Nunca sobrescreve MDs existentes sem `--overwrite`; escrita atômica UTF-8 sem BOM; proteção contra path traversal. | respeita |
| Economia de tokens | `docs/GAME_INDEX.md` tem teto rígido `<= 120` linhas e `gameforge resume` entrega apenas índice + foco ativo. | respeita |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Adotar `docs/GAME_INDEX.md` como índice mestre oficial + `docs/story/historia.md` + `docs/{mechanics,world,enemies,systems}/<slug>.md`. | Mantém organização limpa sob `docs/` (compatível com todas as engines, inclusive Unity `Assets/` e Unreal `Content/`/`Source/` sem poluir a raiz da engine). | Colocar dezenas de MDs soltos na raiz do projeto. | 🟢 |
| D-02 | Estender `ProjectState` com campos opcionais `active_doc`, `doc_hub` e `story_summary` com defaults seguros. | 100% retrocompatível com `.gameforge/state.json` existentes (schema 1.0). | Criar segundo banco JSON separado que poderia dessincronizar do checkpoint/rollback. | 🟢 |
| D-03 | Calcular contagens `[x]`/`[ ]`/aprovados diretamente do conteúdo Markdown em disco ao rodar `sync_game_index` e `build_resume_brief`. | Mesmo que a IA ou o usuário edite o `.md` manualmente, o índice mestre e a retomada refletem a verdade física. | Confiar apenas em contadores estáticos no JSON. | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente. | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `living-game-docs-hub` | `_reversa_sdd/prd.md` | componente-novo | Cria `src/gameforge/docs_hub.py` e testes `tests/test_docs_hub.py` + `tests/test_cli_docs_hub.py`. |
| `state.py` | `_reversa_sdd/addenda/001-cli-state-engine.md` | contrato-alterado | Adiciona campos opcionais `active_doc`, `doc_hub`, `story_summary` e inicializa o Hub Vivo em `init_project()`. |
| `context.py` | `_reversa_sdd/addenda/001-cli-state-engine.md` | contrato-alterado | Inclui `game_index` e `active_doc` no manifesto de contexto sem quebrar limite `<= 4` de `files`. |
| `skills_installer.py` | `_reversa_sdd/addenda/003-studio-agents-registry.md` | contrato-alterado | Atualiza `gameforge/SKILL.md` com protocolo de retomada por `docs/GAME_INDEX.md` e adiciona skill `gameforge-docs-hub` (`/game-doc`). |
| `cli.py` & `wizard.py` | `_reversa_sdd/addenda/008-interactive-wizard.md` | contrato-alterado | Expõe `gameforge hub ...`, `gameforge story note`, `gameforge resume` e submenu dedicado no wizard. |

## 6. Delta no modelo de dados

- Detalhe completo em: `_reversa_forward/009-living-game-docs-hub/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge hub`, `story`, `resume` | CLI + JSON | `_reversa_forward/009-living-game-docs-hub/interfaces/cli-docs-hub.md` |

## 8. Plano de migração

Retrocompatível: projetos antigos sem `docs/GAME_INDEX.md` continuam funcionando e podem rodar `gameforge hub sync` para gerar o índice imediatamente.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Índice `docs/GAME_INDEX.md` crescer demais com dezenas de mecânicas | médio | média | Truncamento determinístico respeitando estritamente `max_lines` (padrão 120) com aviso apontando para `gameforge hub list`. |
| Importação circular entre `state.py` e `docs_hub.py` | médio | baixa | `init_project` faz importação local controlada ou helper sem ciclo. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes existentes + novos testes de `docs_hub` e CLI passando 100%
- [ ] `legacy-impact.md`, `regression-watch.md`, `onboarding.md`, `progress.jsonl` e adendo `_reversa_sdd/addenda/009-living-game-docs-hub.md` gerados

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-plan` | reversa |
