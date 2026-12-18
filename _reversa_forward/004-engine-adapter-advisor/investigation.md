# Investigation: `engine-adapter-advisor`

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`

## 1. Perfis 2D de referência + modo `custom`

| Perfil | Display Name | Binários esperados | Exportação | Comandos padrão (`verify` / `run` / `test` / `build`) |
|--------|--------------|--------------------|------------|-------------------------------------------------------|
| `web-html5` | Web 2D (HTML5 / Phaser + Desktop Electron/Tauri) | `node`, `npm` | `web`, `windows`, `linux`, `macos` | `node --version && npm --version` / `npm run dev` / `npm test` / `npm run build && npm run package:desktop` |
| `pygame` | Python 2D (Pygame) | `python3` | `windows`, `linux`, `macos` | `python3 -c "import pygame; print(pygame.__version__)"` / `python3 main.py` / `python3 -m unittest discover -s tests` / `pyinstaller --onefile --windowed main.py` |
| `godot4-2d` | Godot 4 (2D) | `godot` | `web`, `windows`, `linux`, `macos`, `android` | `godot --version` / `godot --path .` / `godot --headless --quit --path .` / `godot --headless --export-release "Desktop" build/game` |
| `custom` | Engine 2D Customizada (Agnóstica) | definidos pelo usuário | definidos no `tech-stack.md` | exigidos explicitamente via flags `--verify-cmd`, `--run-cmd`, `--test-cmd`, `--build-cmd` |

## 2. Estratégia de recomendação (`engine recommend`)

- Pontua cada perfil de referência considerando:
  - Ferramentas já detectadas disponíveis no `env check` (+40 pts quando 100% disponíveis, +15 parcial);
  - Facilidade de setup (`baixa` = +20 pts, `media` = +10 pts);
  - Aderência ao `--genre` informado pelo usuário/GDD (+25 pts se gênero casa com `recommended_genres`).
- Retorna lista ordenada com explicação curta em português simples para o *Technical Director* apresentar ao usuário.
