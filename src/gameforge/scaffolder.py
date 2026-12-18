"""Gerador de projetos starter jogáveis e testáveis (`web-html5`, `pygame`, `godot4-2d`, `gamemaker`, `unity`, `unreal-5.9`)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from gameforge.checkpoints import save_checkpoint
from gameforge.errors import (
    EngineNotConfiguredError,
    ScaffoldConflictError,
    UnknownEngineProfileError,
)
from gameforge.io_utils import atomic_write_text, safe_resolve_relative
from gameforge.state import load_state

SUPPORTED_SCAFFOLD_PROFILES: tuple[str, ...] = ("web-html5", "pygame", "godot4-2d", "gamemaker", "unity", "unreal-5.9")


def _pascal_identifier(name: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", name.strip()) if p]
    if not parts:
        return "GameForgeProject"
    joined = "".join(p[:1].upper() + p[1:] for p in parts)
    return f"GF{joined}" if joined[0].isdigit() else joined


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", name.strip().lower()).strip("-")
    return slug or "gameforge-game"


def _build_web_html5_files(project_name: str) -> dict[str, str]:
    pkg_name = _slugify(project_name)
    package_json = json.dumps(
        {
            "name": pkg_name,
            "version": "0.1.0",
            "private": True,
            "description": f"Protótipo 2D de {project_name} gerado pelo GameForge",
            "main": "electron/main.cjs",
            "scripts": {
                "dev": "python3 -m http.server 8080",
                "test": "node --test",
                "build": "node -e \"const fs=require('fs'); fs.mkdirSync('dist',{recursive:true}); fs.cpSync('index.html','dist/index.html'); fs.cpSync('src','dist/src',{recursive:true}); console.log('Build Web gerada em dist/');\"",
                "package:desktop": "echo \"Configure electron-builder ou @tauri-apps/cli para empacotar dist/ em executavel desktop.\"",
            },
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    index_html = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{project_name} — Protótipo GameForge</title>
  <style>
    body {{ margin: 0; background: #141824; color: #f3f6ff; font-family: sans-serif; display: grid; place-items: center; min-height: 100vh; }}
    canvas {{ background: #1e2638; border: 2px solid #4c6ef5; border-radius: 8px; }}
    p {{ text-align: center; opacity: 0.85; }}
  </style>
</head>
<body>
  <main>
    <canvas id="game" width="800" height="450"></canvas>
    <p><strong>{project_name}</strong> — Use as setas ou WASD para mover e coletar estrelas.</p>
  </main>
  <script type="module" src="./src/main.js"></script>
</body>
</html>
"""

    game_logic_mjs = """// Lógica pura 2D (desacoplada do Canvas para facilitar testes e economizar tokens)
export const WORLD_WIDTH = 800;
export const WORLD_HEIGHT = 450;

export function createInitialState() {
  return {
    player: { x: 100, y: 200, size: 28, speed: 240 },
    target: { x: 420, y: 200, size: 20 },
    score: 0,
  };
}

export function stepGame(state, input, dtSeconds) {
  const dx = (input.right ? 1 : 0) - (input.left ? 1 : 0);
  const dy = (input.down ? 1 : 0) - (input.up ? 1 : 0);
  const p = state.player;
  p.x = Math.max(0, Math.min(WORLD_WIDTH - p.size, p.x + dx * p.speed * dtSeconds));
  p.y = Math.max(0, Math.min(WORLD_HEIGHT - p.size, p.y + dy * p.speed * dtSeconds));

  const t = state.target;
  const hit =
    p.x < t.x + t.size &&
    p.x + p.size > t.x &&
    p.y < t.y + t.size &&
    p.y + p.size > t.y;

  if (hit) {
    state.score += 1;
    t.x = (t.x + 173) % (WORLD_WIDTH - t.size);
    t.y = (t.y + 119) % (WORLD_HEIGHT - t.size);
  }
  return state;
}
"""

    main_js = """import { WORLD_HEIGHT, WORLD_WIDTH, createInitialState, stepGame } from "./game_logic.mjs";

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const state = createInitialState();
const input = { left: false, right: false, up: false, down: false };

const keyMap = {
  ArrowLeft: "left", KeyA: "left",
  ArrowRight: "right", KeyD: "right",
  ArrowUp: "up", KeyW: "up",
  ArrowDown: "down", KeyS: "down",
};

window.addEventListener("keydown", (e) => { if (keyMap[e.code]) input[keyMap[e.code]] = true; });
window.addEventListener("keyup", (e) => { if (keyMap[e.code]) input[keyMap[e.code]] = false; });

let lastTs = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - lastTs) / 1000);
  lastTs = now;
  stepGame(state, input, dt);

  ctx.clearRect(0, 0, WORLD_WIDTH, WORLD_HEIGHT);
  ctx.fillStyle = "#ffd43b";
  ctx.fillRect(state.target.x, state.target.y, state.target.size, state.target.size);
  ctx.fillStyle = "#4dabf7";
  ctx.fillRect(state.player.x, state.player.y, state.player.size, state.player.size);
  ctx.fillStyle = "#ffffff";
  ctx.font = "18px sans-serif";
  ctx.fillText(`Pontos: ${state.score}`, 16, 30);

  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
"""

    electron_main = f"""// Entrypoint desktop Electron para {project_name} (compatível com package:desktop)
const path = require("path");
const fs = require("fs");
const {{ app, BrowserWindow }} = require("electron");

function createWindow() {{
  const win = new BrowserWindow({{
    width: 840,
    height: 520,
    title: "{project_name}",
    webPreferences: {{ contextIsolation: true }},
  }});
  const distIndex = path.join(__dirname, "..", "dist", "index.html");
  const entry = fs.existsSync(distIndex) ? distIndex : path.join(__dirname, "..", "index.html");
  win.loadFile(entry);
}}

app.whenReady().then(createWindow);
app.on("window-all-closed", () => {{ if (process.platform !== "darwin") app.quit(); }});
"""

    test_mjs = """import test from "node:test";
import assert from "node:assert/strict";
import { WORLD_WIDTH, createInitialState, stepGame } from "../src/game_logic.mjs";

test("jogador se move dentro dos limites e pontua ao encostar no alvo", () => {
  const state = createInitialState();
  stepGame(state, { right: true }, 0.5);
  assert.ok(state.player.x > 100);
  assert.ok(state.player.x <= WORLD_WIDTH - state.player.size);

  state.player.x = state.target.x;
  state.player.y = state.target.y;
  stepGame(state, {}, 0.016);
  assert.equal(state.score, 1);
});
"""

    return {
        "package.json": package_json,
        "index.html": index_html,
        "src/game_logic.mjs": game_logic_mjs,
        "src/main.js": main_js,
        "electron/main.cjs": electron_main,
        "tests/game_logic.test.mjs": test_mjs,
    }


