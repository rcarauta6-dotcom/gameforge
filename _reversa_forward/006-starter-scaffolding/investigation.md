# Investigation: `starter-scaffolding`

> Identificador: `006-starter-scaffolding`
> Data: `2026-12-17`

## Arquivos gerados por perfil

### 1. `web-html5` (6 arquivos)
- `package.json`: metadados + scripts `dev`, `test` (`node --test`), `build` (copia para `dist/`) e `package:desktop` (Electron/Tauri).
- `index.html`: página limpa com `<canvas>` 800x450, instruções de controle em português e carregamento de `src/main.js`.
- `src/game_logic.mjs`: módulo ES puro com estado do jogador 2D, movimento, limites de tela e coleta de item/pontuação.
- `src/main.js`: loop `requestAnimationFrame` no Canvas 2D consumindo `src/game_logic.mjs`.
- `electron/main.cjs`: janela desktop Electron apontando para `dist/index.html` (ou `index.html`).
- `tests/game_logic.test.mjs`: testes unitários nativos (`node:test` + `node:assert/strict`) sem dependências npm.

### 2. `pygame` (4 arquivos)
- `game_core.py`: lógica pura 2D (posição, movimento, limites, pontuação) sem dependência gráfica.
- `main.py`: loop Pygame 60 FPS com placeholder art e mensagem amigável se `pygame` ainda não estiver instalado.
- `requirements.txt`: `pygame-ce` e `pyinstaller`.
- `tests/test_game_core.py`: testes `unittest` validando movimento, limites e coleta de pontos via `gameforge test`.

### 3. `godot4-2d` (4 arquivos)
- `project.godot`: configuração mínima Godot 4 (`config_version=5`, `run/main_scene="res://scenes/Main.tscn"`).
- `scenes/Main.tscn`: cena 2D inicial com `Node2D` raiz e `CharacterBody2D` Player anexado a `scripts/player.gd`.
- `scripts/player.gd`: script GDScript 4 com movimentação 2D e comentários em português simples.
- `tests/test_smoke.gd`: SceneTree smoke test executável via `godot --headless --quit`.
