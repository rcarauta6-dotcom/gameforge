# Investigation: `cli-state-engine`

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`
> Referências: `_reversa_sdd/prd.md`, `_reversa_sdd/sdd/cli-state-engine.md`, `_reversa_forward/001-cli-state-engine/requirements.md`

## 1. Diagnóstico do ambiente local

- **Runtime verificado:** Python `3.14.4` instalado em `/usr/bin/python3` (atende com folga o requisito Python `3.10+`).
- **Executor de testes verificado:** `pytest` não instalado no ambiente base; `unittest` nativo do Python está disponível sem necessidade de acesso à rede ou instalação externa.
- **Estado do repositório:** repositório greenfield contendo apenas a instalação do Reversa (`.agents/`, `.reversa/`, `AGENTS.md`, `GEMINI.md`, `_reversa_sdd/`, `_reversa_forward/`).

## 2. Alternativas avaliadas

### 2.1 Framework de CLI: `argparse` (stdlib) vs. `click` / `typer`
- **Escolhida:** `argparse` da biblioteca padrão.
- **Motivo:** Zero dependências de terceiros, startup instantâneo (< 40ms, bem abaixo do limite `< 200ms`), funcionamento imediato via `python3 -m gameforge` sem exigir `pip install` prévio em ambiente offline/sandbox e controle total sobre formatação de erros em português amigável para iniciantes.
- **Trade-off:** Código de definição de subparsers um pouco mais verboso que `typer`, facilmente isolado em `src/gameforge/cli.py`.

### 2.2 Formato de estado e checkpoints: JSON + snapshots individuais vs. SQLite
- **Escolhida:** `.gameforge/state.json` + arquivos individuais `.gameforge/checkpoints/<id>.json`.
- **Motivo:** Assistentes de IA (Gemini CLI, Antigravity, Claude Code) conseguem ler e inspecionar arquivos JSON/Markdown diretamente sem precisar de cliente SQL; além disso, backups e diffs são versionáveis em Git e transparentes para o usuário.
- **Trade-off:** Rotação dos últimos 50 checkpoints regulares precisa listar e ordenar o diretório de snapshots (custo irrisório para ~50 arquivos pequenos: < 5ms).

### 2.3 Proteção contra corrupção em gravação
- **Padrão adotado:** `tempfile.mkstemp(dir=target.parent)` → gravação UTF-8 sem BOM (`newline="\n"`) → `flush()` + `os.fsync()` → `os.replace(tmp, target)`. Em caso de exceção (ex.: `PermissionError` ou disco cheio), o bloco `except` remove o arquivo temporário residual antes de propagar `GameForgeIOError` (código de saída `2`).

### 2.4 Estratégia do manifesto mínimo de contexto (`RF-04`, `RN-04`)
- Para cada fase das 7 fases oficiais (`ideation`, `design`, `prototype`, `art_audio`, `implementation`, `qa`, `release`, `completed`), existe um mapeamento explícito dos documentos `.md` essenciais:
  - `ideation`: nenhum documento obrigatório prévio (inclui `docs/game/game-brief.md` se já existir).
  - `design`: `docs/game/game-brief.md` (+ `docs/game/gdd.md` se já existir).
  - `prototype`: `docs/game/game-brief.md`, `docs/game/gdd.md`, `docs/game/tech-stack.md` (se existir).
  - `art_audio`: `docs/game/game-brief.md`, `docs/game/gdd.md`, `docs/game/art-audio-plan.md` (se existir).
  - `implementation` (Fase 5 — crítico para economia de tokens): prioriza `docs/game/context-digest.md` (fallback para `docs/game/gdd.md`), `docs/game/game-brief.md`, `docs/features/backlog.md` e `docs/features/<active_feature>.md` (total estrito ≤ 4 arquivos `.md` essenciais por feature ativa, omitindo specs de features não relacionadas).
  - `qa`: `docs/game/context-digest.md` (ou `gdd.md`), `docs/features/backlog.md`, `docs/qa/qa-report.md`.
  - `release` / `completed`: `docs/game/game-brief.md`, `docs/qa/qa-report.md`, `docs/game/release-checklist.md`.
- Arquivos esperados que tenham sido apagados do disco após registrados em `state.artifacts` são reportados com status `"MISSING"` e fase de origem que os regenera (`EC-03`).

## 3. Estrutura modular preparada para os próximos módulos

```text
pyproject.toml
src/
  gameforge/
    __init__.py          # versão do pacote
    __main__.py          # entrypoint python3 -m gameforge
    errors.py            # hierarquia de exceções + exit codes (0, 1, 2, 3)
    io_utils.py          # atomic_write_text, atomic_write_json, safe_resolve_relative
    state.py             # constantes de fases, ProjectState, init_project, load/save state
    checkpoints.py       # CheckpointSnapshot, save_checkpoint, list_checkpoints, rotate, rollback
    context.py           # build_context_manifest (regra ≤ 4 .md, MISSING, tokens)
    cli.py               # parser de comandos, formatação humana PT-BR e modo --json
tests/
  __init__.py
  test_io_utils.py
  test_state_and_init.py
  test_checkpoints_and_rollback.py
  test_context_manifest.py
  test_cli_end_to_end.py
```

Os futuros módulos (`002-artifact-templates-validator`, `003-studio-agents-registry`, `004-engine-adapter-advisor`, `005-pipeline-orchestrator`) se conectarão diretamente via submódulos irmãos dentro de `src/gameforge/` e novos subparsers em `cli.py`, consumindo `state.py`, `io_utils.py` e `checkpoints.py` sem quebra de contrato.
