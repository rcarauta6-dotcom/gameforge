# Roadmap: Motor CLI, Estado e Checkpoints (`cli-state-engine`)

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/001-cli-state-engine/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O módulo `cli-state-engine` será construído como o núcleo modular do pacote Python `gameforge` (`src/gameforge/`), usando exclusivamente a biblioteca padrão do Python 3.10+ (zero dependências de terceiros) para garantir latência < 200ms e portabilidade imediata em Linux, Windows e macOS. A implementação separa claramente utilitários de E/S atômica e segurança de caminhos (`io_utils.py`), exceções e códigos de saída (`errors.py`), persistência de estado (`state.py`), ciclo de vida/rotação/rollback de checkpoints (`checkpoints.py`), montagem do manifesto mínimo de contexto (`context.py`) e a interface de comandos (`cli.py`). Os testes automatizados usarão `unittest` da biblioteca padrão, permitindo verificação imediata sem instalar pacotes extras.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | O módulo cria apenas arquivos novos do GameForge e, em operação sobre projetos de jogos, nunca sobrescreve projetos já inicializados sem confirmação nem apaga backups de rollback. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual; nenhum princípio adicional registrado. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Adotar layout `src/gameforge/` com `pyproject.toml` (PEP 621) e entrypoint `gameforge` + `python3 -m gameforge`. | Garante isolamento de imports, instalação limpa (`pip install -e .`) e execução direta via `PYTHONPATH=src python3 -m gameforge` sem exigir virtualenv prévia. | Script monolítico na raiz; pacote plano sem `src/`. | 🟡 |
| D-02 | Utilizar 100% biblioteca padrão do Python 3.10+ (`argparse`, `dataclasses`, `json`, `pathlib`, `tempfile`, `os`, `unittest`). | Zero dependência externa para o Criador de Jogos Iniciante, inicialização instantânea (< 50ms) e compatibilidade validada em Python 3.14.4 local. | Click/Typer + Pydantic + Pytest (exigem instalação via pip/rede). | 🟡 |
| D-03 | Persistência atômica via `tempfile.mkstemp` no mesmo diretório de destino + `flush`/`fsync` + `os.replace`, sempre UTF-8 sem BOM e quebras LF. | Evita arquivos truncados em interrupções abruptas e funciona atomicamente em POSIX e Windows quando origem e destino estão no mesmo diretório. | Escrita direta com `open(..., "w")` (vulnerável a truncamento). | 🟡 |
| D-04 | Separar snapshots regulares (`cp-YYYYMMDD-HHMMSS-NNN.json`) de backups pré-rollback (`backup-YYYYMMDD-HHMMSS-NNN.json`) para aplicar rotação dos últimos 50 regulares preservando 100% dos backups. | Implementa diretamente `RN-07` confirmada no `/reversa-clarify`, com ordenação lexicográfica cronológica trivial e segura. | Misturar ambos sem distinção de prefixo ou manter campo separado em índice externo. | 🟢 |
| D-05 | Estimativa determinística de tokens no `gameforge context` usando heurística leve (`ceil(chars / 4)`) acompanhada de contagem exata de caracteres e linhas. | Zero dependência de tokenizador pesado (`tiktoken`), execução em < 10ms e sinalização transparente para o usuário controlar sua cota diária. | Carregar tokenizador externo ou omitir estimativa. | 🟡 |
| D-06 | Padronizar códigos de saída CLI (`0` sucesso, `1` erro de uso/estado/regra de negócio, `2` erro de I/O ou permissão, `3` erro de ambiente/runtime) e saída limpa em `stdout` para `--json`. | Permite que assistentes de IA (Gemini CLI, Antigravity, Claude Code) interpretem respostas de maneira determinística sem quebrar parsing de JSON. | Exceções não tratadas com stack trace e códigos arbitrários. | 🟡 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa oriunda de `[DÚVIDA]` não resolvida (todas as lacunas foram fechadas em `/reversa-clarify`). | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

Projeto greenfield ancorado nas specs SDD de `_reversa_sdd/sdd/`:

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `cli-state-engine` | `_reversa_sdd/sdd/cli-state-engine.md` | componente-novo | Cria o núcleo `src/gameforge/` (`errors.py`, `io_utils.py`, `state.py`, `checkpoints.py`, `context.py`, `cli.py`, `__main__.py`, `__init__.py`), `pyproject.toml` e suíte `tests/`. |
| Contrato CLI `gameforge` | `_reversa_sdd/sdd/cli-state-engine.md#8-design-e-interface` | contrato-novo | Expõe subcomandos `init`, `status`, `resume`, `context`, `checkpoint save/list`, `rollback` com suporte a `--json`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: criação greenfield dos schemas JSON locais `.gameforge/state.json` (`ProjectState`, `schema_version = "1.0"`) e `.gameforge/checkpoints/<id>.json` (`CheckpointSnapshot`, diferenciando `kind = "regular" | "rollback_backup"`).
- Detalhe completo em: `_reversa_forward/001-cli-state-engine/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge` (subcomandos e payloads `--json`) | CLI / arquivo | `_reversa_forward/001-cli-state-engine/interfaces/cli-commands.md` |

## 8. Plano de migração

n/a — projeto greenfield sem base de dados ou arquivos pré-existentes de projetos GameForge a migrar. Futuras mudanças de schema usarão `schema_version` no `state.json`.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| Path traversal em caminhos relativos informados via flags ou `state.json` editado manualmente | alto | baixo | Resolver caminhos com `Path.resolve()` e validar `is_relative_to(project_root)` em `io_utils.py` antes de qualquer leitura ou escrita. |
| Corrupção de `state.json` por edição externa ou falha de energia durante gravação | alto | médio | Escrita atômica com `mkstemp` + `os.replace` e detecção limpa de `JSONDecodeError` sugerindo `gameforge rollback <id>` com o último snapshot válido. |
| Excesso de arquivos carregados no manifesto de contexto estourando o limite de ≤ 4 `.md` na Fase 5 | médio | médio | Regra explícita por fase em `context.py` priorizando `context-digest.md` (ou `gdd.md` se ausente), `game-brief.md`, `state.json` (metadados) e spec da feature ativa, testada em `test_context_manifest.py`. |
| Execução em Python < 3.10 no PC de um usuário final | médio | baixo | Verificação explícita `sys.version_info < (3, 10)` no entrypoint com saída amigável código `3` e `requires-python = ">=3.10"` no `pyproject.toml`. |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes unitários e de integração (`python3 -m unittest discover -s tests`) passando com 100% de sucesso
- [ ] Todos os 10 cenários Gherkin de `_reversa_forward/001-cli-state-engine/requirements.md#7` cobertos por testes automatizados
- [ ] `cross-check.md` (se executado) sem CRITICAL nem HIGH
- [ ] `regression-watch.md` e `legacy-impact.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
