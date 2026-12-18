"""Consultor agnóstico de engine 2D/3D, diagnóstico local e wrappers uniformes (T004, T005)."""

from __future__ import annotations

import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gameforge.errors import (
    EngineCommandError,
    EngineNotConfiguredError,
    UnknownEngineProfileError,
)
from gameforge.io_utils import atomic_write_text, normalize_relative_posix, safe_resolve_relative
from gameforge.state import load_state, save_state, utc_local_now_iso

PROBED_TOOLS: tuple[str, ...] = (
    "python3",
    "node",
    "npm",
    "godot",
    "gamemaker",
    "blender",
    "love",
    "git",
    "dotnet",
    "unity",
    "unreal-editor",
)
TOOL_EXECUTABLE_ALIASES: dict[str, tuple[str, ...]] = {
    "gamemaker": ("gamemaker", "GameMaker", "Igor", "igor"),
    "blender": ("blender", "Blender"),
    "unity": ("unity", "Unity", "unity-hub"),
    "unreal-editor": ("UnrealEditor-Cmd", "UnrealEditor", "unreal-editor"),
}
DEFAULT_PROBE_TIMEOUT_S = 0.5
TECH_STACK_REL_PATH = "docs/game/tech-stack.md"


@dataclass(frozen=True)
class EngineProfile:
    id: str
    display_name: str
    recommended_genres: tuple[str, ...]
    required_binaries: tuple[str, ...]
    setup_difficulty: str
    export_targets: tuple[str, ...]
    default_commands: dict[str, str]
    install_guides: dict[str, str]
    notes_ptbr: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "display_name": self.display_name,
            "recommended_genres": list(self.recommended_genres),
            "required_binaries": list(self.required_binaries),
            "setup_difficulty": self.setup_difficulty,
            "export_targets": list(self.export_targets),
            "default_commands": dict(self.default_commands),
            "notes_ptbr": self.notes_ptbr,
        }


