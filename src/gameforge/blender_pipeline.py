"""Orquestração Blender (detecção de pasta, scripts bpy, ponte do Editor e importação para Unity/Unreal/Godot/GameMaker)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gameforge.docs_hub import (
    create_hub_doc,
    list_hub_docs,
    refresh_game_index_if_present,
    update_hub_doc,
)
from gameforge.errors import (
    ArtifactAlreadyExistsError,
    GameForgeError,
    GameForgeIOError,
    InvalidPhaseError,
)
from gameforge.io_utils import atomic_write_json, atomic_write_text, normalize_relative_posix, safe_resolve_relative
from gameforge.state import GAMEFORGE_DIR_NAME, load_state, save_state, utc_local_now_iso

BLENDER_MODELS_DIR = "assets/blender"
BLENDER_SCRIPTS_DIR = "assets/blender/scripts"
BLENDER_EXPORTS_DIR = "assets/blender/exports"
BLENDER_BRIDGE_REL_PATH = "assets/blender/gameforge_blender_bridge.py"
BLENDER_BRIDGE_QUEUE_REL = f"{GAMEFORGE_DIR_NAME}/mcp/blender-bridge"

SUPPORTED_EXPORT_FORMATS: tuple[str, ...] = ("glb", "fbx", "obj", "png_sprite")
EXPORT_EXT_BY_FORMAT: dict[str, str] = {
    "glb": ".glb",
    "fbx": ".fbx",
    "obj": ".obj",
    "png_sprite": ".png",
}
MODEL_PRESETS: tuple[str, ...] = ("character", "enemy", "prop", "weapon", "building", "environment", "custom")
HEX_COLOR_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")


def default_engine_import_dir(selected_engine: str | None, export_format: str = "glb") -> str:
    """Retorna a pasta padrão de importação de modelos/sprites conforme a engine ativa."""
    eng = (selected_engine or "").strip().lower()
    is_sprite = export_format == "png_sprite"
    if eng == "unity":
        return "Assets/Sprites/Blender" if is_sprite else "Assets/Models"
    if eng == "unreal-5.9":
        return "Content/Textures/Sprites" if is_sprite else "Content/Models"
    if eng == "godot4-2d":
        return "assets/sprites/blender" if is_sprite else "assets/models"
    if eng == "gamemaker":
        return "sprites/blender" if is_sprite else "assets/models"
    return "assets/sprites/blender" if is_sprite else "assets/models"


def _sanitize_slug(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    if not slug:
        raise InvalidPhaseError(
            f"Slug de asset inválido: `{raw}`.",
            suggestion="Use letras minúsculas, números e hífens (ex.: `heroi-2d`, `espada-ferro`, `arvore-pinheiro`).",
        )
    return slug


def _parse_hex_rgba(raw_hex: str, default_rgb: tuple[float, float, float]) -> tuple[float, float, float, float]:
    cleaned = raw_hex.strip()
    if not HEX_COLOR_RE.match(cleaned):
        return (default_rgb[0], default_rgb[1], default_rgb[2], 1.0)
    hex_digits = cleaned.lstrip("#")
    r = int(hex_digits[0:2], 16) / 255.0
    g = int(hex_digits[2:4], 16) / 255.0
    b = int(hex_digits[4:6], 16) / 255.0
    return (round(r, 4), round(g, 4), round(b, 4), 1.0)


def _candidate_executables_in_dir(folder: Path) -> list[Path]:
    return [
        folder / "blender",
        folder / "blender.exe",
        folder / "Blender.exe",
        folder / "Contents" / "MacOS" / "Blender",
        folder / "Blender.app" / "Contents" / "MacOS" / "Blender",
        folder / "bin" / "blender",
    ]


def resolve_blender_executable(path_or_dir: str | None = None, *, timeout_s: float = 2.0) -> dict[str, Any]:
    """Resolve executável do Blender a partir de pasta, binário direto ou PATH e testa `--version`."""
    exe_path: Path | None = None
    blender_dir: Path | None = None
    cleaned = (path_or_dir or "").strip()

    if cleaned and cleaned.lower() != "auto":
        expanded = Path(cleaned).expanduser()
        if expanded.is_dir():
            blender_dir = expanded.resolve()
            for cand in _candidate_executables_in_dir(blender_dir):
                if cand.is_file():
                    exe_path = cand.resolve()
                    break
        elif expanded.is_file():
            exe_path = expanded.resolve()
            blender_dir = exe_path.parent
        else:
            return {
                "configured": True,
                "executable_path": None,
                "blender_dir": str(expanded),
                "exists": False,
                "available": False,
                "version": None,
                "error": f"Caminho não encontrado no disco: `{expanded}`.",
            }
    else:
        found = shutil.which("blender") or shutil.which("Blender")
        if found:
            exe_path = Path(found).resolve()
            blender_dir = exe_path.parent

    if exe_path is None:
        return {
            "configured": bool(cleaned and cleaned.lower() != "auto"),
            "executable_path": None,
            "blender_dir": str(blender_dir) if blender_dir else None,
            "exists": False,
            "available": False,
            "version": None,
            "error": (
                f"Nenhum executável `blender` / `blender.exe` encontrado dentro de `{blender_dir}`."
                if blender_dir
                else "Blender não encontrado no PATH; informe a pasta onde ele está instalado."
            ),
        }

    try:
        proc = subprocess.run(
            [str(exe_path), "--version"],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            shell=False,
        )
        raw_out = (proc.stdout or proc.stderr or "").strip()
        first_line = raw_out.splitlines()[0].strip() if raw_out else None
        return {
            "configured": True,
            "executable_path": str(exe_path),
            "blender_dir": str(blender_dir or exe_path.parent),
            "exists": True,
            "available": proc.returncode == 0,
            "version": first_line,
            "error": None if proc.returncode == 0 else (first_line or f"Código de saída {proc.returncode}"),
        }
    except subprocess.TimeoutExpired:
        return {
            "configured": True,
            "executable_path": str(exe_path),
            "blender_dir": str(blender_dir or exe_path.parent),
            "exists": True,
            "available": False,
            "version": None,
            "error": "Timeout ao consultar `blender --version`.",
        }
    except OSError as exc:
        return {
            "configured": True,
            "executable_path": str(exe_path),
            "blender_dir": str(blender_dir or exe_path.parent),
            "exists": True,
            "available": False,
            "version": None,
            "error": f"Não foi possível executar `{exe_path}`: {exc}",
        }


def build_blender_bridge_script() -> str:
    """Retorna o script Python de ponte do Editor Blender (`assets/blender/gameforge_blender_bridge.py`)."""
    return '''"""Ponte do Editor Blender para o servidor MCP do GameForge (`gameforge mcp serve --engine blender`).