def _build_pygame_files(project_name: str) -> dict[str, str]:
    game_core = f'''"""Lógica pura 2D de {project_name} (testável sem abrir janela gráfica)."""

from __future__ import annotations

from dataclasses import dataclass

WORLD_WIDTH = 800
WORLD_HEIGHT = 450


@dataclass
class GameState:
    player_x: float = 100.0
    player_y: float = 200.0
    player_size: int = 28
    speed: float = 240.0
    target_x: float = 420.0
    target_y: float = 200.0
    target_size: int = 20
    score: int = 0


def step_game(state: GameState, dx: int, dy: int, dt: float) -> GameState:
    state.player_x = max(0.0, min(WORLD_WIDTH - state.player_size, state.player_x + dx * state.speed * dt))
    state.player_y = max(0.0, min(WORLD_HEIGHT - state.player_size, state.player_y + dy * state.speed * dt))

    hit = (
        state.player_x < state.target_x + state.target_size
        and state.player_x + state.player_size > state.target_x
        and state.player_y < state.target_y + state.target_size
        and state.player_y + state.player_size > state.target_y
    )
    if hit:
        state.score += 1
        state.target_x = float((int(state.target_x) + 173) % (WORLD_WIDTH - state.target_size))
        state.target_y = float((int(state.target_y) + 119) % (WORLD_HEIGHT - state.target_size))
    return state
'''

    main_py = f'''"""Loop principal Pygame 2D de {project_name} (gerado pelo GameForge)."""

from __future__ import annotations

import sys

from game_core import WORLD_HEIGHT, WORLD_WIDTH, GameState, step_game


def main() -> int:
    try:
        import pygame
    except ImportError:
        print("Pygame não está instalado ainda. Rode: python3 -m pip install -r requirements.txt")
        return 1

    pygame.init()
    screen = pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT))
    pygame.display.set_caption("{project_name} — Protótipo GameForge")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 28)
    state = GameState()

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(keys[pygame.K_UP] or keys[pygame.K_w])
        step_game(state, dx, dy, dt)

        screen.fill((20, 24, 36))
        pygame.draw.rect(screen, (255, 212, 59), (state.target_x, state.target_y, state.target_size, state.target_size))
        pygame.draw.rect(screen, (77, 171, 247), (state.player_x, state.player_y, state.player_size, state.player_size))
        label = font.render(f"Pontos: {{state.score}}", True, (255, 255, 255))
        screen.blit(label, (16, 16))
        pygame.display.flip()

    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

    requirements_txt = "pygame-ce>=2.5.0\npyinstaller>=6.0.0\n"

    test_core = '''"""Testes unitários do protótipo inicial gerados pelo GameForge."""

from __future__ import annotations

import unittest

from game_core import WORLD_WIDTH, GameState, step_game


class TestStarterGameCore(unittest.TestCase):
    def test_player_moves_and_stays_inside_world_bounds(self) -> None:
        state = GameState()
        step_game(state, dx=1, dy=0, dt=0.5)
        self.assertGreater(state.player_x, 100.0)
        step_game(state, dx=1, dy=0, dt=10.0)
        self.assertEqual(state.player_x, WORLD_WIDTH - state.player_size)

    def test_collecting_target_increments_score(self) -> None:
        state = GameState()
        state.player_x = state.target_x
        state.player_y = state.target_y
        step_game(state, dx=0, dy=0, dt=0.016)
        self.assertEqual(state.score, 1)


if __name__ == "__main__":
    unittest.main()