ENGINE_PROFILES: tuple[EngineProfile, ...] = (
    EngineProfile(
        id="web-html5",
        display_name="Web 2D (HTML5 / Phaser + Empacotamento Desktop Electron/Tauri)",
        recommended_genres=("arcade", "puzzle", "plataforma", "roguelike", "visual-novel", "card-game"),
        required_binaries=("node", "npm"),
        setup_difficulty="baixa",
        export_targets=("web", "windows", "linux", "macos"),
        default_commands={
            "setup": "npm install",
            "verify": "node --version && npm --version",
            "run": "npm run dev",
            "test": "npm test",
            "build": "npm run build && npm run package:desktop",
        },
        install_guides={
            "linux": "Instale Node.js LTS (ex.: `sudo apt install nodejs npm` ou via https://nodejs.org) e rode `npm install`.",
            "windows": "Instale Node.js LTS em https://nodejs.org (marque adicionar ao PATH), reabra o terminal e rode `npm install`.",
            "darwin": "Instale Node.js LTS (`brew install node` ou https://nodejs.org) e rode `npm install`.",
        },
        notes_ptbr=(
            "Roda no navegador em segundos e já inclui empacotamento desktop via Electron ou Tauri no comando "
            "`build` (`npm run build && npm run package:desktop`), permitindo publicar tanto em itch.io (Web) quanto em lojas desktop (Steam)."
        ),
    ),
    EngineProfile(
        id="pygame",
        display_name="Python 2D (Pygame / Pygame-CE)",
        recommended_genres=("arcade", "puzzle", "plataforma", "shooter", "roguelike"),
        required_binaries=("python3",),
        setup_difficulty="baixa",
        export_targets=("windows", "linux", "macos"),
        default_commands={
            "setup": "python3 -m pip install pygame-ce pyinstaller",
            "verify": 'python3 -c "import pygame; print(pygame.__version__)"',
            "run": "python3 main.py",
            "test": "python3 -m unittest discover -s tests",
            "build": "pyinstaller --onefile --windowed main.py",
        },
        install_guides={
            "linux": "Execute `python3 -m pip install pygame-ce pyinstaller` (preferencialmente dentro de um `.venv`).",
            "windows": "Execute `py -m pip install pygame-ce pyinstaller` no terminal.",
            "darwin": "Execute `python3 -m pip install pygame-ce pyinstaller` no terminal.",
        },
        notes_ptbr="Ideal para jogos 2D leves em Python puro, reaproveitando o Python 3.10+ já instalado no computador.",
    ),
    EngineProfile(
        id="godot4-2d",
        display_name="Godot 4 (2D Nativo — GDScript + GameForge MCP)",
        recommended_genres=("plataforma", "rpg", "metroidvania", "acao", "aventura", "top-down"),
        required_binaries=("godot",),
        setup_difficulty="media",
        export_targets=("web", "windows", "linux", "macos", "android"),
        default_commands={
            "setup": "gameforge mcp init --engine godot4-2d",
            "verify": "godot --version",
            "run": "godot --path .",
            "test": "godot --headless --quit --path . --script res://tests/test_smoke.gd",
            "build": 'godot --headless --export-release "Desktop" build/game',
        },
        install_guides={
            "linux": "Baixe Godot 4 em https://godotengine.org/download ou instale via pacote (`flatpak`/`snap`/binário no PATH como `godot`).",
            "windows": "Baixe o executável Godot 4 em https://godotengine.org/download e adicione a pasta ao PATH como `godot`.",
            "darwin": "Instale Godot 4 (`brew install --cask godot` ou https://godotengine.org/download) e exponha `godot` no PATH.",
        },
        notes_ptbr="Engine open-source completa de nível comercial para jogos 2D com exportação nativa para desktop, web e mobile, integrada ao servidor MCP do GameForge.",
    ),
    EngineProfile(
        id="gamemaker",
        display_name="GameMaker (2D — GML + GameForge MCP)",
        recommended_genres=("2d", "arcade", "plataforma", "top-down", "rpg", "roguelike", "shooter", "puzzle", "metroidvania"),
        required_binaries=("gamemaker",),
        setup_difficulty="baixa",
        export_targets=("windows", "linux", "macos", "web", "android", "ios"),
        default_commands={
            "setup": "gameforge mcp init --engine gamemaker",
            "verify": "python3 -m unittest discover -s tests",
            "run": "Igor -- Windows Run",
            "test": "python3 -m unittest discover -s tests",
            "build": "Igor -- Windows PackageZip",
        },
        install_guides={
            "linux": "Instale o GameMaker (Beta Linux / IDE em https://gamemaker.io/download), abra o arquivo `.yyp` gerado pelo `gameforge scaffold` e rode `gameforge mcp init --engine gamemaker`.",
            "windows": "Instale o GameMaker em https://gamemaker.io/download, abra o arquivo `.yyp` gerado pelo `gameforge scaffold` e adicione o executável `Igor` ao PATH se quiser rodar/buildar pelo terminal.",
            "darwin": "Instale o GameMaker em https://gamemaker.io/download, abra o arquivo `.yyp` gerado pelo `gameforge scaffold` e rode `gameforge mcp init --engine gamemaker`.",
        },
        notes_ptbr=(
            "Excelente para jogos 2D rápidos e polidos em GML, com estrutura `.yyp`/objetos/rooms/scripts gerada automaticamente "
            "pelo `gameforge scaffold`, servidor MCP nativo (`gameforge mcp serve --engine gamemaker`) e Hub Vivo em `docs/GAME_INDEX.md`."
        ),
    ),
    EngineProfile(
        id="unity",
        display_name="Unity (2D / 3D — C# + GameForge MCP Bridge)",
        recommended_genres=("2d", "3d", "plataforma", "fps", "rpg", "acao", "aventura", "shooter", "mobile"),
        required_binaries=("unity",),
        setup_difficulty="media",
        export_targets=("windows", "linux", "macos", "web", "android", "ios"),
        default_commands={
            "setup": "gameforge mcp init --engine unity",
            "verify": "dotnet --version",
            "run": "unity -projectPath .",
            "test": "unity -batchmode -nographics -runTests -projectPath . -testPlatform EditMode",
            "build": "unity -batchmode -quit -projectPath . -executeMethod GameForgeBuild.BuildAll",
        },
        install_guides={
            "linux": "Instale o Unity Hub + Unity LTS (https://unity.com/download) e o SDK .NET; depois rode `gameforge mcp init --engine unity`.",
            "windows": "Instale o Unity Hub + Unity LTS (https://unity.com/download) com suporte a C#/.NET e adicione o executável do Unity ao PATH.",
            "darwin": "Instale o Unity Hub + Unity LTS (`brew install --cask unity-hub`) e exponha `unity` no PATH.",
        },
        notes_ptbr=(
            "Suporte completo a Unity 2D/3D em C# com servidor MCP nativo (`gameforge mcp serve --engine unity`), "
            "ponte `Assets/Editor/GameForgeMcpBridge.cs` e Hub Vivo em `docs/GAME_INDEX.md`."
        ),
    ),
    EngineProfile(
        id="unreal-5.9",
        display_name="Unreal Engine 5.9 (2D / 3D — C++ / Blueprints + GameForge MCP Bridge)",
        recommended_genres=("3d", "fps", "acao", "aventura", "rpg", "shooter", "mundo-aberto", "2.5d"),
        required_binaries=("unreal-editor",),
        setup_difficulty="alta",
        export_targets=("windows", "linux", "macos", "consoles"),
        default_commands={
            "setup": "gameforge mcp init --engine unreal-5.9",
            "verify": "python3 -m unittest discover -s Tests",
            "run": "UnrealEditor .",
            "test": "python3 -m unittest discover -s Tests",
            "build": "RunUAT BuildCookRun -project=. -noP4 -platform=Linux -clientconfig=Development -cook -allmaps -build -stage -pak -archive",
        },
        install_guides={
            "linux": "Compile/instale o Unreal Engine 5.9 (Epic Games / fonte), habilite o plugin `PythonScriptPlugin` e rode `gameforge mcp init --engine unreal-5.9`.",
            "windows": "Instale o Unreal Engine 5.9 via Epic Games Launcher com C++ (Visual Studio) + `PythonScriptPlugin` e adicione `Engine/Binaries/Win64` ao PATH.",
            "darwin": "Instale o Unreal Engine 5.9 via Epic Games Launcher com Xcode + `PythonScriptPlugin` e adicione `UnrealEditor` ao PATH.",
        },
        notes_ptbr=(
            "Suporte nativo a Unreal Engine 5.9 (C++, Blueprints e Editor Python) com servidor MCP dedicado "
            "(`gameforge mcp serve --engine unreal-5.9`), ponte `Content/Python/gameforge_mcp_bridge.py` e Hub Vivo em `docs/GAME_INDEX.md`."
        ),
    ),
    EngineProfile(
        id="custom",
        display_name="Engine Customizada (Agnóstica 2D / 3D)",
        recommended_genres=("qualquer-2d",),
        required_binaries=(),
        setup_difficulty="media",
        export_targets=("configuravel",),
        default_commands={
            "setup": "",
            "verify": "",
            "run": "",
            "test": "",
            "build": "",
        },
        install_guides={
            "linux": "Siga o guia de setup registrado em `docs/game/tech-stack.md`.",
            "windows": "Siga o guia de setup registrado em `docs/game/tech-stack.md`.",
            "darwin": "Siga o guia de setup registrado em `docs/game/tech-stack.md`.",
        },
        notes_ptbr="Permite ao Technical Director escolher qualquer engine 2D (ex.: Love2D, PICO-8, MonoGame) declarando os comandos verify, run, test e build.",
    ),
)

