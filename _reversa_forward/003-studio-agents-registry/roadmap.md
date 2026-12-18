# Roadmap: Hierarquia de Agentes e Agent Skills (`studio-agents-registry`)

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/003-studio-agents-registry/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O Módulo 3 adiciona dois submódulos em `src/gameforge/` usando 100% biblioteca padrão Python 3.10+: `agents.py` (catálogo declarativo dos 19 agentes distribuídos nos 3 Tiers de estúdio de jogos, consulta por tier/fase, guia acessível em PT-BR e renderização individual de definições `.md` com regra de escalonamento para Tier 1) e `skills_installer.py` (gerador e auditor do pacote enxuto de **8 skills raiz** `gameforge` + 7 comandos de fase + **19 subarquivos** `gameforge/agents/<id>.md`, instalador transacional com verificação de conflito por SHA-256, registro em `.gameforge/skills-manifest.json` e desinstalador limpo). A CLI em `src/gameforge/cli.py` é estendida com os comandos `agents`, `install-skills` e `uninstall-skills`.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | Prefixo `gameforge-` (e `gameforge`) evita colisão com outros skills; detecção por hash SHA-256 bloqueia sobrescrita de edições manuais sem `--force`; `uninstall-skills` remove apenas caminhos listados no manifesto. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual; nenhum princípio adicional registrado. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Expor **8 skills raiz** (`gameforge` + `gameforge-start`, `gameforge-design-gdd`, `gameforge-prototype`, `gameforge-art-pipeline`, `gameforge-implement-feature`, `gameforge-qa-run`, `gameforge-polish-release`) e empacotar os 19 papéis em `gameforge/agents/<id>.md`. | Cumpre diretamente `RN-07` confirmada em `/reversa-clarify`, mantendo a lista de skills limpa no assistente de IA e economizando tokens de prompt de sistema. | Criar 27 diretórios raiz de skill (poluição do catálogo da IA). | 🟢 |
| D-02 | Calcular e persistir `sha256` de cada arquivo instalado em `.gameforge/skills-manifest.json` para detectar modificações manuais do usuário antes de reinstalar/atualizar. | Implementa `EC-01` e `RN-05` de forma determinística usando `hashlib.sha256` da stdlib. | Sobrescrever silenciosamente ou depender de timestamps de modificação (`mtime`). | 🟡 |
| D-03 | Executar instalação em duas etapas: (1) pré-validação completa do bundle (frontmatter YAML, <= 250 linhas, regra de escalonamento) + detecção de conflitos em memória; (2) escrita atômica com rollback de arquivos criados na transação se ocorrer `OSError`/`PermissionError`. | Garante zero instalação parcial em erro de permissão (`EC-04`) ou pacote inconsistente (`EC-03`). | Copiar arquivos diretamente sem pré-verificação nem rollback. | 🟡 |
| D-04 | Mapear alvos de plataforma padrão (`antigravity`: `.agents/skills`, `gemini-cli`: `.gemini/skills`, `claude-code`: `.claude/skills`, `codex`: `.codex/skills`, `opencode`: `.opencode/skills`, `all`: todos os 5, `custom`: `--dest <dir>`). | Suporta portabilidade imediata nas 5 principais engines compatíveis com Agent Skills sem acoplamento a uma única ferramenta. | Suportar apenas uma engine fixa. | 🟡 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente (`RN-07` fechada em `/reversa-clarify`). | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `studio-agents-registry` | `_reversa_sdd/sdd/studio-agents-registry.md` | componente-novo | Cria `src/gameforge/agents.py`, `src/gameforge/skills_installer.py` e suítes de testes em `tests/`. |
| `cli-state-engine` (`cli.py`) | `_reversa_sdd/addenda/001-cli-state-engine.md` | contrato-alterado | Adiciona subcomandos `agents list/for-phase/help`, `install-skills` e `uninstall-skills` em `src/gameforge/cli.py`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: cria o manifesto local `.gameforge/skills-manifest.json` registrando versão, targets, caminhos relativos e hashes SHA-256 de cada arquivo instalado (sem alterar o schema v1.0 de `.gameforge/state.json`).
- Detalhe completo em: `_reversa_forward/003-studio-agents-registry/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge agents` / `install-skills` / `uninstall-skills` + formato `SKILL.md` | CLI / arquivo | `_reversa_forward/003-studio-agents-registry/interfaces/cli-agents-skills.md` |

## 8. Plano de migração

n/a — 100% retrocompatível com os Módulos 1 e 2.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Desinstalação apagar skills de terceiros (ex.: `.agents/skills/reversa/`) | alto | baixo | `uninstall_skills` só remove caminhos exatos registrados em `.gameforge/skills-manifest.json` e só remove diretórios se ficarem completamente vazios. |
| Arquivo `SKILL.md` ultrapassar 250 linhas ou quebrar frontmatter YAML em futuras edições | médio | médio | Auditor automático `audit_skill_bundle()` coberto por teste unitário obrigatório rodando em todo `unittest`. |
| Destino `--dest` fora do workspace usado indevidamente | médio | baixo | Para targets padrão, validar caminhos dentro do workspace via `safe_resolve_relative`; para `--target custom --dest <caminho>`, aceitar caminho explícito informado pelo usuário com validação de permissão de escrita e rollback em erro. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes (Módulos 1 + 2 + 3) passando 100% em `unittest`
- [ ] 100% dos 8 skills + 19 definições de agentes aprovados no auditor automático (`<= 250` linhas, frontmatter YAML válido, regra de escalonamento para Tier 1)
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