'''

    return {
        "game_core.py": game_core,
        "main.py": main_py,
        "requirements.txt": requirements_txt,
        "tests/test_game_core.py": test_core,
    }


def _build_godot4_files(project_name: str) -> dict[str, str]:
    project_godot = f"""; Configuração Godot 4 gerada pelo GameForge
config_version=5

[application]
config/name="{project_name}"
run/main_scene="res://scenes/Main.tscn"
config/features=PackedStringArray("4.2")

[display]
window/size/viewport_width=800
window/size/viewport_height=450
"""

    main_tscn = """[gd_scene load_steps=3 format=3]

[ext_resource type="Script" path="res://scripts/player.gd" id="1_player"]

[sub_resource type="RectangleShape2D" id="RectangleShape2D_player"]
size = Vector2(32, 32)

[node name="Main" type="Node2D"]

[node name="Player" type="CharacterBody2D" parent="."]
position = Vector2(120, 220)
script = ExtResource("1_player")

[node name="CollisionShape2D" type="CollisionShape2D" parent="Player"]
shape = SubResource("RectangleShape2D_player")

[node name="Visual" type="ColorRect" parent="Player"]
offset_left = -16.0
offset_top = -16.0
offset_right = 16.0
offset_bottom = 16.0
color = Color(0.3, 0.67, 0.97, 1)
"""

    player_gd = """extends CharacterBody2D

# Protótipo inicial 2D gerado pelo GameForge
@export var speed: float = 240.0

func _physics_process(_delta: float) -> void:
\tvar direction := Vector2(
\t\tInput.get_axis("ui_left", "ui_right"),
\t\tInput.get_axis("ui_up", "ui_down")
\t).normalized()
\tvelocity = direction * speed
\tmove_and_slide()
"""

    smoke_gd = """extends SceneTree

# Smoke test headless: executa com `godot --headless --quit --script res://tests/test_smoke.gd`
func _initialize() -> void:
\tprint("GameForge Godot 4 smoke test OK")
\tquit(0)
"""

    return {
        "project.godot": project_godot,
        "scenes/Main.tscn": main_tscn,
        "scripts/player.gd": player_gd,
        "tests/test_smoke.gd": smoke_gd,
    }


def _build_gamemaker_files(project_name: str) -> dict[str, str]:
    gm_name = _pascal_identifier(project_name)
    yyp = json.dumps(
        {
            "$GMProject": "v1",
            "%Name": gm_name,
            "AudioGroups": [
                {
                    "$GMAudioGroup": "",
                    "%Name": "audiogroup_default",
                    "name": "audiogroup_default",
                    "resourceType": "GMAudioGroup",
                    "resourceVersion": "2.0",
                    "targets": -1,
                }
            ],
            "Configs": {"children": [], "name": "Default"},
            "defaultScriptType": 1,
            "Folders": [
                {
                    "$GMFolder": "",
                    "%Name": "Objects",
                    "folderPath": "folders/Objects.yy",
                    "name": "Objects",
                    "resourceType": "GMFolder",
                    "resourceVersion": "2.0",
                },
                {
                    "$GMFolder": "",
                    "%Name": "Rooms",
                    "folderPath": "folders/Rooms.yy",
                    "name": "Rooms",
                    "resourceType": "GMFolder",
                    "resourceVersion": "2.0",
                },
                {
                    "$GMFolder": "",
                    "%Name": "Scripts",
                    "folderPath": "folders/Scripts.yy",
                    "name": "Scripts",
                    "resourceType": "GMFolder",
                    "resourceVersion": "2.0",
                },
            ],
            "IncludedFiles": [],
            "isEcma": False,
            "LibraryEmitters": [],
            "MetaData": {"IDEVersion": "2024.11.0.179"},
            "name": gm_name,
            "resources": [
                {"id": {"name": "obj_player", "path": "objects/obj_player/obj_player.yy"}},
                {"id": {"name": "rm_main", "path": "rooms/rm_main/rm_main.yy"}},
                {"id": {"name": "scr_game_logic", "path": "scripts/scr_game_logic/scr_game_logic.yy"}},
            ],
            "resourceType": "GMProject",
            "resourceVersion": "2.0",
            "RoomOrderNodes": [{"roomId": {"name": "rm_main", "path": "rooms/rm_main/rm_main.yy"}}],
            "templateType": "game",
            "TextureGroups": [
                {
                    "$GMTextureGroup": "",
                    "%Name": "Default",
                    "autocrop": True,
                    "border": 2,
                    "compressFormat": "bz2",
                    "directory": "",
                    "groupParent": None,
                    "isScaled": True,
                    "loadType": "default",
                    "mipsToGenerate": 0,
                    "name": "Default",
                    "resourceType": "GMTextureGroup",
                    "resourceVersion": "2.0",
                    "targets": -1,
                }
            ],
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    obj_player_yy = json.dumps(
        {
            "$GMObject": "",
            "%Name": "obj_player",
            "eventList": [
                {
                    "$GMEvent": "v1",
                    "%Name": "",
                    "collisionObjectId": None,
                    "eventNum": 0,
                    "eventType": 0,
                    "isDnD": False,
                    "name": "",
                    "resourceType": "GMEvent",
                    "resourceVersion": "2.0",
                },
                {
                    "$GMEvent": "v1",
                    "%Name": "",
                    "collisionObjectId": None,
                    "eventNum": 0,
                    "eventType": 3,
                    "isDnD": False,
                    "name": "",
                    "resourceType": "GMEvent",
                    "resourceVersion": "2.0",
                },
                {
                    "$GMEvent": "v1",
                    "%Name": "",
                    "collisionObjectId": None,
                    "eventNum": 0,
                    "eventType": 8,
                    "isDnD": False,
                    "name": "",
                    "resourceType": "GMEvent",
                    "resourceVersion": "2.0",
                },
            ],
            "managed": True,
            "name": "obj_player",
            "parent": {"name": "Objects", "path": "folders/Objects.yy"},
            "persistent": False,
            "physicsObject": False,
            "resourceType": "GMObject",
            "resourceVersion": "2.0",
            "solid": False,
            "spriteId": None,
            "visible": True,
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    create_gml = f"""/// @description Inicializacao do jogador ({project_name} — GameForge Starter)
move_speed = 4;
player_size = 28;
score_points = 0;
scr_game_logic_init();
"""

    step_gml = """/// @description Movimento 2D com setas ou WASD (GameForge Starter)
var _dx = (keyboard_check(vk_right) || keyboard_check(ord("D"))) - (keyboard_check(vk_left) || keyboard_check(ord("A")));
var _dy = (keyboard_check(vk_down) || keyboard_check(ord("S"))) - (keyboard_check(vk_up) || keyboard_check(ord("W")));
scr_move_player(_dx, _dy, move_speed);
"""

    draw_gml = """/// @description Placeholder visual para o prototipo inicial
draw_set_color(c_aqua);
draw_rectangle(x - player_size * 0.5, y - player_size * 0.5, x + player_size * 0.5, y + player_size * 0.5, false);
draw_set_color(c_white);
draw_text(16, 16, "Pontos: " + string(score_points));
"""

    scr_yy = json.dumps(
        {
            "$GMScript": "v1",
            "%Name": "scr_game_logic",
            "isCompatibility": False,
            "isDnD": False,
            "name": "scr_game_logic",
            "parent": {"name": "Scripts", "path": "folders/Scripts.yy"},
            "resourceType": "GMScript",
            "resourceVersion": "2.0",
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    scr_gml = f"""/// @description Funcoes base de logica 2D para {project_name} (GameForge Starter)

function scr_game_logic_init() {{
    global.game_title = "{project_name}";
}}

function scr_move_player(_dx, _dy, _spd) {{
    var _len = point_distance(0, 0, _dx, _dy);
    if (_len > 0) {{
        _dx /= _len;
        _dy /= _len;
    }}
    x = clamp(x + _dx * _spd, 16, room_width - 16);
    y = clamp(y + _dy * _spd, 16, room_height - 16);
}}
"""

    rm_main_yy = json.dumps(
        {
            "$GMRoom": "v1",
            "%Name": "rm_main",
            "layers": [
                {
                    "$GMRInstanceLayer": "",
                    "%Name": "Instances",
                    "depth": 0,
                    "instances": [
                        {
                            "$GMRInstance": "v1",
                            "%Name": "inst_player_main",
                            "colour": 4294967295,
                            "name": "inst_player_main",
                            "objectId": {"name": "obj_player", "path": "objects/obj_player/obj_player.yy"},
                            "resourceType": "GMRInstance",
                            "resourceVersion": "2.0",
                            "rotation": 0.0,
                            "scaleX": 1.0,
                            "scaleY": 1.0,
                            "x": 160.0,
                            "y": 225.0,
                        }
                    ],
                    "name": "Instances",
                    "resourceType": "GMRInstanceLayer",
                    "resourceVersion": "2.0",
                    "visible": True,
                },
                {
                    "$GMRBackgroundLayer": "",
                    "%Name": "Background",
                    "colour": 4280555540,
                    "depth": 100,
                    "name": "Background",
                    "resourceType": "GMRBackgroundLayer",
                    "resourceVersion": "2.0",
                    "visible": True,
                },
            ],
            "name": "rm_main",
            "parent": {"name": "Rooms", "path": "folders/Rooms.yy"},
            "resourceType": "GMRoom",
            "resourceVersion": "2.0",
            "roomSettings": {"Height": 450, "Width": 800, "persistent": False},
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    test_gm_py = f'''"""Testes estruturais do projeto GameMaker gerados pelo GameForge."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


class TestGameMakerProjectStructure(unittest.TestCase):
    def test_yyp_is_valid_and_all_registered_resources_exist(self) -> None:
        root = Path(__file__).resolve().parents[1]
        yyp_path = root / "{gm_name}.yyp"
        self.assertTrue(yyp_path.is_file(), "Arquivo .yyp ausente")
        data = json.loads(yyp_path.read_text(encoding="utf-8"))
        self.assertEqual(data.get("resourceType"), "GMProject")
        resources = data.get("resources", [])
        self.assertGreaterEqual(len(resources), 3)
        for entry in resources:
            rel = entry["id"]["path"]
            self.assertTrue((root / rel).is_file(), f"Recurso registrado ausente: {{rel}}")

    def test_player_gml_events_and_logic_script_are_non_empty(self) -> None:
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "objects/obj_player/Create_0.gml",
            "objects/obj_player/Step_0.gml",
            "objects/obj_player/Draw_0.gml",
            "scripts/scr_game_logic/scr_game_logic.gml",
        ):
            text = (root / rel).read_text(encoding="utf-8").strip()
            self.assertTrue(text, f"Script GML vazio: {{rel}}")


if __name__ == "__main__":
    unittest.main()
'''

    setup_md = f"""# Setup GameMaker + GameForge MCP: {project_name}