PROFILE_BY_ID: dict[str, EngineProfile] = {p.id: p for p in ENGINE_PROFILES}


def detect_os_name() -> str:
    raw = platform.system().strip().lower()
    if raw.startswith("win"):
        return "windows"
    if raw == "darwin":
        return "darwin"
    return "linux"


def _probe_single_tool(tool: str, timeout_s: float) -> dict[str, Any]:
    candidates = TOOL_EXECUTABLE_ALIASES.get(tool, (tool,))
    executable: str | None = None
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            executable = found
            break
    if executable is None and tool == "python3":
        executable = sys.executable
    if not executable:
        return {"available": False, "status": "missing", "version": None, "path": None}

    try:
        proc = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            shell=False,
        )
        raw_out = (proc.stdout or proc.stderr or "").strip()
        first_line = raw_out.splitlines()[0].strip() if raw_out else None
        return {
            "available": proc.returncode == 0,
            "status": "ok" if proc.returncode == 0 else "error",
            "version": first_line,
            "path": executable,
        }
    except subprocess.TimeoutExpired:
        return {"available": False, "status": "timeout", "version": None, "path": executable}
    except OSError:
        return {"available": False, "status": "error", "version": None, "path": executable}


def check_environment(*, timeout_s: float = DEFAULT_PROBE_TIMEOUT_S) -> dict[str, Any]:
    """Inspeciona SO, versão Python e ferramentas no PATH em modo somente leitura (RF-01, RN-01, EC-01)."""
    tools = {tool: _probe_single_tool(tool, timeout_s=timeout_s) for tool in PROBED_TOOLS}
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    return {
        "os_name": detect_os_name(),
        "python_version": py_ver,
        "detected_tools": tools,
    }


