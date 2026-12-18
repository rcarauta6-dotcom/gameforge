# Roadmap: Templates, Memória Documental e Validador (`artifact-templates-validator`)

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/002-artifact-templates-validator/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O Módulo 2 estende o pacote modular `src/gameforge/` (criado em `001-cli-state-engine`) com três submódulos coesos usando 100% biblioteca padrão Python 3.10+: `templates.py` (catálogo e renderização segura dos 8 templates Markdown das 7 fases), `validator.py` (validação estrutural determinística com normalização de acentos, detecção de placeholders, suporte a `N/A — Justificativa:`, regras específicas de `qa-report` e `release-checklist`, e scorer determinístico `0–100` com corte `>= 80` para `game-brief` e `gdd`) e `digest.py` (consolidador compacto `docs/game/context-digest.md` com teto estrito de `<= 120` linhas). A CLI em `src/gameforge/cli.py` ganha os grupos de subcomandos `template`, `validate` e `digest` reutilizando `io_utils.py`, `state.py` e `errors.py`.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | `template init` nunca sobrescreve artefatos existentes sem `--overwrite`, e `validate` opera estritamente em modo somente leitura. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual; nenhum princípio adicional registrado. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Embutir os 8 templates Markdown como dados declarativos em `src/gameforge/templates.py` com renderização parametrizada (`project_name`, `date`, `feature_slug`). | Elimina problemas de empacotamento de arquivos soltos no `pip`/execução direta por `PYTHONPATH=src` e mantém tempo de resposta < 10ms. | Carregar arquivos `.md` externos fora de `src/` via caminhos relativos frágeis. | 🟡 |
| D-02 | Normalizar títulos `## ...` com `unicodedata.normalize("NFD")` removendo marcas diacríticas + caixa baixa + stripping de numeração opcional (`## 2. Mecanicas` casa com `mecanicas`). | Implementa `RN-03` evitando falsos negativos por acentuação ou numeração de títulos escritos por diferentes IAs. | Match literal exato de strings de cabeçalho. | 🟡 |
| D-03 | Implementar score determinístico `0–100` para `game-brief` e `gdd` (`RN-07`) com 3 dimensões: Completude de seções obrigatórias (50 pts), Densidade mínima de conteúdo sem termos vagos (30 pts) e Ausência de placeholders pendentes (20 pts), exigindo `score >= 80` e zero seções obrigatórias ausentes para `PASS`. | Reproduz o rigor objetivo do `spec_scorer` do Reversa em < 5ms, 100% determinístico e transparente no JSON (`score`, `score_breakdown`). | Avaliação subjetiva via chamada paga de LLM. | 🟢 |
| D-04 | Extrair métricas estruturadas de tabelas Markdown em `qa-report` (`blocker`/`major`/`minor` x `open`/`closed`) e checkboxes (`- [ ]` vs `- [x]`/`- [X]`) em `release-checklist` via regex leve. | Atende `RF-04` e `RF-05` sem exigir parser externo de Markdown (zero dependências). | Instalar bibliotecas de AST Markdown (`markdown-it-py`, `mistune`). | 🟡 |
| D-05 | Construir `docs/game/context-digest.md` (`digest.py`) por extração determinística de seções-chave com truncamento controlado garantindo `len(lines) <= max_lines` (padrão 120) e registro automático em `state.artifacts["context-digest"]`. | Integra-se diretamente ao `choose_digest_or_gdd()` já implementado em `src/gameforge/context.py` (`001-cli-state-engine`), reduzindo tokens na Fase 5. | Pedir para o LLM reescrever o digest manualmente a cada sessão. | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa oriunda de `[DÚVIDA]` não resolvida (`RN-07` foi confirmada em `/reversa-clarify`). | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `artifact-templates-validator` | `_reversa_sdd/sdd/artifact-templates-validator.md` | componente-novo | Cria `src/gameforge/templates.py`, `src/gameforge/validator.py`, `src/gameforge/digest.py` e suas suítes de testes em `tests/`. |
| `cli-state-engine` (`cli.py`) | `_reversa_sdd/addenda/001-cli-state-engine.md` | contrato-alterado | Adiciona os subcomandos `template list`, `template init`, `validate` e `digest build` em `src/gameforge/cli.py` sem alterar os comandos existentes. |

## 6. Delta no modelo de dados

- Resumo das mudanças: nenhum campo novo obrigatório em `.gameforge/state.json`; o Módulo 2 apenas popula o mapa `state.artifacts` existente (chaves `game-brief`, `gdd`, `prototype-report`, `art-audio-plan`, `backlog`, `feature:<slug>`, `qa-report`, `release-checklist`, `context-digest`) e define o payload JSON `ArtifactValidationReport`.
- Detalhe completo em: `_reversa_forward/002-artifact-templates-validator/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge template` / `validate` / `digest` | CLI / arquivo | `_reversa_forward/002-artifact-templates-validator/interfaces/cli-templates-validator.md` |

## 8. Plano de migração

n/a — 100% retrocompatível com `.gameforge/state.json` v1.0 criado pelo Módulo 1.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Falso positivo de placeholder em trechos de exemplo ou código dentro do GDD | médio | médio | Detectar placeholders apenas em padrões claros (`TODO:`, `TBD`, `[PREENCHER...]`, `<preencher...>`) ignorando blocos fenced de código (` ``` `). |
| Falso negativo em títulos com sinônimos leves ou numeração diferente | médio | médio | Cada seção obrigatória aceita lista de aliases normalizados (sem acento, minúsculo, sem prefixo numérico `## 1.`). |
| Arquivo com encoding inválido (Latin-1/binário) quebrar validação com traceback | baixo | médio | Capturar `UnicodeDecodeError` e `OSError` no leitor de `validator.py` lançando `GameForgeIOError` (código `2`) com instrução clara em português. |
| `context-digest.md` ultrapassar 120 linhas em projetos com GDD ou backlog muito extensos | médio | alto | Aplicar orçamento fixo de linhas por bloco + corte final garantido com linha de aviso indicando onde ler o documento completo. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes existentes do Módulo 1 (21) + novos testes do Módulo 2 passando 100% em `unittest`
- [ ] Validação de arquivo de 500 KB medida em `< 250ms`
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