Como ativar no Blender:
1. Abra o Blender (3.6+ / 4.x) e vá em Scripting -> Open -> `assets/blender/gameforge_blender_bridge.py` -> Run Script,
   ou execute pela linha de comando: `blender --python assets/blender/gameforge_blender_bridge.py`.
2. A ponte monitora `.gameforge/mcp/blender-bridge/inbox/*.json` via `bpy.app.timers` e grava respostas em `outbox/`.
Ações suportadas: `run_script`, `export_active`, `render_preview`, `list_objects`.
"""

from __future__ import annotations

import json
import runpy
from pathlib import Path

_TIMER_REGISTERED = False


def _resolve_project_root(explicit_root: str | Path | None = None) -> Path:
    if explicit_root:
        return Path(explicit_root).resolve()
    return Path(__file__).resolve().parents[2]


def process_blender_inbox(project_root: str | Path | None = None) -> int:
    root = _resolve_project_root(project_root)
    bridge_root = root / ".gameforge" / "mcp" / "blender-bridge"
    inbox = bridge_root / "inbox"
    outbox = bridge_root / "outbox"
    if not inbox.is_dir():
        return 0
    outbox.mkdir(parents=True, exist_ok=True)

    try:
        import bpy  # type: ignore
    except ImportError:
        bpy = None

    processed = 0
    for cmd_file in sorted(inbox.glob("*.json")):
        payload = json.loads(cmd_file.read_text(encoding="utf-8"))
        cmd_id = str(payload.get("command_id", cmd_file.stem))
        action = str(payload.get("action", ""))
        params = payload.get("params") if isinstance(payload.get("params"), dict) else {}

        result = {
            "command_id": cmd_id,
            "engine": "blender",
            "action": action,
            "editor_connected": bpy is not None,
            "status": "dry_run_offline" if bpy is None else "executed",
        }

        if bpy is not None:
            try:
                if action == "list_objects":
                    result["objects"] = [obj.name for obj in bpy.data.objects]
                elif action == "run_script":
                    script_rel = str(params.get("script_path", "")).strip()
                    script_abs = (root / script_rel).resolve()
                    if not script_abs.is_file():
                        raise FileNotFoundError(f"Script nao encontrado: {script_rel}")
                    runpy.run_path(str(script_abs), run_name="__main__")
                    result["script_executed"] = script_rel
                elif action == "export_active":
                    out_rel = str(params.get("output_path", "assets/blender/exports/model.glb")).strip()
                    out_abs = (root / out_rel).resolve()
                    out_abs.parent.mkdir(parents=True, exist_ok=True)
                    fmt = str(params.get("format", "glb")).lower()
                    if fmt == "fbx":
                        bpy.ops.export_scene.fbx(filepath=str(out_abs))
                    elif fmt == "obj":
                        bpy.ops.wm.obj_export(filepath=str(out_abs))
                    else:
                        bpy.ops.export_scene.gltf(filepath=str(out_abs), export_format="GLB")
                    result["exported_path"] = out_rel
                elif action == "render_preview":
                    out_rel = str(params.get("output_path", "assets/blender/exports/preview.png")).strip()
                    out_abs = (root / out_rel).resolve()
                    out_abs.parent.mkdir(parents=True, exist_ok=True)
                    bpy.context.scene.render.image_settings.file_format = "PNG"
                    bpy.context.scene.render.film_transparent = True
                    bpy.context.scene.render.filepath = str(out_abs)
                    bpy.ops.render.render(write_still=True)
                    result["rendered_path"] = out_rel
                else:
                    result["status"] = "unsupported_action"
                    result["detail"] = "Acao nao reconhecida (use run_script, export_active, render_preview ou list_objects)"
            except Exception as exc:
                result["status"] = "error"
                result["message"] = str(exc)

        (outbox / f"{cmd_id}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        cmd_file.unlink()
        processed += 1

    return processed


def register_live_poller(interval_seconds: float = 1.0) -> bool:
    """Registra timer periódico no Blender para consumir comandos MCP enquanto a janela estiver aberta."""
    global _TIMER_REGISTERED
    try:
        import bpy  # type: ignore
    except ImportError:
        return False
    if _TIMER_REGISTERED:
        return True

    def _poll() -> float:
        process_blender_inbox()
        return interval_seconds

    bpy.app.timers.register(_poll, first_interval=interval_seconds, persistent=True)
    _TIMER_REGISTERED = True
    return True


if __name__ == "__main__":
    count = process_blender_inbox()
    register_live_poller()
    print(f"[GameForge Blender MCP Bridge] {count} comando(s) processado(s).")
'''


def install_blender_bridge(project_root: Path, *, force: bool = False) -> dict[str, Any]:
    """Grava `assets/blender/gameforge_blender_bridge.py` e garante pastas da fila MCP."""
    bridge_abs = safe_resolve_relative(project_root, BLENDER_BRIDGE_REL_PATH)
    if bridge_abs.exists() and not force:
        existed = True
    else:
        atomic_write_text(bridge_abs, build_blender_bridge_script())
        existed = False

    safe_resolve_relative(project_root, BLENDER_MODELS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_SCRIPTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_EXPORTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, f"{BLENDER_BRIDGE_QUEUE_REL}/inbox").mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, f"{BLENDER_BRIDGE_QUEUE_REL}/outbox").mkdir(parents=True, exist_ok=True)

    return {
        "bridge_path": BLENDER_BRIDGE_REL_PATH,
        "already_existed": existed,
        "overwritten": force and existed,
        "inbox_dir": f"{BLENDER_BRIDGE_QUEUE_REL}/inbox",
        "outbox_dir": f"{BLENDER_BRIDGE_QUEUE_REL}/outbox",
    }


def configure_blender(
    project_root: Path,
    *,
    blender_path: str | None = None,
    export_format: str | None = None,
    import_dir: str | None = None,
    models_dir: str | None = None,
) -> dict[str, Any]:
    """Configura e valida a pasta/executável do Blender no projeto e prepara pastas de trabalho."""
    state = load_state(project_root)
    current = dict(state.blender_config or {})

    fmt = (export_format or current.get("export_format") or "glb").strip().lower()
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        raise InvalidPhaseError(
            f"Formato de exportação Blender inválido: `{fmt}`.",
            suggestion=f"Use um formato válido: {', '.join(SUPPORTED_EXPORT_FORMATS)}.",
        )

    probe_target = blender_path if blender_path is not None else (
        current.get("executable_path") or current.get("blender_dir") or "auto"
    )
    probe = resolve_blender_executable(probe_target)

    final_import_dir = (
        import_dir.strip()
        if import_dir and import_dir.strip()
        else str(current.get("engine_import_dir") or default_engine_import_dir(state.selected_engine, fmt))
    )
    final_models_dir = (
        models_dir.strip() if models_dir and models_dir.strip() else str(current.get("models_source_dir") or BLENDER_MODELS_DIR)
    )
    # Valida segurança de caminhos relativos dentro do projeto
    final_import_dir = normalize_relative_posix(project_root, final_import_dir)
    final_models_dir = normalize_relative_posix(project_root, final_models_dir)

    safe_resolve_relative(project_root, final_models_dir).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_SCRIPTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_EXPORTS_DIR).mkdir(parents=True, exist_ok=True)

    now = utc_local_now_iso()
    state.blender_config = {
        "blender_dir": probe["blender_dir"],
        "executable_path": probe["executable_path"],
        "available": bool(probe["available"]),
        "version": probe["version"],
        "export_format": fmt,
        "models_source_dir": final_models_dir,
        "engine_import_dir": final_import_dir,
        "updated_at": now,
    }
    state.updated_at = now
    save_state(project_root, state)
    refresh_game_index_if_present(project_root)

    return {
        "blender_config": dict(state.blender_config),
        "probe": probe,
        "selected_engine": state.selected_engine,
        "ready": bool(probe["available"]),
        "needs_blender_path": not bool(probe["executable_path"]),
        "prompt_for_user_ptbr": (
            "Blender pronto! Agora podemos perguntar qual modelo criar, documentar em docs/assets/ e importar na engine."
            if probe["available"]
            else "Informe a pasta onde o Blender está instalado usando `gameforge blender configure --path \"<pasta-do-blender>\"`."
        ),
    }


def get_blender_status(project_root: Path) -> dict[str, Any]:
    """Retorna o status completo da integração Blender, pasta configurada, arquivos e MDs de assets."""
    state = load_state(project_root)
    cfg = dict(state.blender_config or {})
    configured_target = cfg.get("executable_path") or cfg.get("blender_dir")
    probe = resolve_blender_executable(configured_target or "auto")

    export_fmt = str(cfg.get("export_format") or "glb")
    import_dir = str(cfg.get("engine_import_dir") or default_engine_import_dir(state.selected_engine, export_fmt))

    models_dir = safe_resolve_relative(project_root, str(cfg.get("models_source_dir") or BLENDER_MODELS_DIR))
    scripts_dir = safe_resolve_relative(project_root, BLENDER_SCRIPTS_DIR)
    exports_dir = safe_resolve_relative(project_root, BLENDER_EXPORTS_DIR)
    import_abs = safe_resolve_relative(project_root, import_dir)
    bridge_abs = safe_resolve_relative(project_root, BLENDER_BRIDGE_REL_PATH)
    inbox_abs = safe_resolve_relative(project_root, f"{BLENDER_BRIDGE_QUEUE_REL}/inbox")
    outbox_abs = safe_resolve_relative(project_root, f"{BLENDER_BRIDGE_QUEUE_REL}/outbox")

    root_resolved = project_root.resolve()
    blend_files = sorted(p.relative_to(root_resolved).as_posix() for p in models_dir.rglob("*.blend")) if models_dir.is_dir() else []
    script_files = sorted(p.relative_to(root_resolved).as_posix() for p in scripts_dir.rglob("*.py")) if scripts_dir.is_dir() else []
    export_files = (
        sorted(p.relative_to(root_resolved).as_posix() for p in exports_dir.rglob("*") if p.is_file())
        if exports_dir.is_dir()
        else []
    )
    imported_files = (
        sorted(p.relative_to(root_resolved).as_posix() for p in import_abs.rglob("*") if p.is_file())
        if import_abs.is_dir()
        else []
    )
    asset_docs = list_hub_docs(project_root, category="asset")

    needs_path = not bool(configured_target or probe["available"])
    return {
        "selected_engine": state.selected_engine,
        "configured": bool(configured_target),
        "needs_blender_path": needs_path,
        "blender_dir": cfg.get("blender_dir") or probe["blender_dir"],
        "executable_path": cfg.get("executable_path") or probe["executable_path"],
        "available": bool(probe["available"]),
        "version": probe["version"] or cfg.get("version"),
        "error": probe["error"],
        "export_format": export_fmt,
        "engine_import_dir": import_dir,
        "bridge_script_present": bridge_abs.is_file(),
        "bridge_script_path": BLENDER_BRIDGE_REL_PATH,
        "bridge_pending_inbox": len(list(inbox_abs.glob("*.json"))) if inbox_abs.is_dir() else 0,
        "bridge_completed_outbox": len(list(outbox_abs.glob("*.json"))) if outbox_abs.is_dir() else 0,
        "blend_files": blend_files,
        "script_files": script_files,
        "export_files": export_files,
        "imported_files": imported_files,
        "asset_docs_count": len(asset_docs),
        "asset_docs": asset_docs,
        "prompt_for_user_ptbr": (
            "Em qual pasta o Blender está instalado no seu computador? Informe com `gameforge blender configure --path \"<pasta>\"`."
            if needs_path
            else f"Blender configurado ({probe['version'] or cfg.get('executable_path')}). Importação alvo: `{import_dir}`."
        ),
    }


def _render_preset_geometry_code(preset: str, scale: float) -> str:
    s = max(0.05, float(scale))
    if preset == "character":
        return f"""# Personagem estilizado (origem nos pés em Z=0)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius={0.32 * s:.3f}, depth={0.9 * s:.3f}, location=(0, 0, {0.45 * s:.3f}))