def list_engine_profiles() -> list[dict[str, Any]]:
    return [profile.to_dict() for profile in ENGINE_PROFILES]


def recommend_engines(env_report: dict[str, Any], *, genre: str | None = None) -> list[dict[str, Any]]:
    """Ranqueia os perfis 2D de referência conforme o ambiente detectado e gênero opcional (RF-02)."""
    tools = env_report.get("detected_tools", {})
    cleaned_genre = (genre or "").strip().lower()
    ranked: list[dict[str, Any]] = []

    for profile in ENGINE_PROFILES:
        if profile.id == "custom":
            continue
        req = profile.required_binaries
        available_count = sum(1 for b in req if tools.get(b, {}).get("available"))
        score = 0
        reasons: list[str] = []

        if req and available_count == len(req):
            score += 40
            reasons.append("todas as ferramentas já estão instaladas no seu PC")
        elif available_count > 0:
            score += 15
            reasons.append("parte das ferramentas já está disponível")
        else:
            reasons.append(f"requer instalar {', '.join(req)}")

        if profile.setup_difficulty == "baixa":
            score += 20
            reasons.append("setup rápido para iniciantes")
        else:
            score += 10

        if cleaned_genre and any(cleaned_genre in g or g in cleaned_genre for g in profile.recommended_genres):
            score += 25
            reasons.append(f"excelente encaixe para gênero '{genre}'")

        ranked.append(
            {
                "id": profile.id,
                "display_name": profile.display_name,
                "fit_score": score,
                "setup_difficulty": profile.setup_difficulty,
                "export_targets": list(profile.export_targets),
                "missing_binaries": [b for b in req if not tools.get(b, {}).get("available")],
                "reason_ptbr": "; ".join(reasons).capitalize() + ".",
            }
        )

    ranked.sort(key=lambda item: (-item["fit_score"], item["id"]))
    return ranked


