# Roadmap: Gerador de Projetos Starter Jogáveis (`starter-scaffolding`)

> Identificador: `006-starter-scaffolding`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/006-starter-scaffolding/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

A feature `006-starter-scaffolding` adiciona o submódulo `src/gameforge/scaffolder.py` (100% biblioteca padrão Python 3.10+) e o subcomando `gameforge scaffold [perfil] [--dry-run] [--force]` em `src/gameforge/cli.py`, atualizando também o skill `gameforge-prototype` em `src/gameforge/skills_installer.py` para mencionar o scaffolding automático. Cada starter (`web-html5`, `pygame`, `godot4-2d`) separa lógica pura testável da camada visual, casa exatamente com os comandos padrão do Módulo 4 (`gameforge run`, `test`, `build`), executa pré-checagem completa de conflitos antes de gravar qualquer arquivo e realiza rollback limpo em erro de E/S.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | Pré-checagem de conflitos antes da primeira escrita + bloqueio sem `--force` + rollback de arquivos recém-criados em erro de E/S + `--dry-run`. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Separar lógica pura de jogo (`game_core.py` em Pygame, `src/game_logic.mjs` em Web HTML5) da renderização gráfica nos starters gerados. | Permite executar `gameforge test` com 100% de sucesso mesmo em terminais headless sem placa gráfica ou biblioteca visual instalada. | Acoplar lógica de jogo ao loop de janela gráfica (impede testes automatizados simples). | 🟢 |
| D-02 | Usar escrita transacional com pré-validação de caminhos (`safe_resolve_relative`) + pré-verificação de existência + rollback de arquivos novos em caso de `OSError`. | Garante zero escrita parcial e protege o código existente do usuário. | Gravar arquivo por arquivo sem pré-checagem de conflito. | 🟢 |
| D-03 | Alinhar `package.json` do starter `web-html5` com scripts `dev`, `test` (`node --test`), `build` e `package:desktop` (Electron/Tauri) + `electron/main.cjs`. | Compatibilidade imediata com `engine_commands` definidos no Módulo 4 (`RN-07`). | Gerar apenas `index.html` solto sem contrato de build/test. | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente. | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `starter-scaffolding` | `_reversa_sdd/addenda/004-engine-adapter-advisor.md` | componente-novo | Cria `src/gameforge/scaffolder.py` e testes unitários/CLI em `tests/`. |
| `cli.py` e `skills_installer.py` | `_reversa_sdd/addenda/003-studio-agents-registry.md` | contrato-alterado | Expõe `gameforge scaffold` na CLI e menciona o comando no skill `gameforge-prototype`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: nenhuma mudança de schema em `.gameforge/state.json`; grava um checkpoint informativo após gerar o starter e registra a lista de arquivos gerados no retorno da API/CLI.
- Detalhe completo em: `_reversa_forward/006-starter-scaffolding/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge scaffold` | CLI / arquivo | `_reversa_forward/006-starter-scaffolding/interfaces/cli-scaffold.md` |

## 8. Plano de migração

n/a — 100% retrocompatível com projetos existentes da v1.0.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Sobrescrever código já editado pelo usuário ao rodar `scaffold` novamente | alto | médio | Pré-verificação de existência bloqueia todos os arquivos se qualquer um existir sem `--force`. |
| Teste do starter `web-html5` falhar em PCs sem Node instalado durante a suíte do GameForge | baixo | baixo | A suíte do GameForge valida estrutura/JSON dos 6 arquivos de `web-html5` sempre e executa `node --test` quando `node` estiver disponível no PATH; para `pygame`, executa `python3 -m unittest` em 100% dos ambientes. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes (Módulos 1–5 + Módulo 6) passando 100% em `unittest`
- [ ] Teste real de `gameforge scaffold pygame` + `gameforge test` passando dentro de projeto temporário
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