## 1. Abrir no GameMaker
1. Abra o **GameMaker** e selecione **Open** apontando para `{gm_name}.yyp`.
2. Pressione **F5 (Run)** para testar `rm_main` com o objeto `obj_player` (movimento WASD/Setas + placeholder visual).

## 2. Ativar o Servidor MCP do GameForge
```bash
gameforge mcp init --engine gamemaker
```
Conecte seu assistente de IA (Antigravity, Claude Code, Cursor ou Gemini CLI) usando `.gameforge/mcp/mcp-config.json`.
O servidor MCP permite inspecionar o `.yyp`, criar scripts GML (`gamemaker_create_script`) e objetos (`gamemaker_create_object`) mantendo `docs/GAME_INDEX.md` atualizado.

## 3. Documentação Viva Anti-Amnésia
- Sempre comece novas sessões lendo `docs/GAME_INDEX.md` ou rodando `gameforge resume`.
- Crie MDs dedicados para cada mecânica, inimigo e cenário (`gameforge hub create`).
"""

    return {
        f"{gm_name}.yyp": yyp,
        "objects/obj_player/obj_player.yy": obj_player_yy,
        "objects/obj_player/Create_0.gml": create_gml,
        "objects/obj_player/Step_0.gml": step_gml,
        "objects/obj_player/Draw_0.gml": draw_gml,
        "scripts/scr_game_logic/scr_game_logic.yy": scr_yy,
        "scripts/scr_game_logic/scr_game_logic.gml": scr_gml,
        "rooms/rm_main/rm_main.yy": rm_main_yy,
        "tests/test_gamemaker_project.py": test_gm_py,
        "docs/game/gamemaker-mcp-setup.md": setup_md,
    }


def _build_unity_files(project_name: str) -> dict[str, str]:
    module_name = _pascal_identifier(project_name)
    project_version = "m_EditorVersion: 6000.0.23f1\nm_EditorVersionWithRevision: 6000.0.23f1 (gameforge)\n"
    manifest_json = json.dumps(
        {
            "dependencies": {
                "com.unity.test-framework": "1.4.5",
                "com.unity.ugui": "2.0.0",
            }
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    runtime_asmdef = json.dumps(
        {
            "name": f"GameForge.{module_name}",
            "rootNamespace": f"GameForge.{module_name}",
            "references": [],
            "includePlatforms": [],
            "excludePlatforms": [],
            "allowUnsafeCode": False,
            "overrideReferences": False,
            "autoReferenced": True,
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    tests_asmdef = json.dumps(
        {
            "name": f"GameForge.{module_name}.Tests",
            "rootNamespace": f"GameForge.{module_name}.Tests",
            "references": [f"GameForge.{module_name}", "UnityEngine.TestRunner", "UnityEditor.TestRunner"],
            "includePlatforms": ["Editor"],
            "excludePlatforms": [],
            "allowUnsafeCode": False,
            "overrideReferences": True,
            "precompiledReferences": ["nunit.framework.dll"],
            "autoReferenced": False,
            "defineConstraints": ["UNITY_INCLUDE_TESTS"],
            "optionalUnityReferences": ["TestAssemblies"],
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    main_unity_scene = """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!29 &1
OcclusionCullingSettings:
  m_ObjectHideFlags: 0