def _render_tech_stack_markdown(
    project_name: str,
    profile: EngineProfile,
    rationale: str,
    commands: dict[str, str],
    os_name: str,
    timestamp: str,
) -> str:
    guide = profile.install_guides.get(os_name, profile.install_guides["linux"])
    desktop_section = ""
    if profile.id == "web-html5":
        desktop_section = (
            "\n## Empacotamento Desktop (Electron / Tauri)\n"
            "- O comando padrão `build` já contempla geração Web + pacote Desktop (`npm run build && npm run package:desktop`).\n"
            "- **Opção Electron:** configure `electron-builder` no `package.json` apontando para o bundle de `dist/`.\n"
            "- **Opção Tauri:** configure `@tauri-apps/cli` (requer Rust toolchain no PATH) para binários desktop leves.\n"
        )

    mcp_section = ""
    if profile.id in ("unity", "unreal-5.9", "godot4-2d", "gamemaker"):
        mcp_section = (
            f"\n## Integração MCP ({profile.id})\n"
            f"- Inicialize o servidor MCP com: `gameforge mcp init --engine {profile.id}`\n"
            f"- Execute o servidor MCP JSON-RPC 2.0 via: `gameforge mcp serve --engine {profile.id}`\n"
            "- O servidor MCP expõe `docs/GAME_INDEX.md`, `docs/story/historia.md`, MDs de mecânicas/inimigos/cenários e ferramentas da engine.\n"
        )

    return f"""# Tech Stack: {project_name}

> Fase 3 — Technical Director | Atualizado em {timestamp}

## 1. Engine Selecionada
- **Perfil:** `{profile.id}` — {profile.display_name}
- **Plataformas de exportação:** {', '.join(profile.export_targets)}
- **Justificativa:** {rationale}

## 2. Comandos Padronizados (GameForge Wrappers)
- **Setup (`setup`):** `{commands.get('setup') or 'n/a'}`
- **Verificação (`gameforge env verify`):** `{commands.get('verify')}`
- **Executar (`gameforge run`):** `{commands.get('run')}`
- **Testar (`gameforge test`):** `{commands.get('test')}`
- **Build Final (`gameforge build`):** `{commands.get('build')}`

## 3. Guia de Preparação do Ambiente ({os_name})
- {guide}
- Após instalar eventuais dependências, confirme com `gameforge env verify`.
{desktop_section}{mcp_section}
## 4. Notas Técnicas
- {profile.notes_ptbr}
"""


