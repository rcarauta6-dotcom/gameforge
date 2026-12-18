# Roadmap: Consultor Agnóstico de Engine e Setup (`engine-adapter-advisor`)

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/004-engine-adapter-advisor/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O Módulo 4 adiciona o submódulo `src/gameforge/engine_advisor.py` (100% stdlib Python 3.10+: `platform`, `shutil`, `subprocess`, `shlex`), estende `ProjectState` em `src/gameforge/state.py` de forma retrocompatível com o campo opcional `engine_commands: dict[str, str]` e expõe na CLI (`src/gameforge/cli.py`) os comandos `env check`, `env verify`, `engine profiles`, `engine recommend`, `engine select`, `run`, `test` e `build`. O perfil `web-html5` inclui empacotamento desktop (Electron/Tauri) no contrato padrão de `build` conforme `RN-07`, mantendo total liberdade agnóstica via perfis `pygame`, `godot4-2d` e `custom`.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | `env check` é 100% somente leitura; nenhuma instalação silenciosa ou escalada de privilégios ocorre; `state.json` mantém compatibilidade retroativa com projetos já criados. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual; nenhum princípio adicional registrado. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Sondar ferramentas em `env check` via `shutil.which` + `subprocess.run([exe, "--version"], timeout=0.5)` encerrando processos pendurados em `TimeoutExpired` com `status = "timeout"`. | Atende `RNF-01` (< 2s total, <= 500ms por binário) e `EC-01` de forma multiplataforma sem shell injection. | Invocar `os.system` ou subshell sem timeout. | 🟡 |
| D-02 | Estender `ProjectState` com `engine_commands: dict[str, str]` opcional (default `{}` na desserialização). | Preserva 100% de retrocompatibilidade com todos os testes e snapshots existentes dos Módulos 1–3. | Quebrar schema v1.0 criando arquivo de estado paralelo separado. | 🟢 |
| D-03 | Configurar o perfil `web-html5` com exportação `["web", "windows", "linux", "macos"]` e comando padrão de build `npm run build && npm run package:desktop` (Electron/Tauri), detalhando os pré-requisitos no `docs/game/tech-stack.md` gerado. | Implementa diretamente `RN-07` confirmada no `/reversa-clarify`, preparando projetos HTML5/Phaser tanto para Web (itch.io) quanto para lojas desktop (Steam). | Restringir `web-html5` apenas a `.zip` Web estático. | 🟢 |
| D-04 | Executar comandos de `verify`, `run`, `test` e `build` quebrando encadeamentos simples `&&` em estágios executados com `shlex.split(..., posix=os.name != "nt")` e `subprocess.run(..., shell=False)` imprimindo sempre o comando antes de rodar. | Garante transparência (`RN-04`), captura limpa de `FileNotFoundError` (`EC-03`) e compatibilidade Linux/Windows/macOS sem depender de shell POSIX. | Executar com `shell=True` (mascara `FileNotFoundError` e reduz portabilidade). | 🟡 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente (`RN-07` fechada em `/reversa-clarify`). | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `engine-adapter-advisor` | `_reversa_sdd/sdd/engine-adapter-advisor.md` | componente-novo | Cria `src/gameforge/engine_advisor.py` e testes unitários/CLI em `tests/`. |
| `cli-state-engine` (`state.py`, `cli.py`) | `_reversa_sdd/addenda/001-cli-state-engine.md` | delta-de-dados / contrato-alterado | Adiciona campo opcional `engine_commands` em `ProjectState` e subcomandos `env`, `engine`, `run`, `test`, `build` em `cli.py`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: acréscimo retrocompatível do campo `engine_commands: dict[str, str]` em `.gameforge/state.json` (`setup`, `verify`, `run`, `test`, `build`) e geração de `docs/game/tech-stack.md` registrado em `state.artifacts["tech-stack"]`.
- Detalhe completo em: `_reversa_forward/004-engine-adapter-advisor/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge env`, `engine`, `run`, `test`, `build` | CLI / arquivo | `_reversa_forward/004-engine-adapter-advisor/interfaces/cli-engine-advisor.md` |

## 8. Plano de migração

n/a — projetos sem `engine_commands` no `state.json` carregam automaticamente com `{}` sem necessidade de migração.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Binário travado no PATH atrasar `env check` além de 2 segundos | médio | baixo | Timeout rígido de `0.5s` por ferramenta + captura explícita de `subprocess.TimeoutExpired`. |
| Usuário executar `gameforge run` antes de configurar a engine ou após remover executável | médio | alto | Mensagens claras em português com sugestão imediata (`/prototype` ou `gameforge env verify`) sem tocar no `state.json`. |
| Empacotamento Electron/Tauri exigir Node/npm ou Rust não instalados no PC do iniciante | médio | médio | `gameforge env check` e `docs/game/tech-stack.md` indicam exatamente os pré-requisitos ausentes e comandos copiáveis de instalação para o SO detectado. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes (Módulos 1 + 2 + 3 + 4) passando 100% em `unittest`
- [ ] `env check` validado em `< 2s` e tratamento de timeout + executável ausente cobertos por testes
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