torso = bpy.context.active_object
torso.name = "Hero_Torso"
assign_material(torso, mat_primary)

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius={0.28 * s:.3f}, location=(0, 0, {1.15 * s:.3f}))
head = bpy.context.active_object
head.name = "Hero_Head"
assign_material(head, mat_accent)

bpy.ops.mesh.primitive_cube_add(size={0.22 * s:.3f}, location=(0, {0.22 * s:.3f}, {1.16 * s:.3f}))
visor = bpy.context.active_object
visor.name = "Hero_Visor"
visor.scale = (1.1, 0.35, 0.45)
assign_material(visor, mat_primary)
created_objects = [torso, head, visor]
"""
    if preset == "enemy":
        return f"""# Inimigo estilizado com silhueta angular (origem em Z=0)
bpy.ops.mesh.primitive_cone_add(vertices=6, radius1={0.45 * s:.3f}, depth={1.1 * s:.3f}, location=(0, 0, {0.55 * s:.3f}))
body = bpy.context.active_object
body.name = "Enemy_Body"
assign_material(body, mat_primary)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius={0.24 * s:.3f}, location=(0, {0.26 * s:.3f}, {0.72 * s:.3f}))
eye = bpy.context.active_object
eye.name = "Enemy_Core"
assign_material(eye, mat_accent)
created_objects = [body, eye]
"""
    if preset == "weapon":
        return f"""# Arma estilizada (empunhadura + lâmina/cano)
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius={0.05 * s:.3f}, depth={0.35 * s:.3f}, location=(0, 0, {0.175 * s:.3f}))
grip = bpy.context.active_object
grip.name = "Weapon_Grip"
assign_material(grip, mat_accent)