def select_engine(
    project_root: Path,
    profile_id: str,
    *,
    rationale: str | None = None,
    setup_cmd: str | None = None,
    verify_cmd: str | None = None,
    run_cmd: str | None = None,
    test_cmd: str | None = None,
    build_cmd: str | None = None,
) -> dict[str, Any]:
    """Registra a engine escolhida e seus comandos no `state.json` e gera `docs/game/tech-stack.md` (RF-03, RF-06, RN-03)."""
    cleaned_id = profile_id.strip().lower()
    profile = PROFILE_BY_ID.get(cleaned_id)
    if profile is None:
        valid = ", ".join(PROFILE_BY_ID.keys())
        raise UnknownEngineProfileError(
            f"Perfil de engine desconhecido: `{profile_id}`.",
            suggestion=f"Use um perfil válido: {valid}.",
        )

    state = load_state(project_root)

    commands = dict(profile.default_commands)
    os_name = detect_os_name()

    if profile.id == "unreal-5.9":
        parts = [p for p in re.split(r"[^a-zA-Z0-9]+", state.project_name.strip()) if p]
        joined = "".join(p[:1].upper() + p[1:] for p in parts) if parts else "GameForgeProject"
        module_name = f"GF{joined}" if joined[0].isdigit() else joined
        uproject_file = f"{module_name}.uproject"
        ue_platform = {"windows": "Win64", "darwin": "Mac", "linux": "Linux"}.get(os_name, "Linux")
        commands["run"] = f"UnrealEditor {uproject_file}"
        commands["build"] = (
            f"RunUAT BuildCookRun -project={uproject_file} -noP4 -platform={ue_platform} "
            "-clientconfig=Development -cook -allmaps -build -stage -pak -archive"
        )
    elif profile.id == "gamemaker":
        gm_platform = {"windows": "Windows", "darwin": "Mac", "linux": "Linux"}.get(os_name, "Linux")
        commands["run"] = f"Igor -- {gm_platform} Run"
        commands["build"] = f"Igor -- {gm_platform} PackageZip"

    overrides = {
        "setup": setup_cmd,
        "verify": verify_cmd,
        "run": run_cmd,
        "test": test_cmd,
        "build": build_cmd,
    }
    for key, val in overrides.items():
        if val is not None:
            commands[key] = val.strip()

    if profile.id == "custom":
        missing_flags = [f"--{k}-cmd" for k in ("verify", "run", "test", "build") if not commands.get(k)]
        if missing_flags:
            raise UnknownEngineProfileError(
                f"O perfil `custom` exige declarar explicitamente todos os comandos obrigatórios: {', '.join(missing_flags)}.",
                suggestion="Informe `--verify-cmd`, `--run-cmd`, `--test-cmd` e `--build-cmd` ao selecionar `custom`.",
            )

    final_rationale = (rationale or profile.notes_ptbr).strip()
    now = utc_local_now_iso()

    tech_md = _render_tech_stack_markdown(
        project_name=state.project_name,
        profile=profile,
        rationale=final_rationale,
        commands=commands,
        os_name=os_name,
        timestamp=now,
    )
    resolved_tech = safe_resolve_relative(project_root, TECH_STACK_REL_PATH)
    atomic_write_text(resolved_tech, tech_md)

    state.selected_engine = profile.id
    state.engine_commands = commands
    state.artifacts["tech-stack"] = normalize_relative_posix(project_root, TECH_STACK_REL_PATH)
    state.updated_at = now
    save_state(project_root, state)
    from gameforge.docs_hub import refresh_game_index_if_present

    refresh_game_index_if_present(project_root)

    return {
        "selected_engine": profile.id,
        "display_name": profile.display_name,
        "engine_commands": commands,
        "tech_stack_path": TECH_STACK_REL_PATH,
    }


def _split_command_stages(command_str: str) -> list[list[str]]:
    """Divide encadeamento simples `&&` em estágios seguros para execução sem `shell=True`."""
    raw_stages = [part.strip() for part in command_str.split("&&")]
    parsed: list[list[str]] = []
    use_posix = os.name != "nt"
    for stage in raw_stages:
        if not stage:
            raise EngineCommandError(
                f"Comando configurado inválido ou vazio: `{command_str}`.",
                suggestion="Reconfigure os comandos com `gameforge engine select <perfil>`.",
            )
        try:
            tokens = shlex.split(stage, posix=use_posix)
        except ValueError as exc:
            raise EngineCommandError(
                f"Sintaxe inválida no comando `{stage}`: {exc}",
                suggestion="Corrija as aspas do comando com `gameforge engine select`.",
            ) from exc
        if not tokens:
            raise EngineCommandError(
                f"Comando configurado vazio em `{command_str}`.",
                suggestion="Informe um comando executável válido.",
            )
        parsed.append(tokens)
    return parsed


def _execute_command_stages(
    project_root: Path,
    command_str: str,
    *,
    capture: bool = False,
) -> tuple[int, str, str]:
    stages = _split_command_stages(command_str)
    stdout_chunks: list[str] = []
    stderr_chunks: list[str] = []

    for tokens in stages:
        try:
            proc = subprocess.run(
                tokens,
                cwd=str(project_root),
                capture_output=capture,
                text=True,
                shell=False,
            )
        except FileNotFoundError as exc:
            missing_bin = tokens[0]
            raise EngineNotConfiguredError(
                f"Executável `{missing_bin}` não encontrado no PATH ao rodar `{command_str}`.",
                suggestion="Execute `gameforge env verify` para ver as instruções de instalação/reparo do ambiente.",
            ) from exc
        except OSError as exc:
            raise EngineCommandError(
                f"Falha ao executar `{command_str}`: {exc}",
                suggestion="Execute `gameforge env verify` para diagnosticar o ambiente.",
            ) from exc

        if capture:
            if proc.stdout:
                stdout_chunks.append(proc.stdout)
            if proc.stderr:
                stderr_chunks.append(proc.stderr)

        if proc.returncode != 0:
            return proc.returncode, "".join(stdout_chunks), "".join(stderr_chunks)

    return 0, "".join(stdout_chunks), "".join(stderr_chunks)


