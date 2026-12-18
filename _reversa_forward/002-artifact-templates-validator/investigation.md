# Investigation: `artifact-templates-validator`

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`
> Referências: `_reversa_sdd/sdd/artifact-templates-validator.md`, `_reversa_sdd/addenda/001-cli-state-engine.md`, `_reversa_forward/002-artifact-templates-validator/requirements.md`

## 1. Integração com o Módulo 1 (`001-cli-state-engine`)

- `src/gameforge/io_utils.py` já provê `atomic_write_text`, `safe_resolve_relative` e `normalize_relative_posix`.
- `src/gameforge/state.py` já mantém `ProjectState.artifacts` e `save_state(project_root, state)`.
- `src/gameforge/context.py` já prioriza automaticamente `docs/game/context-digest.md` sobre `docs/game/gdd.md` na Fase 5 quando o arquivo existe em disco (`choose_digest_or_gdd()`). Ou seja, o Módulo 2 encaixa diretamente no gancho já preparado no Módulo 1!

## 2. Regras estruturais dos 8 templates oficiais

| Tipo | Fase | Caminho padrão | Seções obrigatórias (normalizadas por aliases) |
|------|------|----------------|------------------------------------------------|
| `game-brief` | `ideation` | `docs/game/game-brief.md` | Visão / Conceito, Gênero e Plataforma, Pilares do Jogo, Público e Referências, Escopo da v1 |
| `gdd` | `design` | `docs/game/gdd.md` | Loop Principal, Mecânicas e Controles, Sistemas e Progressão, Narrativa e Mundo, Direção de Arte, Direção de Áudio |
| `prototype-report` | `prototype` | `docs/game/prototype-report.md` | Objetivo do Protótipo, Engine e Execução, O que foi testado, Validação de Diversão, Próximos Ajustes |
| `art-audio-plan` | `art_audio` | `docs/game/art-audio-plan.md` | Estilo Visual, Lista de Assets 2D, Lista de Áudio e Trilha, Pipeline de Importação |
| `backlog` | `implementation` | `docs/features/backlog.md` | Ordem de Implementação, Lista de Features |
| `feature-spec` | `implementation` | `docs/features/<slug>.md` | Objetivo da Feature, Comportamento Esperado, Critérios de Aceite, Dependências e Assets |
| `qa-report` | `qa` | `docs/qa/qa-report.md` | Plano de Testes, Critérios de Aceitação Verificados, Relatório de Bugs |
| `release-checklist` | `release` | `docs/game/release-checklist.md` | Build Executável, Telas Essenciais e Game Feel, Pacote de Publicação em Loja, Pós-Lançamento |

## 3. Fórmula determinística de score (`RN-07` — `game-brief` e `gdd`)

- **Completude de seções (50 pontos):** proporcional às seções obrigatórias presentes e não vazias (`N/A — Justificativa: <motivo>` conta como preenchida).
- **Densidade e clareza de conteúdo (30 pontos):** verifica número mínimo de palavras por seção preenchida (≥ 8 palavras ou `N/A — Justificativa:`) e penaliza termos vagos isolados (`"a definir"`, `"em breve"`, `"etc..."`).
- **Ausência de placeholders (20 pontos):** inicia em 20 e desconta 5 pontos por placeholder pendente (`TODO:`, `TBD`, `[PREENCHER...]`), mínimo 0.
- **Critério de aprovação (`PASS`):** `missing_sections == []`, `empty_sections == []`, `unfilled_placeholders == []` **E** `score >= 80`.