bpy.ops.mesh.primitive_cube_add(size={0.18 * s:.3f}, location=(0, 0, {0.38 * s:.3f}))
guard = bpy.context.active_object
guard.name = "Weapon_Guard"
guard.scale = (1.6, 0.4, 0.25)
assign_material(guard, mat_accent)

bpy.ops.mesh.primitive_cube_add(size={0.14 * s:.3f}, location=(0, 0, {0.82 * s:.3f}))
blade = bpy.context.active_object
blade.name = "Weapon_Blade"
blade.scale = (0.65, 0.18, 5.2)
assign_material(blade, mat_primary)
created_objects = [grip, guard, blade]
"""
    if preset == "building":
        return f"""# Estrutura/Construção estilizada (origem na base Z=0)
bpy.ops.mesh.primitive_cube_add(size={1.6 * s:.3f}, location=(0, 0, {0.8 * s:.3f}))
base = bpy.context.active_object
base.name = "Building_Base"
assign_material(base, mat_primary)

bpy.ops.mesh.primitive_cone_add(vertices=4, radius1={1.35 * s:.3f}, depth={0.85 * s:.3f}, location=(0, 0, {2.02 * s:.3f}), rotation=(0, 0, 0.785398))
roof = bpy.context.active_object
roof.name = "Building_Roof"
assign_material(roof, mat_accent)
created_objects = [base, roof]
"""
    if preset == "environment":
        return f"""# Elemento de cenário (árvore/rocha estilizada, origem em Z=0)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius={0.18 * s:.3f}, depth={0.9 * s:.3f}, location=(0, 0, {0.45 * s:.3f}))