def verify_environment(project_root: Path) -> dict[str, Any]:
    """Executa smoke-check do comando `verify` da engine selecionada e orienta instalação se falhar (RF-04)."""
    state = load_state(project_root)
    if not state.selected_engine:
        raise EngineNotConfiguredError(
            "Nenhuma engine 2D foi selecionada para este projeto ainda.",
            suggestion="Execute `gameforge engine recommend` e depois `gameforge engine select <perfil>` na Fase 3 (`/prototype`).",
        )

    verify_cmd = (state.engine_commands or {}).get("verify", "").strip()
    if not verify_cmd:
        raise EngineCommandError(
            "Comando de verificação (`verify`) está vazio no `.gameforge/state.json`.",
            suggestion=f"Reconfigure com `gameforge engine select {state.selected_engine}`.",
        )

    os_name = detect_os_name()
    profile = PROFILE_BY_ID.get(state.selected_engine)
    install_guide = (
        profile.install_guides.get(os_name, profile.install_guides["linux"])
        if profile
        else "Verifique as instruções de setup em `docs/game/tech-stack.md`."
    )

    try:
        rc, out, err = _execute_command_stages(project_root, verify_cmd, capture=True)
        ready = rc == 0
        error_detail = err.strip() or out.strip() if not ready else None
    except EngineNotConfiguredError as exc:
        ready = False
        rc = 1
        out = ""
        error_detail = exc.message

    return {
        "selected_engine": state.selected_engine,
        "command": verify_cmd,
        "os_name": os_name,
        "ready": ready,
        "status": "READY" if ready else "NOT_READY",
        "returncode": rc,
        "output": out.strip(),
        "error": error_detail,
        "install_guide": None if ready else install_guide,
    }


def run_engine_command(project_root: Path, action: str, *, capture: bool = False) -> dict[str, Any]:
    """Executa comando uniforme (`run`, `test`, `build`) registrado no `state.json` (RF-05, EC-02..04)."""
    if action not in ("run", "test", "build"):
        raise EngineCommandError(
            f"Ação de engine inválida: `{action}`.",
            suggestion="Use `gameforge run`, `gameforge test` ou `gameforge build`.",
        )

    state = load_state(project_root)
    if not state.selected_engine:
        raise EngineNotConfiguredError(
            f"Não é possível executar `gameforge {action}` porque nenhuma engine foi selecionada ainda.",
            suggestion="A escolha da engine acontece na Fase 3 (`/prototype`) com `gameforge engine select <perfil>`.",
        )

    if action not in state.engine_commands:
        raise EngineCommandError(
            f"Comando `{action}` não configurado em `.gameforge/state.json`.",
            suggestion=f"Reconfigure com `gameforge engine select {state.selected_engine}`.",
        )

    cmd = state.engine_commands[action].strip()
    if not cmd:
        raise EngineCommandError(
            f"Comando `{action}` está vazio em `.gameforge/state.json`.",
            suggestion=f"Informe um comando válido via `gameforge engine select {state.selected_engine} --{action}-cmd \"...\"`.",
        )

    rc, out, err = _execute_command_stages(project_root, cmd, capture=capture)
    return {
        "action": action,
        "selected_engine": state.selected_engine,
        "command": cmd,
        "returncode": rc,
        "stdout": out,
        "stderr": err,
    }