--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
--- !u!1 &100001
GameObject:
  m_ObjectHideFlags: 0
  m_Name: Main Camera
  m_TagString: MainCamera
  m_IsActive: 1
--- !u!1 &100002
GameObject:
  m_ObjectHideFlags: 0
  m_Name: Player
  m_TagString: Player
  m_IsActive: 1
"""

    player_cs = f"""using UnityEngine;

namespace GameForge.{module_name}
{{
    /// <summary>
    /// Starter de movimento gerado pelo GameForge para {project_name}.
    /// Documente regras, ajustes e pendências em docs/mechanics/andar.md.
    /// </summary>
    public class PlayerController : MonoBehaviour
    {{
        [SerializeField] private float moveSpeed = 6.0f;

        public Vector3 ComputeDisplacement(float horizontal, float vertical, float deltaTime)
        {{
            Vector3 direction = new Vector3(horizontal, 0f, vertical);
            if (direction.sqrMagnitude > 1f)
            {{
                direction.Normalize();
            }}
            return direction * moveSpeed * deltaTime;
        }}

        private void Update()
        {{
            float h = Input.GetAxisRaw("Horizontal");
            float v = Input.GetAxisRaw("Vertical");
            transform.position += ComputeDisplacement(h, v, Time.deltaTime);
        }}
    }}
}}
"""

    build_cs = f"""#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace GameForge.McpBridge
{{
    /// <summary>
    /// Pipeline de build CLI para `gameforge build` (`-executeMethod GameForgeBuild.BuildAll`).
    /// </summary>
    public static class GameForgeBuild
    {{
        [MenuItem("GameForge/Build/Build All")]
        public static void BuildAll()
        {{
            string[] scenes = EditorBuildSettings.scenes
                .Where(s => s.enabled)
                .Select(s => s.path)
                .ToArray();
            if (scenes.Length == 0 && File.Exists("Assets/Scenes/Main.unity"))
            {{
                scenes = new[] {{ "Assets/Scenes/Main.unity" }};
            }}

            string outDir = Path.Combine("Build", EditorUserBuildSettings.activeBuildTarget.ToString());
            Directory.CreateDirectory(outDir);
            string ext = EditorUserBuildSettings.activeBuildTarget == BuildTarget.StandaloneWindows64 ? ".exe" : "";
            string locationPath = Path.Combine(outDir, "{module_name}" + ext);

            var options = new BuildPlayerOptions
            {{
                scenes = scenes,
                locationPathName = locationPath,
                target = EditorUserBuildSettings.activeBuildTarget,
                options = BuildOptions.None,
            }};

            var report = BuildPipeline.BuildPlayer(options);
            Debug.Log($"[GameForgeBuild] Resultado: {{report.summary.result}} -> {{locationPath}}");
        }}
    }}
}}
#endif
"""

    bridge_cs = """#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace GameForge.McpBridge
{
    /// <summary>
    /// Ponte de Editor Unity para o servidor MCP do GameForge (`gameforge mcp serve --engine unity`).
    /// Consome comandos JSON em `.gameforge/mcp/unity-bridge/inbox/` e grava respostas em `outbox/`.
    /// Ações suportadas: `refresh_assets`, `save_scenes`, `list_scenes`, `run_build`.
    /// </summary>
    [InitializeOnLoad]
    public static class GameForgeMcpBridge
    {
        private static readonly string BridgeRoot = Path.Combine(Directory.GetCurrentDirectory(), ".gameforge", "mcp", "unity-bridge");
        private static readonly string InboxDir = Path.Combine(BridgeRoot, "inbox");
        private static readonly string OutboxDir = Path.Combine(BridgeRoot, "outbox");

        static GameForgeMcpBridge()
        {
            EditorApplication.update += PollInbox;
        }

        [MenuItem("GameForge/MCP/Processar Fila Agora")]
        public static void PollInbox()
        {
            if (!Directory.Exists(InboxDir)) return;
            Directory.CreateDirectory(OutboxDir);

            foreach (string file in Directory.GetFiles(InboxDir, "*.json"))
            {
                string id = Path.GetFileNameWithoutExtension(file);
                try
                {
                    string raw = File.ReadAllText(file);
                    string status = "executed";
                    string detail = "";

                    if (raw.Contains("\"refresh_assets\""))
                    {
                        AssetDatabase.Refresh();
                        detail = "AssetDatabase.Refresh executado";
                    }
                    else if (raw.Contains("\"save_scenes\""))
                    {
                        EditorSceneManager.SaveOpenScenes();
                        detail = "Cenas abertas salvas";
                    }
                    else if (raw.Contains("\"list_scenes\""))
                    {
                        string[] scenePaths = AssetDatabase.FindAssets("t:Scene")
                            .Select(AssetDatabase.GUIDToAssetPath)
                            .ToArray();
                        detail = string.Join(", ", scenePaths);
                    }
                    else if (raw.Contains("\"run_build\""))
                    {
                        GameForgeBuild.BuildAll();
                        detail = "GameForgeBuild.BuildAll executado";
                    }
                    else
                    {
                        status = "unsupported_action";
                        detail = "Acao nao reconhecida pela ponte Unity (use refresh_assets, save_scenes, list_scenes ou run_build)";
                    }

                    string safeDetail = detail.Replace("\\"", "'");
                    string result = $"{{\\"command_id\\": \\"{id}\\", \\"status\\": \\"{status}\\", \\"editor\\": \\"unity\\", \\"detail\\": \\"{safeDetail}\\"}}";
                    File.WriteAllText(Path.Combine(OutboxDir, $"{id}.json"), result);
                    File.Delete(file);
                }
                catch (Exception ex)
                {
                    string err = $"{{\\"command_id\\": \\"{id}\\", \\"status\\": \\"error\\", \\"message\\": \\"{ex.Message.Replace("\\"", "'")}\\"}}";
                    File.WriteAllText(Path.Combine(OutboxDir, $"{id}.json"), err);
                }
            }
        }
    }
}
#endif
"""

    test_cs = f"""using NUnit.Framework;
using UnityEngine;

namespace GameForge.{module_name}.Tests
{{
    public class PlayerControllerTests
    {{
        [Test]
        public void ComputeDisplacement_MovesAlongPositiveX()
        {{
            var go = new GameObject("PlayerTest");
            var controller = go.AddComponent<PlayerController>();
            Vector3 delta = controller.ComputeDisplacement(1f, 0f, 0.5f);
            Assert.Greater(delta.x, 0f);
            Object.DestroyImmediate(go);
        }}
    }}
}}
"""

    setup_md = f"""# Setup Unity + GameForge MCP: {project_name}

## 1. Abrir na Unity
1. Abra o **Unity Hub** e clique em **Add project from disk** selecionando esta pasta.
2. A cena inicial `Assets/Scenes/Main.unity`, o build CLI `Assets/Editor/GameForgeBuild.cs` e o assembly de testes `Assets/Tests/EditMode/GameForge.{module_name}.Tests.asmdef` já vêm configurados.
3. O script `Assets/Editor/GameForgeMcpBridge.cs` integra o Editor com `.gameforge/mcp/unity-bridge/` (`refresh_assets`, `save_scenes`, `list_scenes`, `run_build`).

## 2. Ativar o Servidor MCP do GameForge
```bash
gameforge mcp init --engine unity
```
Configure seu assistente de IA (Antigravity, Claude Code, Cursor ou Gemini CLI) com o arquivo `.gameforge/mcp/mcp-config.json`.

## 3. Documentação Viva
- Sempre leia primeiro `docs/GAME_INDEX.md` (ou rode `gameforge resume`).
- Documente mecânicas em `docs/mechanics/`, inimigos em `docs/enemies/` e cenários em `docs/world/`.
"""

    return {
        "ProjectSettings/ProjectVersion.txt": project_version,
        "Packages/manifest.json": manifest_json,
        "Assets/Scenes/Main.unity": main_unity_scene,
        f"Assets/Scripts/GameForge.{module_name}.asmdef": runtime_asmdef,
        "Assets/Scripts/PlayerController.cs": player_cs,
        "Assets/Editor/GameForgeBuild.cs": build_cs,
        "Assets/Editor/GameForgeMcpBridge.cs": bridge_cs,
        f"Assets/Tests/EditMode/GameForge.{module_name}.Tests.asmdef": tests_asmdef,
        "Assets/Tests/EditMode/PlayerControllerTests.cs": test_cs,
        "docs/game/unity-mcp-setup.md": setup_md,
    }


def _build_unreal59_files(project_name: str) -> dict[str, str]:
    module_name = _pascal_identifier(project_name)
    uproject = json.dumps(
        {
            "FileVersion": 3,
            "EngineAssociation": "5.9",
            "Category": "",
            "Description": f"Projeto Unreal Engine 5.9 orquestrado pelo GameForge ({project_name})",
            "Modules": [
                {
                    "Name": module_name,
                    "Type": "Runtime",
                    "LoadingPhase": "Default",
                }
            ],
            "Plugins": [
                {
                    "Name": "PythonScriptPlugin",
                    "Enabled": True,
                },
                {
                    "Name": "EditorScriptingUtilities",
                    "Enabled": True,
                },
            ],
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    default_engine_ini = f"""[/Script/EngineSettings.GameMapsSettings]
GameDefaultMap=/Game/Maps/MainMap.MainMap
EditorStartupMap=/Game/Maps/MainMap.MainMap

[/Script/PythonScriptPlugin.PythonScriptPluginSettings]
bDeveloperMode=True
+StartupScripts="gameforge_mcp_bridge.py"
"""

    default_game_ini = f"""[/Script/EngineSettings.GeneralProjectSettings]
ProjectName={module_name}
Description=Projeto Unreal Engine 5.9 gerenciado com GameForge Hub Vivo + MCP
"""

    build_cs = f"""using UnrealBuildTool;

public class {module_name} : ModuleRules
{{
    public {module_name}(ReadOnlyTargetRules Target) : base(Target)
    {{
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[] {{ "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput" }});
    }}
}}
"""

    game_target_cs = f"""using UnrealBuildTool;
using System.Collections.Generic;

public class {module_name}Target : TargetRules
{{
    public {module_name}Target(TargetInfo Target) : base(Target)
    {{
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("{module_name}");
    }}
}}
"""

    editor_target_cs = f"""using UnrealBuildTool;
using System.Collections.Generic;

public class {module_name}EditorTarget : TargetRules
{{
    public {module_name}EditorTarget(TargetInfo Target) : base(Target)
    {{
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("{module_name}");
    }}
}}
"""

    module_h = f"""#pragma once

#include "CoreMinimal.h"
"""

    module_cpp = f"""#include "{module_name}.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, {module_name}, "{module_name}");
"""

    bridge_py = f'''"""Ponte Python do Editor Unreal Engine 5.9 para o servidor MCP do GameForge.

Execute dentro do Unreal Engine 5.9 Editor (PythonScriptPlugin) ou via startup script.
Lê comandos JSON em `.gameforge/mcp/unreal-5.9-bridge/inbox/` e grava resultados em `outbox/`.
Ações suportadas: `list_assets`, `save_all`, `get_level_actors`.
"""

from __future__ import annotations

import json
from pathlib import Path

_POLL_HANDLE = None
_POLL_ACCUMULATOR = 0.0


def process_mcp_inbox(project_root: str | Path | None = None) -> int:
    root = Path(project_root) if project_root else Path.cwd()
    bridge_root = root / ".gameforge" / "mcp" / "unreal-5.9-bridge"
    inbox = bridge_root / "inbox"
    outbox = bridge_root / "outbox"
    if not inbox.is_dir():
        return 0
    outbox.mkdir(parents=True, exist_ok=True)

    try:
        import unreal  # type: ignore
    except ImportError:
        unreal = None

    processed = 0
    for cmd_file in sorted(inbox.glob("*.json")):
        payload = json.loads(cmd_file.read_text(encoding="utf-8"))
        cmd_id = str(payload.get("command_id", cmd_file.stem))
        action = str(payload.get("action", ""))
        result = {{
            "command_id": cmd_id,
            "engine": "unreal-5.9",
            "action": action,
            "editor_connected": unreal is not None,
            "status": "dry_run_offline" if unreal is None else "executed",
        }}
        if unreal is not None:
            if action == "list_assets":
                registry = unreal.AssetRegistryHelpers.get_asset_registry()
                result["asset_count"] = len(registry.get_assets_by_path("/Game", recursive=True))
            elif action == "save_all":
                unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
                result["saved"] = True
            elif action == "get_level_actors":
                actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
                actors = actor_sub.get_all_level_actors() if actor_sub else []
                result["actor_count"] = len(actors)
                result["actor_names"] = [a.get_actor_label() for a in actors[:50]]
            else:
                result["status"] = "unsupported_action"
                result["detail"] = "Acao nao reconhecida (use list_assets, save_all ou get_level_actors)"

        (outbox / f"{{cmd_id}}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        cmd_file.unlink()
        processed += 1

    return processed


def register_live_poller(interval_seconds: float = 1.0) -> bool:
    """Registra polling periódico no Editor Unreal 5.9 para processar comandos MCP em tempo real."""
    global _POLL_HANDLE
    try:
        import unreal  # type: ignore
    except ImportError:
        return False
    if _POLL_HANDLE is not None:
        return True

    def _on_tick(delta_seconds: float) -> None:
        global _POLL_ACCUMULATOR
        _POLL_ACCUMULATOR += float(delta_seconds)
        if _POLL_ACCUMULATOR >= interval_seconds:
            _POLL_ACCUMULATOR = 0.0
            process_mcp_inbox(unreal.Paths.project_dir())

    _POLL_HANDLE = unreal.register_slate_post_tick_callback(_on_tick)
    return True


if __name__ == "__main__":
    count = process_mcp_inbox()
    register_live_poller()
    print(f"[GameForge UE 5.9 MCP Bridge] {{count}} comando(s) processado(s).")
'''

    test_ue_py = f'''"""Testes estruturais do projeto Unreal Engine 5.9 gerados pelo GameForge."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


class TestUnreal59ProjectStructure(unittest.TestCase):
    def test_uproject_targets_unreal_5_9_with_python_plugin_and_cpp_module(self) -> None:
        root = Path(__file__).resolve().parents[1]
        uproject_path = root / "{module_name}.uproject"
        self.assertTrue(uproject_path.is_file())
        data = json.loads(uproject_path.read_text(encoding="utf-8"))
        self.assertEqual(data["EngineAssociation"], "5.9")
        plugins = {{p["Name"]: p["Enabled"] for p in data.get("Plugins", [])}}
        self.assertTrue(plugins.get("PythonScriptPlugin"))
        self.assertTrue((root / "Content" / "Python" / "gameforge_mcp_bridge.py").is_file())
        self.assertTrue((root / "Source" / "{module_name}.Target.cs").is_file())
        self.assertTrue((root / "Source" / "{module_name}Editor.Target.cs").is_file())
        self.assertTrue((root / "Source" / "{module_name}" / "Private" / "{module_name}.cpp").is_file())


if __name__ == "__main__":
    unittest.main()
'''

    setup_md = f"""# Setup Unreal Engine 5.9 + GameForge MCP: {project_name}

## 1. Abrir no Unreal Engine 5.9
1. Abra `{module_name}.uproject` com o **Unreal Engine 5.9**.
2. Os arquivos `Source/{module_name}.Target.cs`, `Source/{module_name}Editor.Target.cs` e o módulo C++ `{module_name}` já vêm prontos para compilação.
3. Os plugins `PythonScriptPlugin` e `EditorScriptingUtilities` já vêm habilitados para a ponte `Content/Python/gameforge_mcp_bridge.py` com polling automático no Editor.

## 2. Ativar o Servidor MCP do GameForge
```bash
gameforge mcp init --engine unreal-5.9
```
Conecte seu assistente de IA (Antigravity, Claude Code, Cursor ou Gemini CLI) usando `.gameforge/mcp/mcp-config.json`.

## 3. Documentação Viva Anti-Amnésia
- Sempre comece novas sessões lendo `docs/GAME_INDEX.md` ou rodando `gameforge resume`.
- Crie MDs dedicados para cada mecânica, inimigo e cenário (`gameforge hub create`).
"""

    return {
        f"{module_name}.uproject": uproject,
        "Config/DefaultEngine.ini": default_engine_ini,
        "Config/DefaultGame.ini": default_game_ini,
        f"Source/{module_name}.Target.cs": game_target_cs,
        f"Source/{module_name}Editor.Target.cs": editor_target_cs,
        f"Source/{module_name}/{module_name}.Build.cs": build_cs,
        f"Source/{module_name}/Public/{module_name}.h": module_h,
        f"Source/{module_name}/Private/{module_name}.cpp": module_cpp,
        "Content/Python/gameforge_mcp_bridge.py": bridge_py,
        "Tests/test_unreal_project_structure.py": test_ue_py,
        "docs/game/unreal-5.9-mcp-setup.md": setup_md,
    }


def build_starter_files(profile: str, project_name: str) -> dict[str, str]:
    cleaned = profile.strip().lower()
    if cleaned == "web-html5":
        return _build_web_html5_files(project_name)
    if cleaned == "pygame":
        return _build_pygame_files(project_name)
    if cleaned == "godot4-2d":
        return _build_godot4_files(project_name)
    if cleaned == "gamemaker":
        return _build_gamemaker_files(project_name)
    if cleaned == "unity":
        return _build_unity_files(project_name)
    if cleaned == "unreal-5.9":
        return _build_unreal59_files(project_name)
    if cleaned == "custom":
        raise UnknownEngineProfileError(
            "O perfil `custom` não possui gerador automático de starter porque seus arquivos dependem da engine escolhida.",
            suggestion="Crie os arquivos iniciais manualmente ou escolha um perfil de referência: web-html5, pygame, godot4-2d, gamemaker, unity ou unreal-5.9.",
        )
    raise UnknownEngineProfileError(
        f"Perfil desconhecido para scaffolding: `{profile}`.",
        suggestion=f"Use um perfil suportado: {', '.join(SUPPORTED_SCAFFOLD_PROFILES)}.",
    )


def scaffold_project(
    project_root: Path,
    *,
    profile: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Gera projeto starter jogável e testável sem sobrescrever arquivos existentes sem `--force` (RF-01..RF-05)."""
    state = load_state(project_root)
    chosen_profile = (profile or state.selected_engine or "").strip().lower()
    if not chosen_profile:
        raise EngineNotConfiguredError(
            "Nenhuma engine selecionada para gerar o starter.",
            suggestion="Execute `gameforge engine select <web-html5|pygame|godot4-2d>` ou informe o perfil em `gameforge scaffold <perfil>`.",
        )

    files = build_starter_files(chosen_profile, state.project_name)
    resolved_plan: list[tuple[str, Path, str]] = []
    conflicts: list[str] = []

    for rel_path, content in sorted(files.items()):
        abs_path = safe_resolve_relative(project_root, rel_path)
        if abs_path.exists() and not force:
            conflicts.append(rel_path)
        resolved_plan.append((rel_path, abs_path, content))

    if dry_run:
        return {
            "profile": chosen_profile,
            "project_name": state.project_name,
            "dry_run": True,
            "created_files": [rel for rel, _, _ in resolved_plan],
            "conflicts": conflicts,
            "checkpoint_id": None,
        }

    if conflicts:
        raise ScaffoldConflictError(
            f"Conflito detectado: {len(conflicts)} arquivo(s) já existe(m) no projeto ({', '.join(conflicts)}).",
            suggestion="Revise os arquivos existentes ou repita com `--force` para sobrescrever explicitamente.",
        )

    newly_created: list[Path] = []
    try:
        for _, abs_path, content in resolved_plan:
            existed = abs_path.exists()
            atomic_write_text(abs_path, content)
            if not existed:
                newly_created.append(abs_path)
    except BaseException:
        for created in reversed(newly_created):
            try:
                if created.exists():
                    created.unlink()
            except OSError:
                pass
        raise

    cp = save_checkpoint(
        project_root,
        summary=f"Starter `{chosen_profile}` gerado com {len(resolved_plan)} arquivo(s) jogáveis/testáveis",
    )

    return {
        "profile": chosen_profile,
        "project_name": state.project_name,
        "dry_run": False,
        "created_files": [rel for rel, _, _ in resolved_plan],
        "conflicts": [],
        "checkpoint_id": cp.checkpoint_id,
    }