trunk = bpy.context.active_object
trunk.name = "Env_Trunk"
assign_material(trunk, mat_accent)

bpy.ops.mesh.primitive_cone_add(vertices=8, radius1={0.72 * s:.3f}, depth={1.4 * s:.3f}, location=(0, 0, {1.45 * s:.3f}))
canopy = bpy.context.active_object
canopy.name = "Env_Canopy"
assign_material(canopy, mat_primary)
created_objects = [trunk, canopy]
"""
    # prop ou custom
    return f"""# Prop/Objeto estilizado base (origem em Z=0)
bpy.ops.mesh.primitive_cube_add(size={0.8 * s:.3f}, location=(0, 0, {0.4 * s:.3f}))
prop_main = bpy.context.active_object
prop_main.name = "Prop_Main"
assign_material(prop_main, mat_primary)

bpy.ops.mesh.primitive_torus_add(major_radius={0.3 * s:.3f}, minor_radius={0.07 * s:.3f}, location=(0, 0, {0.82 * s:.3f}))
prop_trim = bpy.context.active_object
prop_trim.name = "Prop_Trim"
assign_material(prop_trim, mat_accent)
created_objects = [prop_main, prop_trim]
"""


def generate_blender_model_script(
    project_root: Path,
    slug: str,
    *,
    title: str | None = None,
    preset: str = "prop",
    style: str = "stylized",
    export_format: str | None = None,
    primary_color: str = "#4dabf7",
    accent_color: str = "#ffd43b",
    scale: float = 1.0,
    notes: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Gera script Blender (`bpy`) para criar/salvar `.blend` e exportar modelo/sprite + cria/atualiza `docs/assets/<slug>.md`."""
    clean_slug = _sanitize_slug(slug)
    clean_preset = preset.strip().lower()
    if clean_preset not in MODEL_PRESETS:
        raise InvalidPhaseError(
            f"Preset de modelo Blender desconhecido: `{preset}`.",
            suggestion=f"Use um preset válido: {', '.join(MODEL_PRESETS)}.",
        )

    state = load_state(project_root)
    cfg = state.blender_config or {}
    fmt = (export_format or cfg.get("export_format") or "glb").strip().lower()
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        raise InvalidPhaseError(
            f"Formato de exportação Blender inválido: `{fmt}`.",
            suggestion=f"Use um formato válido: {', '.join(SUPPORTED_EXPORT_FORMATS)}.",
        )

    script_rel = f"{BLENDER_SCRIPTS_DIR}/{clean_slug}.py"
    script_abs = safe_resolve_relative(project_root, script_rel)
    if script_abs.exists() and not overwrite:
        raise ArtifactAlreadyExistsError(
            f"O script Blender `{script_rel}` já existe.",
            suggestion="Use `--overwrite` para regenerar o script ou edite o arquivo diretamente.",
        )

    ext = EXPORT_EXT_BY_FORMAT[fmt]
    blend_rel = f"{BLENDER_MODELS_DIR}/{clean_slug}.blend"
    export_rel = f"{BLENDER_EXPORTS_DIR}/{clean_slug}{ext}"
    import_dir = str(cfg.get("engine_import_dir") or default_engine_import_dir(state.selected_engine, fmt))

    rgba_primary = _parse_hex_rgba(primary_color, (0.3, 0.67, 0.97))
    rgba_accent = _parse_hex_rgba(accent_color, (1.0, 0.83, 0.23))
    geometry_code = _render_preset_geometry_code(clean_preset, scale)
    display_title = (title or clean_slug.replace("-", " ").title()).strip()

    if fmt == "fbx":
        export_block = """bpy.ops.export_scene.fbx(
    filepath=str(EXPORT_PATH),
    use_selection=False,
    apply_scale_options="FBX_SCALE_ALL",
)"""
    elif fmt == "obj":
        export_block = """bpy.ops.wm.obj_export(filepath=str(EXPORT_PATH))"""
    elif fmt == "png_sprite":
        export_block = """# Render ortográfico 2D com fundo transparente para jogos 2D (Unity 2D / GameMaker / Godot 2D)
bpy.ops.object.light_add(type="SUN", location=(4.0, -4.0, 6.0))
sun = bpy.context.active_object
sun.data.energy = 3.2

bpy.ops.object.camera_add(location=(0.0, -4.5, 1.0), rotation=(1.5708, 0.0, 0.0))
cam = bpy.context.active_object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.6
bpy.context.scene.camera = cam
bpy.context.scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "RenderSettings") else "BLENDER_EEVEE"
try:
    bpy.context.scene.render.engine = "BLENDER_EEVEE_NEXT"
except Exception:
    bpy.context.scene.render.engine = "BLENDER_EEVEE"
bpy.context.scene.render.resolution_x = 512
bpy.context.scene.render.resolution_y = 512
bpy.context.scene.render.film_transparent = True
bpy.context.scene.render.image_settings.file_format = "PNG"
bpy.context.scene.render.filepath = str(EXPORT_PATH)
bpy.ops.render.render(write_still=True)"""
    else:
        export_block = """bpy.ops.export_scene.gltf(
    filepath=str(EXPORT_PATH),
    export_format="GLB",
    use_selection=False,
)"""

    script_content = f'''"""Script Blender gerado pelo GameForge para o asset `{display_title}` ({clean_slug}).

Preset: {clean_preset} | Estilo: {style} | Formato: {fmt}
Notas: {(notes or "Personalize a malha e materiais conforme o MD docs/assets/" + clean_slug + ".md")}
Execute com: blender --background --python {script_rel}
"""

from __future__ import annotations

from pathlib import Path
import bpy  # type: ignore

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BLEND_PATH = PROJECT_ROOT / "{blend_rel}"
EXPORT_PATH = PROJECT_ROOT / "{export_rel}"


def make_material(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def assign_material(obj, mat) -> None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def build_asset() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_primary = make_material("Mat_{clean_slug}_Primary", {rgba_primary}, roughness=0.4)
    mat_accent = make_material("Mat_{clean_slug}_Accent", {rgba_accent}, roughness=0.35)

{chr(10).join("    " + ln if ln.strip() else "" for ln in geometry_code.splitlines())}

    # Aplica transformações e shading suave
    for obj in created_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = created_objects[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    EXPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    {chr(10).join("    " + ln if idx > 0 and ln.strip() else ln for idx, ln in enumerate(export_block.splitlines()))}
    print(f"[GameForge Blender] Salvo em {{BLEND_PATH}} e exportado em {{EXPORT_PATH}}")


if __name__ == "__main__":
    build_asset()
'''

    atomic_write_text(script_abs, script_content)

    # Documenta automaticamente o asset no Hub Vivo (`docs/assets/<slug>.md`)
    doc_rel = f"docs/assets/{clean_slug}.md"
    doc_abs = safe_resolve_relative(project_root, doc_rel)
    if not doc_abs.is_file():
        create_hub_doc(
            project_root,
            "asset",
            clean_slug,
            display_title,
            summary=(
                f"Modelo `{clean_preset}` ({style}) criado via Blender -> `{export_rel}` -> `{import_dir}/`."
                + (f" {notes}" if notes else "")
            ),
            set_active=True,
        )

    update_hub_doc(
        project_root,
        "asset",
        clean_slug,
        status="in_progress",
        done_items=[f"Script Blender gerado em `{script_rel}` (preset `{clean_preset}`, formato `{fmt}`)"],
        todo_items=[
            f"Executar script no Blender para gerar `{blend_rel}` e `{export_rel}`",
            f"Importar `{export_rel}` para `{import_dir}/` e validar visualmente na engine",
        ],
        note=f"Script bpy gerado (`{script_rel}`) com destino `{import_dir}/{clean_slug}{ext}`.",
        set_active=True,
    )

    return {
        "slug": clean_slug,
        "title": display_title,
        "preset": clean_preset,
        "export_format": fmt,
        "script_path": script_rel,
        "blend_path": blend_rel,
        "export_path": export_rel,
        "target_import_dir": import_dir,
        "doc_path": doc_rel,
    }


def run_blender_script(
    project_root: Path,
    script_path: str,
    *,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Executa um script `.py` no Blender configurado em modo headless (`--background --python`)."""
    state = load_state(project_root)
    cfg = state.blender_config or {}
    configured_target = cfg.get("executable_path") or cfg.get("blender_dir")
    probe = resolve_blender_executable(configured_target or "auto")
    if not probe["available"] or not probe["executable_path"]:
        raise GameForgeError(
            "Blender não está configurado ou não foi encontrado neste computador.",
            suggestion='Pergunte ao usuário em qual pasta o Blender está instalado e rode `gameforge blender configure --path "<pasta-do-blender>"`.',
        )

    abs_script = safe_resolve_relative(project_root, script_path)
    if not abs_script.is_file():
        raise InvalidPhaseError(
            f"Script Blender não encontrado: `{script_path}`.",
            suggestion="Gere o script primeiro com `gameforge blender create-script <slug> --title \"...\"`.",
        )

    cmd = [probe["executable_path"], "--background", "--python", str(abs_script)]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise GameForgeIOError(
            f"Timeout ({timeout_s}s) ao executar Blender para `{script_path}`.",
            suggestion="Verifique se o script Blender não entrou em loop ou aumente o tempo de execução.",
        ) from exc
    except OSError as exc:
        raise GameForgeIOError(
            f"Falha ao executar Blender (`{probe['executable_path']}`): {exc}",
            suggestion="Confira a pasta do Blender com `gameforge blender status`.",
        ) from exc

    return {
        "executable": probe["executable_path"],
        "script_path": normalize_relative_posix(project_root, script_path),
        "returncode": proc.returncode,
        "success": proc.returncode == 0,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def _queue_unity_refresh_if_applicable(project_root: Path, imported_rel_path: str) -> str | None:
    inbox_abs = safe_resolve_relative(project_root, f"{GAMEFORGE_DIR_NAME}/mcp/unity-bridge/inbox")
    outbox_abs = safe_resolve_relative(project_root, f"{GAMEFORGE_DIR_NAME}/mcp/unity-bridge/outbox")
    inbox_abs.mkdir(parents=True, exist_ok=True)
    outbox_abs.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    cmd_id = f"cmd-{stamp}"
    payload = {
        "command_id": cmd_id,
        "engine": "unity",
        "action": "refresh_assets",
        "params": {"imported_asset": imported_rel_path},
        "queued_at": utc_local_now_iso(),
    }
    rel_file = f"{GAMEFORGE_DIR_NAME}/mcp/unity-bridge/inbox/{cmd_id}.json"
    atomic_write_json(safe_resolve_relative(project_root, rel_file), payload)
    return cmd_id


def import_asset_to_engine(
    project_root: Path,
    slug: str,
    *,
    source_path: str | None = None,
    export_format: str | None = None,
    engine: str | None = None,
    queue_engine_refresh: bool = True,
) -> dict[str, Any]:
    """Importa asset exportado do Blender para a pasta da engine ativa, atualiza `docs/assets/<slug>.md` e dispara refresh."""
    clean_slug = _sanitize_slug(slug)
    state = load_state(project_root)
    cfg = state.blender_config or {}
    target_engine = (engine or state.selected_engine or "custom").strip().lower()

    resolved_src: Path | None = None
    used_fmt = (export_format or cfg.get("export_format") or "glb").strip().lower()

    if source_path and source_path.strip():
        resolved_src = safe_resolve_relative(project_root, source_path.strip())
        if resolved_src.suffix.lower() == ".png":
            used_fmt = "png_sprite"
        elif resolved_src.suffix.lower() in (".glb", ".fbx", ".obj"):
            used_fmt = resolved_src.suffix.lower().lstrip(".")
    else:
        # Procura arquivo exportado pelo slug em assets/blender/exports/
        candidates = [EXPORT_EXT_BY_FORMAT.get(used_fmt, ".glb"), ".glb", ".fbx", ".obj", ".png"]
        for ext in candidates:
            cand = safe_resolve_relative(project_root, f"{BLENDER_EXPORTS_DIR}/{clean_slug}{ext}")
            if cand.is_file():
                resolved_src = cand
                used_fmt = "png_sprite" if ext == ".png" else ext.lstrip(".")
                break

    if resolved_src is None or not resolved_src.is_file():
        raise InvalidPhaseError(
            f"Arquivo exportado do Blender para `{clean_slug}` não encontrado.",
            suggestion=(
                f"Exporte o modelo em `{BLENDER_EXPORTS_DIR}/{clean_slug}.glb` (ou `.fbx`/`.png`) "
                "ou informe `--source <caminho-relativo>`."
            ),
        )

    import_dir = (
        str(cfg["engine_import_dir"])
        if cfg.get("engine_import_dir") and engine is None and used_fmt == cfg.get("export_format")
        else default_engine_import_dir(target_engine, used_fmt)
    )
    dest_rel = f"{import_dir}/{resolved_src.name}"
    dest_abs = safe_resolve_relative(project_root, dest_rel)
    dest_abs.parent.mkdir(parents=True, exist_ok=True)

    # Cópia atômica via arquivo temporário na mesma pasta
    tmp_path = dest_abs.with_name(f".{dest_abs.name}.tmp")
    try:
        shutil.copy2(resolved_src, tmp_path)
        os.replace(tmp_path, dest_abs)
    except OSError as exc:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise GameForgeIOError(
            f"Falha ao copiar asset para `{dest_rel}`: {exc}",
            suggestion="Verifique permissões de escrita na pasta da engine.",
        ) from exc

    normalized_dest = normalize_relative_posix(project_root, dest_rel)
    normalized_src = normalize_relative_posix(project_root, str(resolved_src.relative_to(project_root.resolve())))

    # Garante e atualiza MD do asset em docs/assets/<slug>.md
    doc_rel = f"docs/assets/{clean_slug}.md"
    if not safe_resolve_relative(project_root, doc_rel).is_file():
        create_hub_doc(
            project_root,
            "asset",
            clean_slug,
            clean_slug.replace("-", " ").title(),
            summary=f"Asset importado do Blender para `{normalized_dest}` ({target_engine}).",
            set_active=True,
        )

    update_hub_doc(
        project_root,
        "asset",
        clean_slug,
        status="in_progress",
        done_items=[f"Importado para `{normalized_dest}` na engine `{target_engine}` (origem: `{normalized_src}`)"],
        todo_items=[f"Validar visual, escala e iluminação de `{normalized_dest}` na engine e aprovar"],
        note=f"Asset `{clean_slug}` importado em `{normalized_dest}`.",
        set_active=True,
    )

    queued_cmd_id: str | None = None
    if queue_engine_refresh and target_engine == "unity":
        queued_cmd_id = _queue_unity_refresh_if_applicable(project_root, normalized_dest)

    return {
        "imported": True,
        "slug": clean_slug,
        "engine": target_engine,
        "source_path": normalized_src,
        "imported_path": normalized_dest,
        "doc_path": doc_rel,
        "unity_refresh_command_id": queued_cmd_id,
    }


def get_asset_orchestration_plan(project_root: Path) -> dict[str, Any]:
    """Retorna o próximo passo guiado da orquestração Blender -> MDs de Assets -> Engine."""
    status = get_blender_status(project_root)
    engine = status["selected_engine"] or "engine-nao-definida"

    if status["needs_blender_path"]:
        return {
            "stage": "configure_blender_path",
            "ready": False,
            "selected_engine": engine,
            "question_for_user_ptbr": "Em qual pasta o Blender está instalado no seu computador?",
            "recommended_command": 'gameforge blender configure --path "<pasta-do-blender>"',
            "next_steps": [
                "Perguntar ao usuário a pasta de instalação do Blender.",
                "Rodar `gameforge blender configure --path \"<pasta>\"` e `gameforge mcp init --engine blender --install-bridge`.",
                "Perguntar qual modelo/asset criar primeiro e documentar em `docs/assets/<slug>.md`.",
            ],
        }

    asset_docs = status["asset_docs"]
    in_progress = [d for d in asset_docs if d["status"] in ("planned", "in_progress")]

    if not asset_docs:
        return {
            "stage": "plan_first_asset",
            "ready": True,
            "selected_engine": engine,
            "question_for_user_ptbr": (
                "Qual modelo ou asset visual vamos criar primeiro no Blender "
                "(ex.: personagem principal, inimigo, cenário, prop ou sprite 2D)?"
            ),
            "recommended_command": 'gameforge blender create-script heroi-principal --title "Herói Principal" --preset character',
            "next_steps": [
                "Alinhar estilo visual, proporções, cores e formato (`glb`/`fbx`/`png_sprite`) com o usuário.",
                "Criar o MD em `docs/assets/<slug>.md` + script Blender com `gameforge blender create-script`.",
                "Rodar no Blender (`gameforge blender run-script`) e importar na engine (`gameforge blender import <slug>`).",
            ],
        }

    if in_progress:
        focus = in_progress[0]
        return {
            "stage": "build_or_review_asset",
            "ready": True,
            "selected_engine": engine,
            "active_asset": focus,
            "question_for_user_ptbr": (
                f"Estamos trabalhando no asset `{focus['title']}` (`{focus['path']}`). "
                "Quer ajustar o modelo no Blender, importar para a engine ou aprovar para seguir ao próximo?"
            ),
            "recommended_command": f"gameforge blender import {focus['slug']}",
            "next_steps": [
                f"Revisar `{focus['path']}` ({focus['done_count']} feito(s), {focus['todo_count']} pendente(s)).",
                f"Rodar/ajustar no Blender e importar em `{status['engine_import_dir']}`.",
                f"Após aprovação visual na engine `{engine}`, marcar `--status done` em `docs/assets/{focus['slug']}.md`.",
            ],
        }

    return {
        "stage": "next_asset",
        "ready": True,
        "selected_engine": engine,
        "question_for_user_ptbr": "Todos os assets atuais estão aprovados! Qual é o próximo modelo que vamos criar no Blender?",
        "recommended_command": 'gameforge hub create asset <slug> --title "<Nome do Modelo>" --active',
        "next_steps": [
            "Escolher o próximo modelo com o usuário (personagem, inimigo, cenário, prop).",
            "Documentar em `docs/assets/<slug>.md`, gerar no Blender e importar para a engine.",
        ],
    }
