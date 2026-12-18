"""Orquestração profissional Blender (Art Bible, bmesh/PBR, modos procedural/hybrid/copilot, turnaround 4 ângulos, QA técnico e importação)."""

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
BLENDER_PREVIEWS_DIR = "assets/blender/previews"
BLENDER_REPORTS_DIR = "assets/blender/reports"
BLENDER_REFERENCES_DIR = "assets/blender/references"
BLENDER_BRIDGE_REL_PATH = "assets/blender/gameforge_blender_bridge.py"
BLENDER_BRIDGE_QUEUE_REL = f"{GAMEFORGE_DIR_NAME}/mcp/blender-bridge"
ART_BIBLE_REL_PATH = "docs/assets/ART_BIBLE.md"

SUPPORTED_EXPORT_FORMATS: tuple[str, ...] = ("glb", "fbx", "obj", "png_sprite")
EXPORT_EXT_BY_FORMAT: dict[str, str] = {
    "glb": ".glb",
    "fbx": ".fbx",
    "obj": ".obj",
    "png_sprite": ".png",
}
MODEL_PRESETS: tuple[str, ...] = ("character", "enemy", "prop", "weapon", "building", "environment", "custom")
WORKFLOW_MODES: tuple[str, ...] = ("procedural", "hybrid", "copilot")
ART_STYLES: tuple[str, ...] = (
    "stylized",
    "low-poly",
    "hand-painted",
    "realistic-pbr",
    "ps1-retro",
    "cel-shading",
)
TURNAROUND_VIEWS: tuple[str, ...] = ("front", "side", "back", "three_quarter")

DEFAULT_POLY_BUDGETS: dict[str, int] = {
    "character": 20000,
    "enemy": 12000,
    "weapon": 4000,
    "building": 15000,
    "environment": 8000,
    "prop": 3000,
    "custom": 10000,
}

DEFAULT_TARGET_HEIGHTS: dict[str, float] = {
    "character": 1.80,
    "enemy": 1.70,
    "weapon": 1.05,
    "building": 3.60,
    "environment": 2.80,
    "prop": 0.90,
    "custom": 1.20,
}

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


def _collider_prefix_for_engine(selected_engine: str | None) -> str:
    eng = (selected_engine or "").strip().lower()
    if eng == "unreal-5.9":
        return "UCX_"
    return "COL_"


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


def init_art_bible(
    project_root: Path,
    *,
    style: str = "stylized",
    camera: str = "3rd-person",
    primary_color: str = "#4dabf7",
    accent_color: str = "#ffd43b",
    secondary_color: str = "#2b3a4a",
    default_workflow: str = "procedural",
    reference_notes: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Cria `docs/assets/ART_BIBLE.md` com direção visual, poly budgets, PBR, escala e fluxo 3D profissional."""
    clean_style = style.strip().lower() or "stylized"
    clean_workflow = default_workflow.strip().lower() or "procedural"
    if clean_workflow not in WORKFLOW_MODES:
        raise InvalidPhaseError(
            f"Modo de fluxo 3D inválido: `{default_workflow}`.",
            suggestion=f"Use um modo válido: {', '.join(WORKFLOW_MODES)}.",
        )

    state = load_state(project_root)
    bible_abs = safe_resolve_relative(project_root, ART_BIBLE_REL_PATH)
    if bible_abs.exists() and not overwrite:
        raise ArtifactAlreadyExistsError(
            f"A Art Bible `{ART_BIBLE_REL_PATH}` já existe e não foi sobrescrita.",
            suggestion="Use `--overwrite` para regenerar ou edite `docs/assets/ART_BIBLE.md` diretamente.",
        )

    now = utc_local_now_iso()
    engine_label = state.selected_engine or "independente de engine"
    ref_text = (
        reference_notes.strip()
        if reference_notes and reference_notes.strip()
        else "Salve folhas de referência (frente/lado) em `assets/blender/references/<slug>_front.png` antes de modelar personagens ou props-chave."
    )

    content = f"""# Art Bible & Padrão Técnico de Modelagem: {state.project_name}

> Direção visual oficial do GameForge | Engine: `{engine_label}` | Atualizado em {now}

## 1. Direção Artística & Paleta

- **Estilo Visual:** `{clean_style}` (opções recomendadas: `{", ".join(ART_STYLES)}`)
- **Câmera / Leitura:** `{camera}`
- **Fluxo 3D Padrão:** `{clean_workflow}` (`procedural` = bmesh/modificadores/PBR; `hybrid` = Concept -> Image-to-3D/base mesh -> acabamento Blender; `copilot` = blockout + referências para escultura manual guiada)
- **Paleta Base:** Primária `{primary_color}` | Secundária `{secondary_color}` | Destaque/Emissão `{accent_color}`
- **Referências Visuais:** {ref_text}

## 2. Padrões Técnicos Obrigatórios (Game-Ready)

- **Escala Real:** `1 unidade Blender = 1.0 metro` (personagem humanoide médio: `1.80m`).
- **Pivô / Origem:** centralizado em `X=0, Y=0` com os pés/base apoiados em `Z=0`.
- **Transformações:** `Rotation` e `Scale` sempre aplicados (`1.0, 1.0, 1.0`) antes da exportação.
- **Topologia & UV:** sem normais invertidas, evitar N-gons em áreas deformáveis, UV Unwrap limpo obrigatório (`Smart UV` ou manual) e `texel density` coerente.
- **Materiais PBR:** usar `Principled BSDF` com variação de `Roughness`, `Metallic`, `Bump/Normal` e `Ambient Occlusion` — evitar cores chapadas de protótipo na entrega final.
- **Otimização:** gerar `LOD1` (50%) / `LOD2` (25%) e malha de colisão simplificada (`{_collider_prefix_for_engine(state.selected_engine)}<slug>`) para props/cenários críticos.

## 3. Orçamento de Polígonos (Poly Budget Padrão)

| Categoria (`preset`) | Altura Alvo | Teto de Triângulos (`LOD0`) | Fluxo Recomendado |
|----------------------|-------------|-----------------------------|-------------------|
| `character` | `1.80m` | `<= {DEFAULT_POLY_BUDGETS['character']:,}` | `hybrid` (Image-to-3D + acabamento Blender) ou `procedural` estilizado |
| `enemy` | `1.70m` | `<= {DEFAULT_POLY_BUDGETS['enemy']:,}` | `hybrid` ou `procedural` |
| `weapon` | `1.05m` | `<= {DEFAULT_POLY_BUDGETS['weapon']:,}` | `procedural` (bmesh + bevel + PBR metálico) |
| `building` | `3.60m` | `<= {DEFAULT_POLY_BUDGETS['building']:,}` | `procedural` modular + colisores |
| `environment` | `2.80m` | `<= {DEFAULT_POLY_BUDGETS['environment']:,}` | `procedural` + LODs |
| `prop` | `0.90m` | `<= {DEFAULT_POLY_BUDGETS['prop']:,}` | `procedural` ou `copilot` |

## 4. Loop de Qualidade Obrigatório (Antes de Importar na Engine)

1. **Referência & Spec:** documentar o asset em `docs/assets/<slug>.md` com o estilo e detalhes que o usuário quer.
2. **Modelagem / Acabamento:** executar script `bpy` no Blender (`procedural`, `hybrid` ou `copilot`).
3. **Revisão Visual (Turnaround 4 Ângulos):** gerar e inspecionar visualmente `assets/blender/previews/<slug>_front.png`, `_side.png`, `_back.png` e `_three_quarter.png` (`gameforge blender preview <slug>`). Ajustar e repetir até o usuário aprovar.
4. **QA Técnico Automático:** rodar `gameforge blender qa <slug>` e garantir `passed: true` (triângulos dentro do budget, UV presente, escala aplicada, pivô em `Z=0`).
5. **Importação & Validação na Engine:** rodar `gameforge blender import <slug>` e validar escala/iluminação dentro da engine ativa.
"""
    atomic_write_text(bible_abs, content)
    safe_resolve_relative(project_root, BLENDER_REFERENCES_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_PREVIEWS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_REPORTS_DIR).mkdir(parents=True, exist_ok=True)

    state.artifacts["art-bible"] = ART_BIBLE_REL_PATH
    cfg = dict(state.blender_config or {})
    cfg["art_bible_path"] = ART_BIBLE_REL_PATH
    cfg["art_style"] = clean_style
    cfg["default_workflow"] = clean_workflow
    cfg["palette"] = {
        "primary": primary_color,
        "secondary": secondary_color,
        "accent": accent_color,
    }
    state.blender_config = cfg
    state.updated_at = now
    save_state(project_root, state)
    refresh_game_index_if_present(project_root)

    return {
        "path": ART_BIBLE_REL_PATH,
        "style": clean_style,
        "camera": camera,
        "default_workflow": clean_workflow,
        "palette": cfg["palette"],
        "references_dir": BLENDER_REFERENCES_DIR,
        "previews_dir": BLENDER_PREVIEWS_DIR,
        "reports_dir": BLENDER_REPORTS_DIR,
    }


def build_blender_bridge_script() -> str:
    """Retorna o script Python de ponte do Editor Blender (`assets/blender/gameforge_blender_bridge.py`)."""
    return '''"""Ponte do Editor Blender para o servidor MCP do GameForge (`gameforge mcp serve --engine blender`).

Como ativar no Blender:
1. Abra o Blender (3.6+ / 4.x) e vá em Scripting -> Open -> `assets/blender/gameforge_blender_bridge.py` -> Run Script,
   ou execute pela linha de comando: `blender --python assets/blender/gameforge_blender_bridge.py`.
2. A ponte monitora `.gameforge/mcp/blender-bridge/inbox/*.json` via `bpy.app.timers` e grava respostas em `outbox/`.
Ações suportadas: `run_script`, `export_active`, `render_preview`, `render_turnaround`, `inspect_mesh_qa`, `list_objects`.
"""

from __future__ import annotations

import json
import math
import runpy
from pathlib import Path

_TIMER_REGISTERED = False


def _resolve_project_root(explicit_root: str | Path | None = None) -> Path:
    if explicit_root:
        return Path(explicit_root).resolve()
    return Path(__file__).resolve().parents[2]


def _collect_live_mesh_qa(bpy_mod, poly_budget: int = 10000) -> dict:
    import bmesh  # type: ignore
    from mathutils import Vector  # type: ignore

    mesh_objs = [o for o in bpy_mod.data.objects if o.type == "MESH" and not o.name.startswith(("COL_", "UCX_"))]
    tris = 0
    verts = 0
    polys = 0
    ngons = 0
    non_manifold = 0
    has_uv = True if mesh_objs else False
    unapplied_scale = []
    min_z = None
    min_co = [float("inf"), float("inf"), float("inf")]
    max_co = [float("-inf"), float("-inf"), float("-inf")]
    mats = set()

    for obj in mesh_objs:
        if any(abs(s - 1.0) > 1e-3 for s in obj.scale):
            unapplied_scale.append(obj.name)
        if not obj.data.uv_layers:
            has_uv = False
        for m in obj.data.materials:
            if m is not None:
                mats.add(m.name)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        verts += len(bm.verts)
        polys += len(bm.faces)
        for f in bm.faces:
            n = len(f.verts)
            tris += max(0, n - 2)
            if n > 4:
                ngons += 1
        for e in bm.edges:
            if not e.is_manifold:
                non_manifold += 1
        bm.free()
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            for idx in range(3):
                min_co[idx] = min(min_co[idx], float(w[idx]))
                max_co[idx] = max(max_co[idx], float(w[idx]))
            min_z = float(w.z) if min_z is None else min(min_z, float(w.z))

    dims = (
        {"x": round(max_co[0] - min_co[0], 4), "y": round(max_co[1] - min_co[1], 4), "z": round(max_co[2] - min_co[2], 4)}
        if mesh_objs
        else {"x": 0.0, "y": 0.0, "z": 0.0}
    )
    return {
        "object_count": len(mesh_objs),
        "triangle_count": tris,
        "vertex_count": verts,
        "polygon_count": polys,
        "ngon_count": ngons,
        "non_manifold_edges": non_manifold,
        "has_uv_map": has_uv,
        "unapplied_scale_objects": unapplied_scale,
        "pivot_min_z": round(min_z, 4) if min_z is not None else 0.0,
        "pivot_at_ground_z0": (min_z is not None and abs(min_z) <= 0.05),
        "dimensions_meters": dims,
        "material_count": len(mats),
        "poly_budget": poly_budget,
    }


def _render_live_turnaround(bpy_mod, out_dir: Path, slug: str, resolution: int = 768) -> list[str]:
    from mathutils import Vector  # type: ignore

    out_dir.mkdir(parents=True, exist_ok=True)
    mesh_objs = [o for o in bpy_mod.data.objects if o.type == "MESH" and not o.name.startswith(("COL_", "UCX_"))]
    center = Vector((0.0, 0.0, 0.9))
    radius = 1.5
    if mesh_objs:
        min_v = Vector((float("inf"), float("inf"), float("inf")))
        max_v = Vector((float("-inf"), float("-inf"), float("-inf")))
        for obj in mesh_objs:
            for c in obj.bound_box:
                w = obj.matrix_world @ Vector(c)
                min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
                max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
        center = (min_v + max_v) * 0.5
        radius = max(0.5, (max_v - min_v).length * 0.65)

    cam_data = bpy_mod.data.cameras.new("GF_TurnaroundCam")
    cam_obj = bpy_mod.data.objects.new("GF_TurnaroundCam", cam_data)
    bpy_mod.context.collection.objects.link(cam_obj)
    prev_cam = bpy_mod.context.scene.camera
    bpy_mod.context.scene.camera = cam_obj
    bpy_mod.context.scene.render.resolution_x = resolution
    bpy_mod.context.scene.render.resolution_y = resolution
    bpy_mod.context.scene.render.film_transparent = True
    bpy_mod.context.scene.render.image_settings.file_format = "PNG"

    dist = radius * 2.4
    angles = {
        "front": Vector((0.0, -dist, 0.0)),
        "side": Vector((dist, 0.0, 0.0)),
        "back": Vector((0.0, dist, 0.0)),
        "three_quarter": Vector((dist * 0.72, -dist * 0.72, dist * 0.35)),
    }
    rendered = []
    for view_name, offset in angles.items():
        cam_obj.location = center + offset
        direction = center - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        out_path = out_dir / f"{slug}_{view_name}.png"
        bpy_mod.context.scene.render.filepath = str(out_path)
        bpy_mod.ops.render.render(write_still=True)
        rendered.append(str(out_path))

    bpy_mod.context.scene.camera = prev_cam
    bpy_mod.data.objects.remove(cam_obj, do_unlink=True)
    bpy_mod.data.cameras.remove(cam_data, do_unlink=True)
    return rendered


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
                elif action == "render_turnaround":
                    slug = str(params.get("slug", "active-model")).strip() or "active-model"
                    res_px = int(params.get("resolution", 768))
                    paths = _render_live_turnaround(bpy, root / "assets" / "blender" / "previews", slug, res_px)
                    result["rendered_views"] = paths
                elif action == "inspect_mesh_qa":
                    budget = int(params.get("poly_budget", 10000))
                    qa_data = _collect_live_mesh_qa(bpy, poly_budget=budget)
                    slug = str(params.get("slug", "")).strip()
                    if slug:
                        rep_dir = root / "assets" / "blender" / "reports"
                        rep_dir.mkdir(parents=True, exist_ok=True)
                        (rep_dir / f"{slug}_qa.json").write_text(json.dumps(qa_data, indent=2), encoding="utf-8")
                    result["qa_metrics"] = qa_data
                else:
                    result["status"] = "unsupported_action"
                    result["detail"] = "Acao nao reconhecida (use run_script, export_active, render_preview, render_turnaround, inspect_mesh_qa ou list_objects)"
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
    """Grava `assets/blender/gameforge_blender_bridge.py` e garante pastas da fila MCP e previews/reports."""
    bridge_abs = safe_resolve_relative(project_root, BLENDER_BRIDGE_REL_PATH)
    if bridge_abs.exists() and not force:
        existed = True
    else:
        atomic_write_text(bridge_abs, build_blender_bridge_script())
        existed = False

    safe_resolve_relative(project_root, BLENDER_MODELS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_SCRIPTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_EXPORTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_PREVIEWS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_REPORTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_REFERENCES_DIR).mkdir(parents=True, exist_ok=True)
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
    final_import_dir = normalize_relative_posix(project_root, final_import_dir)
    final_models_dir = normalize_relative_posix(project_root, final_models_dir)

    safe_resolve_relative(project_root, final_models_dir).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_SCRIPTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_EXPORTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_PREVIEWS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_REPORTS_DIR).mkdir(parents=True, exist_ok=True)
    safe_resolve_relative(project_root, BLENDER_REFERENCES_DIR).mkdir(parents=True, exist_ok=True)

    now = utc_local_now_iso()
    current.update(
        {
            "blender_dir": probe["blender_dir"],
            "executable_path": probe["executable_path"],
            "available": bool(probe["available"]),
            "version": probe["version"],
            "export_format": fmt,
            "models_source_dir": final_models_dir,
            "engine_import_dir": final_import_dir,
            "updated_at": now,
        }
    )
    state.blender_config = current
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
            "Blender pronto! Defina a Art Bible (`gameforge blender art-bible`) e escolha o primeiro modelo para criar, revisar em 4 ângulos e importar na engine."
            if probe["available"]
            else "Informe a pasta onde o Blender está instalado usando `gameforge blender configure --path \"<pasta-do-blender>\"`."
        ),
    }


def get_blender_status(project_root: Path) -> dict[str, Any]:
    """Retorna o status completo da integração Blender, Art Bible, previews, QA reports, arquivos e MDs de assets."""
    state = load_state(project_root)
    cfg = dict(state.blender_config or {})
    configured_target = cfg.get("executable_path") or cfg.get("blender_dir")
    probe = resolve_blender_executable(configured_target or "auto")

    export_fmt = str(cfg.get("export_format") or "glb")
    import_dir = str(cfg.get("engine_import_dir") or default_engine_import_dir(state.selected_engine, export_fmt))

    models_dir = safe_resolve_relative(project_root, str(cfg.get("models_source_dir") or BLENDER_MODELS_DIR))
    scripts_dir = safe_resolve_relative(project_root, BLENDER_SCRIPTS_DIR)
    exports_dir = safe_resolve_relative(project_root, BLENDER_EXPORTS_DIR)
    previews_dir = safe_resolve_relative(project_root, BLENDER_PREVIEWS_DIR)
    reports_dir = safe_resolve_relative(project_root, BLENDER_REPORTS_DIR)
    references_dir = safe_resolve_relative(project_root, BLENDER_REFERENCES_DIR)
    import_abs = safe_resolve_relative(project_root, import_dir)
    bridge_abs = safe_resolve_relative(project_root, BLENDER_BRIDGE_REL_PATH)
    art_bible_abs = safe_resolve_relative(project_root, ART_BIBLE_REL_PATH)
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
    preview_files = (
        sorted(p.relative_to(root_resolved).as_posix() for p in previews_dir.rglob("*.png") if p.is_file())
        if previews_dir.is_dir()
        else []
    )
    qa_report_files = (
        sorted(p.relative_to(root_resolved).as_posix() for p in reports_dir.rglob("*_qa.json") if p.is_file())
        if reports_dir.is_dir()
        else []
    )
    reference_files = (
        sorted(p.relative_to(root_resolved).as_posix() for p in references_dir.rglob("*") if p.is_file())
        if references_dir.is_dir()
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
        "art_bible_present": art_bible_abs.is_file(),
        "art_bible_path": ART_BIBLE_REL_PATH,
        "art_style": cfg.get("art_style"),
        "default_workflow": cfg.get("default_workflow", "procedural"),
        "bridge_script_present": bridge_abs.is_file(),
        "bridge_script_path": BLENDER_BRIDGE_REL_PATH,
        "bridge_pending_inbox": len(list(inbox_abs.glob("*.json"))) if inbox_abs.is_dir() else 0,
        "bridge_completed_outbox": len(list(outbox_abs.glob("*.json"))) if outbox_abs.is_dir() else 0,
        "blend_files": blend_files,
        "script_files": script_files,
        "export_files": export_files,
        "preview_files": preview_files,
        "qa_report_files": qa_report_files,
        "reference_files": reference_files,
        "imported_files": imported_files,
        "asset_docs_count": len(asset_docs),
        "asset_docs": asset_docs,
        "prompt_for_user_ptbr": (
            "Em qual pasta o Blender está instalado no seu computador? Informe com `gameforge blender configure --path \"<pasta>\"`."
            if needs_path
            else f"Blender configurado ({probe['version'] or cfg.get('executable_path')}). Importação alvo: `{import_dir}`."
        ),
    }


def _render_pbr_and_mesh_helpers() -> str:
    """Helpers bpy de produção: shaders PBR procedurais com ruído/bump, bmesh, Bevel, UV Unwrap, LODs, colisor, turnaround e QA."""
    return '''def make_pbr_material(
    name: str,
    rgba: tuple[float, float, float, float],
    *,
    roughness: float = 0.45,
    metallic: float = 0.0,
    noise_scale: float = 12.0,
    bump_strength: float = 0.08,
    emission_rgba: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
):
    """Cria material PBR procedural com Principled BSDF + variação de cor/rugosidade + micro-bump."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return mat

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # Variação sutil de Base Color para evitar visual plástico chapado
    darker = (max(0.0, rgba[0] * 0.78), max(0.0, rgba[1] * 0.78), max(0.0, rgba[2] * 0.78), 1.0)
    try:
        mix_node = nt.nodes.new("ShaderNodeMix")
        mix_node.data_type = "RGBA"
        mix_node.inputs["Factor"].default_value = 0.35
        mix_node.inputs[6].default_value = darker
        mix_node.inputs[7].default_value = rgba
        nt.links.new(noise.outputs["Fac"], mix_node.inputs["Factor"])
        nt.links.new(mix_node.outputs[2], bsdf.inputs["Base Color"])
    except Exception:
        bsdf.inputs["Base Color"].default_value = rgba

    # Variação de Roughness via Map Range
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = max(0.05, roughness - 0.14)
    map_r.inputs["To Max"].default_value = min(0.98, roughness + 0.14)
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic

    # Micro-bump sutil para capturar luz nas arestas e superfícies
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    if "Normal" in bsdf.inputs:
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission_rgba is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_rgba
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission_rgba
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def assign_material(obj, mat) -> None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_bevel_and_smooth(obj, *, width: float = 0.015, segments: int = 2, smooth: bool = True) -> None:
    """Aplica Bevel não-destrutivo e sombreamento suave/weighted para acabamento profissional."""
    mod = obj.modifiers.new(name="GF_Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = 0.5236  # 30 graus
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True


def create_tapered_prism_bmesh(
    name: str,
    *,
    bottom_rx: float,
    bottom_ry: float,
    top_rx: float,
    top_ry: float,
    height: float,
    segments: int = 8,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat=None,
):
    """Cria malha limpa com `bmesh` (tronco de prisma/cilindro cônico com topos fechados)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bottom_verts = []
    top_verts = []
    for i in range(segments):
        ang = (2.0 * math.pi * i) / segments
        ca, sa = math.cos(ang), math.sin(ang)
        bottom_verts.append(bm.verts.new((ca * bottom_rx, sa * bottom_ry, 0.0)))
        top_verts.append(bm.verts.new((ca * top_rx, sa * top_ry, height)))
    bm.faces.new(list(reversed(bottom_verts)))
    bm.faces.new(top_verts)
    for i in range(segments):
        nxt = (i + 1) % segments
        bm.faces.new((bottom_verts[i], bottom_verts[nxt], top_verts[nxt], top_verts[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = location
    if mat is not None:
        assign_material(obj, mat)
    return obj


def ensure_uv_unwrap(objects: list) -> None:
    """Garante UV Unwrap automático limpo (Smart UV Project) em todas as malhas."""
    for obj in objects:
        if obj.type != "MESH":
            continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if not obj.data.uv_layers:
            obj.data.uv_layers.new(name="UVMap")
        try:
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
        finally:
            if bpy.context.object and bpy.context.object.mode != "OBJECT":
                bpy.ops.object.mode_set(mode="OBJECT")


def normalize_bounds_and_pivot(objects: list, *, target_height: float | None = None) -> None:
    """Aplica transformações, centraliza X/Y na origem, apoia base em Z=0 e normaliza altura em metros."""
    mesh_objs = [o for o in objects if o.type == "MESH"]
    if not mesh_objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    min_v = Vector((float("inf"), float("inf"), float("inf")))
    max_v = Vector((float("-inf"), float("-inf"), float("-inf")))
    for obj in mesh_objs:
        for c in obj.bound_box:
            w = obj.matrix_world @ Vector(c)
            min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)

    cur_height = max(1e-4, max_v.z - min_v.z)
    scale_factor = (target_height / cur_height) if (target_height and target_height > 0.0) else 1.0
    cx = (min_v.x + max_v.x) * 0.5
    cy = (min_v.y + max_v.y) * 0.5
    cz = min_v.z

    for obj in mesh_objs:
        obj.location.x = (obj.location.x - cx) * scale_factor
        obj.location.y = (obj.location.y - cy) * scale_factor
        obj.location.z = (obj.location.z - cz) * scale_factor
        obj.scale = (obj.scale.x * scale_factor, obj.scale.y * scale_factor, obj.scale.z * scale_factor)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def generate_lods_and_collider(
    objects: list,
    *,
    slug: str,
    with_lods: bool,
    with_collider: bool,
    collider_prefix: str,
) -> list:
    """Cria opcionalmente LOD1 (50%), LOD2 (25%) e colisor simplificado compatível com Unity/Unreal/Godot."""
    extra = []
    mesh_objs = [o for o in objects if o.type == "MESH"]
    if not mesh_objs:
        return extra

    if with_lods:
        for lod_idx, ratio in ((1, 0.5), (2, 0.25)):
            for idx, src in enumerate(mesh_objs):
                dup = src.copy()
                dup.data = src.data.copy()
                dup.name = f"{src.name}_LOD{lod_idx}"
                bpy.context.collection.objects.link(dup)
                dec = dup.modifiers.new(name=f"GF_Decimate_LOD{lod_idx}", type="DECIMATE")
                dec.ratio = ratio
                dup.hide_render = True
                dup.hide_viewport = True
                extra.append(dup)

    if with_collider:
        min_v = Vector((float("inf"), float("inf"), float("inf")))
        max_v = Vector((float("-inf"), float("-inf"), float("-inf")))
        for obj in mesh_objs:
            for c in obj.bound_box:
                w = obj.matrix_world @ Vector(c)
                min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
                max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
        center = (min_v + max_v) * 0.5
        size = max_v - min_v
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x, center.y, center.z))
        col = bpy.context.active_object
        col.name = f"{collider_prefix}{slug}"
        col.scale = (max(0.05, size.x), max(0.05, size.y), max(0.05, size.z))
        col.display_type = "WIRE"
        col.hide_render = True
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        extra.append(col)
    return extra


def setup_studio_lighting(center: Vector, radius: float) -> list:
    """Configura iluminação de estúdio 3 pontos (Key, Fill, Rim) para revisão visual clara."""
    lights = []
    specs = [
        ("GF_KeyLight", "AREA", (radius * 2.2, -radius * 2.4, radius * 2.6), 140.0 * max(1.0, radius)),
        ("GF_FillLight", "AREA", (-radius * 2.4, -radius * 1.6, radius * 1.4), 55.0 * max(1.0, radius)),
        ("GF_RimLight", "AREA", (0.0, radius * 2.5, radius * 2.2), 95.0 * max(1.0, radius)),
    ]
    for name, ltype, offset, energy in specs:
        ldata = bpy.data.lights.new(name=name, type=ltype)
        ldata.energy = energy
        if hasattr(ldata, "size"):
            ldata.size = max(0.8, radius * 1.2)
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = center + Vector(offset)
        lobj.rotation_euler = (center - lobj.location).to_track_quat("-Z", "Y").to_euler()
        lights.append(lobj)
    return lights


def render_turnaround_views(objects: list, previews_dir: Path, slug: str, *, resolution: int = 768) -> list[str]:
    """Renderiza 4 ângulos de inspeção visual (front, side, back, three_quarter) em PNG transparente."""
    mesh_objs = [o for o in objects if o.type == "MESH" and not o.name.startswith(("COL_", "UCX_"))]
    if not mesh_objs:
        return []
    previews_dir.mkdir(parents=True, exist_ok=True)
    min_v = Vector((float("inf"), float("inf"), float("inf")))
    max_v = Vector((float("-inf"), float("-inf"), float("-inf")))
    for obj in mesh_objs:
        for c in obj.bound_box:
            w = obj.matrix_world @ Vector(c)
            min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
    center = (min_v + max_v) * 0.5
    radius = max(0.45, (max_v - min_v).length * 0.62)
    lights = setup_studio_lighting(center, radius)

    cam_data = bpy.data.cameras.new("GF_TurnaroundCamera")
    cam_obj = bpy.data.objects.new("GF_TurnaroundCamera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    try:
        bpy.context.scene.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception:
        bpy.context.scene.render.engine = "BLENDER_EEVEE"
    bpy.context.scene.render.resolution_x = resolution
    bpy.context.scene.render.resolution_y = resolution
    bpy.context.scene.render.film_transparent = True
    bpy.context.scene.render.image_settings.file_format = "PNG"

    dist = radius * 2.35
    views = {
        "front": Vector((0.0, -dist, 0.0)),
        "side": Vector((dist, 0.0, 0.0)),
        "back": Vector((0.0, dist, 0.0)),
        "three_quarter": Vector((dist * 0.72, -dist * 0.72, dist * 0.34)),
    }
    rendered = []
    for vname, offset in views.items():
        cam_obj.location = center + offset
        cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        out_file = previews_dir / f"{slug}_{vname}.png"
        bpy.context.scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(out_file))

    # Remove câmera e luzes temporárias antes de exportar o modelo limpo
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    for lobj in lights:
        ldata = lobj.data
        bpy.data.objects.remove(lobj, do_unlink=True)
        bpy.data.lights.remove(ldata, do_unlink=True)
    return rendered


def write_mesh_qa_report(objects: list, report_path: Path, *, poly_budget: int, workflow_mode: str, preset: str) -> dict:
    """Calcula e grava métricas técnicas de QA da malha em JSON para validação automática."""
    mesh_objs = [
        o for o in objects
        if o.type == "MESH" and not o.name.startswith(("COL_", "UCX_")) and "_LOD" not in o.name
    ]
    tris = 0
    verts = 0
    polys = 0
    ngons = 0
    non_manifold = 0
    has_uv = True if mesh_objs else False
    unapplied_scale = []
    min_z = None
    min_co = [float("inf"), float("inf"), float("inf")]
    max_co = [float("-inf"), float("-inf"), float("-inf")]
    mats = set()

    for obj in mesh_objs:
        if any(abs(s - 1.0) > 1e-3 for s in obj.scale):
            unapplied_scale.append(obj.name)
        if not obj.data.uv_layers:
            has_uv = False
        for m in obj.data.materials:
            if m is not None:
                mats.add(m.name)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        verts += len(bm.verts)
        polys += len(bm.faces)
        for f in bm.faces:
            n = len(f.verts)
            tris += max(0, n - 2)
            if n > 4:
                ngons += 1
        for e in bm.edges:
            if not e.is_manifold:
                non_manifold += 1
        bm.free()
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            for idx in range(3):
                min_co[idx] = min(min_co[idx], float(w[idx]))
                max_co[idx] = max(max_co[idx], float(w[idx]))
            min_z = float(w.z) if min_z is None else min(min_z, float(w.z))

    dims = (
        {"x": round(max_co[0] - min_co[0], 4), "y": round(max_co[1] - min_co[1], 4), "z": round(max_co[2] - min_co[2], 4)}
        if mesh_objs
        else {"x": 0.0, "y": 0.0, "z": 0.0}
    )
    payload = {
        "preset": preset,
        "workflow_mode": workflow_mode,
        "object_count": len(mesh_objs),
        "triangle_count": tris,
        "vertex_count": verts,
        "polygon_count": polys,
        "ngon_count": ngons,
        "non_manifold_edges": non_manifold,
        "has_uv_map": has_uv,
        "unapplied_scale_objects": unapplied_scale,
        "pivot_min_z": round(min_z, 4) if min_z is not None else 0.0,
        "pivot_at_ground_z0": (min_z is not None and abs(min_z) <= 0.05),
        "dimensions_meters": dims,
        "material_count": len(mats),
        "poly_budget": poly_budget,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload
'''


def _render_preset_geometry_code(preset: str, scale: float) -> str:
    s = max(0.05, float(scale))
    if preset == "character":
        return f"""# Personagem estilizado multi-partes com bmesh + Bevel + PBR (pivô nos pés em Z=0)
created_objects = []
for side_lbl, sx in (("L", -0.14), ("R", 0.14)):
    boot = create_tapered_prism_bmesh(
        f"Hero_Boot_{{side_lbl}}", bottom_rx={0.11 * s:.3f}, bottom_ry={0.15 * s:.3f},
        top_rx={0.09 * s:.3f}, top_ry={0.10 * s:.3f}, height={0.22 * s:.3f},
        segments=10, location=(sx * {s:.3f}, {0.02 * s:.3f}, 0.0), mat=mat_secondary,
    )
    add_bevel_and_smooth(boot, width={0.012 * s:.4f})
    leg = create_tapered_prism_bmesh(
        f"Hero_Leg_{{side_lbl}}", bottom_rx={0.08 * s:.3f}, bottom_ry={0.085 * s:.3f},
        top_rx={0.10 * s:.3f}, top_ry={0.105 * s:.3f}, height={0.56 * s:.3f},
        segments=10, location=(sx * {s:.3f}, 0.0, {0.20 * s:.3f}), mat=mat_secondary,
    )
    add_bevel_and_smooth(leg, width={0.01 * s:.4f})
    created_objects.extend([boot, leg])

pelvis = create_tapered_prism_bmesh(
    "Hero_Belt", bottom_rx={0.24 * s:.3f}, bottom_ry={0.16 * s:.3f},
    top_rx={0.23 * s:.3f}, top_ry={0.15 * s:.3f}, height={0.14 * s:.3f},
    segments=12, location=(0.0, 0.0, {0.72 * s:.3f}), mat=mat_accent,
)
add_bevel_and_smooth(pelvis, width={0.014 * s:.4f})

torso = create_tapered_prism_bmesh(
    "Hero_Torso", bottom_rx={0.22 * s:.3f}, bottom_ry={0.15 * s:.3f},
    top_rx={0.31 * s:.3f}, top_ry={0.20 * s:.3f}, height={0.50 * s:.3f},
    segments=12, location=(0.0, 0.0, {0.84 * s:.3f}), mat=mat_primary,
)
add_bevel_and_smooth(torso, width={0.018 * s:.4f})
created_objects.extend([pelvis, torso])

for side_lbl, sx in (("L", -0.36), ("R", 0.36)):
    pauldron = create_tapered_prism_bmesh(
        f"Hero_Pauldron_{{side_lbl}}", bottom_rx={0.13 * s:.3f}, bottom_ry={0.14 * s:.3f},
        top_rx={0.10 * s:.3f}, top_ry={0.11 * s:.3f}, height={0.16 * s:.3f},
        segments=10, location=(sx * {s:.3f}, 0.0, {1.18 * s:.3f}), mat=mat_accent,
    )
    add_bevel_and_smooth(pauldron, width={0.015 * s:.4f})
    arm = create_tapered_prism_bmesh(
        f"Hero_Arm_{{side_lbl}}", bottom_rx={0.065 * s:.3f}, bottom_ry={0.065 * s:.3f},
        top_rx={0.085 * s:.3f}, top_ry={0.085 * s:.3f}, height={0.52 * s:.3f},
        segments=10, location=(sx * {s:.3f}, 0.0, {0.70 * s:.3f}), mat=mat_primary,
    )
    add_bevel_and_smooth(arm, width={0.01 * s:.4f})
    created_objects.extend([pauldron, arm])

bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius={0.21 * s:.3f}, location=(0.0, 0.0, {1.56 * s:.3f}))
head = bpy.context.active_object
head.name = "Hero_Head"
head.scale = (0.94, 1.02, 1.08)
assign_material(head, mat_primary)
for p in head.data.polygons:
    p.use_smooth = True

bpy.ops.mesh.primitive_cube_add(size={0.22 * s:.3f}, location=(0.0, {-0.17 * s:.3f}, {1.57 * s:.3f}))
visor = bpy.context.active_object
visor.name = "Hero_Visor"
visor.scale = (1.15, 0.32, 0.36)
assign_material(visor, mat_emissive)
add_bevel_and_smooth(visor, width={0.016 * s:.4f})
created_objects.extend([head, visor])
"""
    if preset == "enemy":
        return f"""# Inimigo blindado com silhueta angular agressiva (bmesh + Bevel + núcleo emissivo)
created_objects = []
chassis = create_tapered_prism_bmesh(
    "Enemy_LowerChassis", bottom_rx={0.30 * s:.3f}, bottom_ry={0.26 * s:.3f},
    top_rx={0.44 * s:.3f}, top_ry={0.34 * s:.3f}, height={0.68 * s:.3f},
    segments=8, location=(0.0, 0.0, 0.0), mat=mat_secondary,
)
add_bevel_and_smooth(chassis, width={0.02 * s:.4f})

carapace = create_tapered_prism_bmesh(
    "Enemy_Carapace", bottom_rx={0.48 * s:.3f}, bottom_ry={0.36 * s:.3f},
    top_rx={0.26 * s:.3f}, top_ry={0.24 * s:.3f}, height={0.78 * s:.3f},
    segments=6, location=(0.0, 0.0, {0.62 * s:.3f}), mat=mat_primary,
)
add_bevel_and_smooth(carapace, width={0.022 * s:.4f})
created_objects.extend([chassis, carapace])

for side_lbl, sx in (("L", -0.48), ("R", 0.48)):
    spike = create_tapered_prism_bmesh(
        f"Enemy_ShoulderSpike_{{side_lbl}}", bottom_rx={0.14 * s:.3f}, bottom_ry={0.14 * s:.3f},
        top_rx={0.02 * s:.3f}, top_ry={0.02 * s:.3f}, height={0.48 * s:.3f},
        segments=6, location=(sx * {s:.3f}, 0.0, {1.10 * s:.3f}), mat=mat_accent,
    )
    spike.rotation_euler = (0.0, (-0.38 if sx < 0 else 0.38), 0.0)
    add_bevel_and_smooth(spike, width={0.012 * s:.4f})
    created_objects.append(spike)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius={0.19 * s:.3f}, location=(0.0, {-0.30 * s:.3f}, {1.02 * s:.3f}))
core = bpy.context.active_object
core.name = "Enemy_Core"
assign_material(core, mat_emissive)
for p in core.data.polygons:
    p.use_smooth = True
created_objects.append(core)
"""
    if preset == "weapon":
        return f"""# Arma hard-surface com pomo, empunhadura chanfrada, guarda detalhada e lâmina losangular (bmesh)
created_objects = []
pommel = create_tapered_prism_bmesh(
    "Weapon_Pommel", bottom_rx={0.065 * s:.3f}, bottom_ry={0.055 * s:.3f},
    top_rx={0.045 * s:.3f}, top_ry={0.045 * s:.3f}, height={0.09 * s:.3f},
    segments=8, location=(0.0, 0.0, 0.0), mat=mat_accent,
)
add_bevel_and_smooth(pommel, width={0.008 * s:.4f})

grip = create_tapered_prism_bmesh(
    "Weapon_Grip", bottom_rx={0.036 * s:.3f}, bottom_ry={0.044 * s:.3f},
    top_rx={0.040 * s:.3f}, top_ry={0.048 * s:.3f}, height={0.26 * s:.3f},
    segments=10, location=(0.0, 0.0, {0.08 * s:.3f}), mat=mat_secondary,
)
add_bevel_and_smooth(grip, width={0.006 * s:.4f})

bpy.ops.mesh.primitive_cube_add(size={0.12 * s:.3f}, location=(0.0, 0.0, {0.36 * s:.3f}))
guard = bpy.context.active_object
guard.name = "Weapon_Guard"
guard.scale = (2.6, 0.65, 0.42)
assign_material(guard, mat_accent)
add_bevel_and_smooth(guard, width={0.01 * s:.4f})

# Lâmina losangular (4 faces afiadas com ponta cônica em bmesh)
blade_mesh = bpy.data.meshes.new("Weapon_Blade")
blade = bpy.data.objects.new("Weapon_Blade", blade_mesh)
bpy.context.collection.objects.link(blade)
bm = bmesh.new()
b_base = [
    bm.verts.new(({-0.065 * s:.4f}, 0.0, {0.39 * s:.4f})),
    bm.verts.new((0.0, {-0.022 * s:.4f}, {0.39 * s:.4f})),
    bm.verts.new(({0.065 * s:.4f}, 0.0, {0.39 * s:.4f})),
    bm.verts.new((0.0, {0.022 * s:.4f}, {0.39 * s:.4f})),
]
b_mid = [
    bm.verts.new(({-0.052 * s:.4f}, 0.0, {0.92 * s:.4f})),
    bm.verts.new((0.0, {-0.017 * s:.4f}, {0.92 * s:.4f})),
    bm.verts.new(({0.052 * s:.4f}, 0.0, {0.92 * s:.4f})),
    bm.verts.new((0.0, {0.017 * s:.4f}, {0.92 * s:.4f})),
]
tip = bm.verts.new((0.0, 0.0, {1.08 * s:.4f}))
bm.faces.new(list(reversed(b_base)))
for i in range(4):
    nxt = (i + 1) % 4
    bm.faces.new((b_base[i], b_base[nxt], b_mid[nxt], b_mid[i]))
    bm.faces.new((b_mid[i], b_mid[nxt], tip))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(blade_mesh)
bm.free()
assign_material(blade, mat_primary)
add_bevel_and_smooth(blade, width={0.004 * s:.4f}, segments=1, smooth=False)

bpy.ops.mesh.primitive_cube_add(size={0.024 * s:.3f}, location=(0.0, 0.0, {0.66 * s:.3f}))
rune_core = bpy.context.active_object
rune_core.name = "Weapon_RuneStrip"
rune_core.scale = (0.55, 1.05, 15.0)
assign_material(rune_core, mat_emissive)
created_objects.extend([pommel, grip, guard, blade, rune_core])
"""
    if preset == "building":
        return f"""# Estrutura arquitetônica modular com fundação, pilares, porta recuada e telhado inclinado (bmesh)
created_objects = []
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, {0.18 * s:.3f}))
plinth = bpy.context.active_object
plinth.name = "Building_Foundation"
plinth.scale = ({2.6 * s:.3f}, {2.2 * s:.3f}, {0.36 * s:.3f})
assign_material(plinth, mat_secondary)
add_bevel_and_smooth(plinth, width={0.025 * s:.4f}, smooth=False)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, {1.36 * s:.3f}))
walls = bpy.context.active_object
walls.name = "Building_Walls"
walls.scale = ({2.35 * s:.3f}, {1.95 * s:.3f}, {2.0 * s:.3f})
assign_material(walls, mat_primary)
add_bevel_and_smooth(walls, width={0.02 * s:.4f}, smooth=False)
created_objects.extend([plinth, walls])

for px in (-1.18, 1.18):
    for py in (-0.98, 0.98):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px * {s:.3f}, py * {s:.3f}, {1.36 * s:.3f}))
        pillar = bpy.context.active_object
        pillar.name = f"Building_Pillar_{{int(px>0)}}_{{int(py>0)}}"
        pillar.scale = ({0.20 * s:.3f}, {0.20 * s:.3f}, {2.05 * s:.3f})
        assign_material(pillar, mat_secondary)
        add_bevel_and_smooth(pillar, width={0.015 * s:.4f}, smooth=False)
        created_objects.append(pillar)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, {-0.99 * s:.3f}, {0.92 * s:.3f}))
door = bpy.context.active_object
door.name = "Building_DoorFrame"
door.scale = ({0.72 * s:.3f}, {0.12 * s:.3f}, {1.12 * s:.3f})
assign_material(door, mat_accent)
add_bevel_and_smooth(door, width={0.015 * s:.4f}, smooth=False)

# Telhado em duas águas via bmesh
roof_mesh = bpy.data.meshes.new("Building_Roof")
roof = bpy.data.objects.new("Building_Roof", roof_mesh)
bpy.context.collection.objects.link(roof)
bm = bmesh.new()
rx, ry, z0, z1 = {1.45 * s:.3f}, {1.25 * s:.3f}, {2.32 * s:.3f}, {3.35 * s:.3f}
v0 = bm.verts.new((-rx, -ry, z0))
v1 = bm.verts.new((rx, -ry, z0))
v2 = bm.verts.new((rx, ry, z0))
v3 = bm.verts.new((-rx, ry, z0))
r0 = bm.verts.new((0.0, -ry, z1))
r1 = bm.verts.new((0.0, ry, z1))
bm.faces.new((v0, v1, v2, v3))
bm.faces.new((v0, v1, r0))
bm.faces.new((v2, v3, r1))
bm.faces.new((v0, r0, r1, v3))
bm.faces.new((v1, v2, r1, r0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(roof_mesh)
bm.free()
assign_material(roof, mat_accent)
add_bevel_and_smooth(roof, width={0.025 * s:.4f}, smooth=False)
created_objects.extend([door, roof])
"""
    if preset == "environment":
        return f"""# Elemento de cenário orgânico estilizado: tronco com raiz cônica + 3 copas escalonadas + rochas base
created_objects = []
trunk = create_tapered_prism_bmesh(
    "Env_Trunk", bottom_rx={0.28 * s:.3f}, bottom_ry={0.26 * s:.3f},
    top_rx={0.12 * s:.3f}, top_ry={0.12 * s:.3f}, height={1.25 * s:.3f},
    segments=9, location=(0.0, 0.0, 0.0), mat=mat_secondary,
)
add_bevel_and_smooth(trunk, width={0.018 * s:.4f})
created_objects.append(trunk)

canopy_tiers = [
    ("Env_Canopy_Low", 0.92, 0.25, 0.95, 1.05, 0.0),
    ("Env_Canopy_Mid", 0.72, 0.18, 0.85, 1.65, 0.4),
    ("Env_Canopy_Top", 0.48, 0.05, 0.75, 2.20, 0.8),
]
for cname, br, tr, h, zpos, rot_z in canopy_tiers:
    tier = create_tapered_prism_bmesh(
        cname, bottom_rx=br * {s:.3f}, bottom_ry=br * {s:.3f},
        top_rx=tr * {s:.3f}, top_ry=tr * {s:.3f}, height=h * {s:.3f},
        segments=7, location=(0.0, 0.0, zpos * {s:.3f}), mat=mat_primary,
    )
    tier.rotation_euler = (0.0, 0.0, rot_z)
    add_bevel_and_smooth(tier, width={0.022 * s:.4f})
    created_objects.append(tier)

for r_idx, (rx, ry, rad) in enumerate(((-0.38, -0.22, 0.20), (0.34, 0.18, 0.16))):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rad * {s:.3f}, location=(rx * {s:.3f}, ry * {s:.3f}, rad * 0.55 * {s:.3f}))
    rock = bpy.context.active_object
    rock.name = f"Env_Rock_{{r_idx}}"
    rock.scale = (1.2, 0.9, 0.65)
    assign_material(rock, mat_accent)
    add_bevel_and_smooth(rock, width={0.01 * s:.4f}, smooth=False)
    created_objects.append(rock)
"""
    # prop ou custom: baú / crate hard-surface chanfrado com ferragens e núcleo emissivo
    return f"""# Prop hard-surface chanfrado com ferragens, tampa e indicador emissivo (origem em Z=0)
created_objects = []
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, {0.30 * s:.3f}))
body = bpy.context.active_object
body.name = "Prop_Body"
body.scale = ({0.92 * s:.3f}, {0.64 * s:.3f}, {0.58 * s:.3f})
assign_material(body, mat_primary)
add_bevel_and_smooth(body, width={0.025 * s:.4f})

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, {0.66 * s:.3f}))
lid = bpy.context.active_object
lid.name = "Prop_Lid"
lid.scale = ({0.98 * s:.3f}, {0.70 * s:.3f}, {0.18 * s:.3f})
assign_material(lid, mat_secondary)
add_bevel_and_smooth(lid, width={0.022 * s:.4f})

for bx in (-0.42, 0.42):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx * {s:.3f}, 0.0, {0.36 * s:.3f}))
    band = bpy.context.active_object
    band.name = f"Prop_Band_{{int(bx > 0)}}"
    band.scale = ({0.08 * s:.3f}, {0.68 * s:.3f}, {0.74 * s:.3f})
    assign_material(band, mat_accent)
    add_bevel_and_smooth(band, width={0.01 * s:.4f})
    created_objects.append(band)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, {-0.34 * s:.3f}, {0.56 * s:.3f}))
clasp = bpy.context.active_object
clasp.name = "Prop_Clasp"
clasp.scale = ({0.16 * s:.3f}, {0.06 * s:.3f}, {0.18 * s:.3f})
assign_material(clasp, mat_emissive)
add_bevel_and_smooth(clasp, width={0.01 * s:.4f})
created_objects.extend([body, lid, clasp])
"""


def _render_hybrid_import_code(source_mesh_rel: str, target_height: float, poly_budget: int) -> str:
    return f"""# Modo HYBRID: importa base mesh (Image-to-3D / Hunyuan3D / Tripo / Meshy / Kitbash) e aplica acabamento game-ready
SOURCE_MESH_PATH = PROJECT_ROOT / "{source_mesh_rel}"
if not SOURCE_MESH_PATH.is_file():
    raise FileNotFoundError(f"Malha base não encontrada em {{SOURCE_MESH_PATH}}")

ext = SOURCE_MESH_PATH.suffix.lower()
if ext in (".glb", ".gltf"):
    bpy.ops.import_scene.gltf(filepath=str(SOURCE_MESH_PATH))
elif ext == ".fbx":
    bpy.ops.import_scene.fbx(filepath=str(SOURCE_MESH_PATH))
elif ext == ".obj":
    bpy.ops.wm.obj_import(filepath=str(SOURCE_MESH_PATH))
else:
    raise ValueError(f"Extensão de base mesh não suportada: {{ext}}")

created_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if not created_objects:
    raise RuntimeError("Nenhuma malha encontrada no arquivo importado.")

# Limpeza de vértices duplicados, recálculo de normais e redução automática se exceder o poly budget
total_tris = 0
for obj in created_objects:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    total_tris += sum(max(0, len(f.verts) - 2) for f in bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if not obj.data.materials:
        assign_material(obj, mat_primary)

if total_tris > {poly_budget} and total_tris > 0:
    ratio = max(0.15, min(0.95, ({poly_budget} * 0.92) / float(total_tris)))
    for obj in created_objects:
        dec = obj.modifiers.new(name="GF_AutoBudgetDecimate", type="DECIMATE")
        dec.ratio = ratio
"""


def _render_copilot_setup_code(
    preset: str,
    scale: float,
    target_height: float,
    reference_front: str | None,
    reference_side: str | None,
) -> str:
    base_geo = _render_preset_geometry_code(preset, scale)
    ref_blocks: list[str] = []
    if reference_front:
        ref_blocks.append(
            f"""front_img_path = PROJECT_ROOT / "{reference_front}"
if front_img_path.is_file():
    bpy.ops.object.empty_add(type="IMAGE", location=(0.0, 1.2, {target_height * 0.5:.3f}), rotation=(1.5708, 0.0, 0.0))
    ref_front = bpy.context.active_object
    ref_front.name = "Ref_Front"
    ref_front.data = bpy.data.images.load(str(front_img_path))
    ref_front.empty_display_size = {target_height:.3f}
    ref_front.use_empty_image_alpha = True
    ref_front.color[3] = 0.55"""
        )
    if reference_side:
        ref_blocks.append(
            f"""side_img_path = PROJECT_ROOT / "{reference_side}"
if side_img_path.is_file():
    bpy.ops.object.empty_add(type="IMAGE", location=(-1.2, 0.0, {target_height * 0.5:.3f}), rotation=(1.5708, 0.0, 1.5708))
    ref_side = bpy.context.active_object
    ref_side.name = "Ref_Side"
    ref_side.data = bpy.data.images.load(str(side_img_path))
    ref_side.empty_display_size = {target_height:.3f}
    ref_side.use_empty_image_alpha = True
    ref_side.color[3] = 0.55"""
        )
    refs_code = "\n".join(ref_blocks) if ref_blocks else "# Adicione imagens em assets/blender/references/ e passe --reference-front/--reference-side"
    return f"""# Modo COPILOT: gera workspace guiado com proporção real, gaiola de referência e imagens Front/Side para escultura manual
{base_geo}

# Gaiola de proporção (bounding box guia em metros, não exportada)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, {target_height * 0.5:.3f}))
cage = bpy.context.active_object
cage.name = "GF_ReferenceCage_{target_height:.2f}m"
cage.scale = ({target_height * 0.55:.3f}, {target_height * 0.45:.3f}, {target_height:.3f})
cage.display_type = "WIRE"
cage.hide_render = True
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

{refs_code}
"""


def generate_blender_model_script(
    project_root: Path,
    slug: str,
    *,
    title: str | None = None,
    preset: str = "prop",
    style: str = "stylized",
    workflow_mode: str = "procedural",
    export_format: str | None = None,
    primary_color: str = "#4dabf7",
    accent_color: str = "#ffd43b",
    secondary_color: str = "#2b3a4a",
    scale: float = 1.0,
    target_height: float | None = None,
    poly_budget: int | None = None,
    source_mesh: str | None = None,
    reference_front: str | None = None,
    reference_side: str | None = None,
    with_lods: bool = False,
    with_collider: bool = False,
    render_turnaround: bool = True,
    notes: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Gera script Blender (`bpy`) profissional (procedural, hybrid ou copilot) + atualiza `docs/assets/<slug>.md`."""
    clean_slug = _sanitize_slug(slug)
    clean_preset = preset.strip().lower()
    if clean_preset not in MODEL_PRESETS:
        raise InvalidPhaseError(
            f"Preset de modelo Blender desconhecido: `{preset}`.",
            suggestion=f"Use um preset válido: {', '.join(MODEL_PRESETS)}.",
        )

    clean_mode = workflow_mode.strip().lower()
    if clean_mode not in WORKFLOW_MODES:
        raise InvalidPhaseError(
            f"Modo de modelagem inválido: `{workflow_mode}`.",
            suggestion=f"Use um modo válido: {', '.join(WORKFLOW_MODES)}.",
        )

    norm_source_mesh: str | None = None
    if clean_mode == "hybrid":
        if not source_mesh or not source_mesh.strip():
            raise InvalidPhaseError(
                "O modo `hybrid` exige informar `--source-mesh <caminho-relativo>` (ex.: malha vinda de Image-to-3D/base mesh).",
                suggestion="Informe `--source-mesh assets/blender/references/base.glb` ou use `--mode procedural`.",
            )
        norm_source_mesh = normalize_relative_posix(project_root, source_mesh.strip())
    elif source_mesh and source_mesh.strip():
        norm_source_mesh = normalize_relative_posix(project_root, source_mesh.strip())

    norm_ref_front = normalize_relative_posix(project_root, reference_front.strip()) if reference_front and reference_front.strip() else None
    norm_ref_side = normalize_relative_posix(project_root, reference_side.strip()) if reference_side and reference_side.strip() else None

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
    report_rel = f"{BLENDER_REPORTS_DIR}/{clean_slug}_qa.json"
    preview_paths = [f"{BLENDER_PREVIEWS_DIR}/{clean_slug}_{v}.png" for v in TURNAROUND_VIEWS]
    import_dir = str(cfg.get("engine_import_dir") or default_engine_import_dir(state.selected_engine, fmt))
    collider_prefix = _collider_prefix_for_engine(state.selected_engine)

    final_height = float(target_height) if target_height is not None else round(DEFAULT_TARGET_HEIGHTS[clean_preset] * max(0.05, float(scale)), 3)
    final_budget = int(poly_budget) if poly_budget is not None else DEFAULT_POLY_BUDGETS[clean_preset]

    rgba_primary = _parse_hex_rgba(primary_color, (0.3, 0.67, 0.97))
    rgba_accent = _parse_hex_rgba(accent_color, (1.0, 0.83, 0.23))
    rgba_secondary = _parse_hex_rgba(secondary_color, (0.17, 0.23, 0.29))
    display_title = (title or clean_slug.replace("-", " ").title()).strip()

    if clean_mode == "hybrid":
        assert norm_source_mesh is not None
        geometry_code = _render_hybrid_import_code(norm_source_mesh, final_height, final_budget)
    elif clean_mode == "copilot":
        geometry_code = _render_copilot_setup_code(clean_preset, scale, final_height, norm_ref_front, norm_ref_side)
    else:
        geometry_code = _render_preset_geometry_code(clean_preset, scale)

    if fmt == "fbx":
        export_block = """bpy.ops.export_scene.fbx(
    filepath=str(EXPORT_PATH),
    use_selection=True,
    apply_scale_options="FBX_SCALE_ALL",
)"""
    elif fmt == "obj":
        export_block = """bpy.ops.wm.obj_export(filepath=str(EXPORT_PATH), export_selected_objects=True)"""
    elif fmt == "png_sprite":
        export_block = """# Render ortográfico 2D com fundo transparente e iluminação 3 pontos (Unity 2D / GameMaker / Godot 2D)
lights = setup_studio_lighting(Vector((0.0, 0.0, TARGET_HEIGHT * 0.5)), max(0.8, TARGET_HEIGHT * 0.7))
bpy.ops.object.camera_add(location=(0.0, -4.5, TARGET_HEIGHT * 0.5), rotation=(1.5708, 0.0, 0.0))
cam = bpy.context.active_object
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(1.6, TARGET_HEIGHT * 1.45)
bpy.context.scene.camera = cam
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
    use_selection=True,
)"""

    turnaround_block = (
        """    previews = render_turnaround_views(created_objects, PREVIEWS_DIR, SLUG, resolution=768)
    print(f"[GameForge Blender] Turnaround renderizado: {len(previews)} ângulo(s) em {PREVIEWS_DIR}")"""
        if render_turnaround
        else "    # Turnaround desativado neste script (ative com `gameforge blender preview`)"
    )

    pbr_helpers = _render_pbr_and_mesh_helpers()
    script_content = f'''"""Script Blender profissional gerado pelo GameForge para `{display_title}` ({clean_slug}).

Modo: {clean_mode} | Preset: {clean_preset} | Estilo: {style} | Formato: {fmt}
Altura alvo: {final_height:.2f}m | Poly budget: {final_budget} tris | LODs: {with_lods} | Colisor: {with_collider}
Notas: {(notes or "Personalize malha, bmesh e shaders PBR conforme docs/assets/" + clean_slug + ".md e docs/assets/ART_BIBLE.md")}
Execute com: blender --background --python {script_rel}
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SLUG = "{clean_slug}"
BLEND_PATH = PROJECT_ROOT / "{blend_rel}"
EXPORT_PATH = PROJECT_ROOT / "{export_rel}"
PREVIEWS_DIR = PROJECT_ROOT / "{BLENDER_PREVIEWS_DIR}"
QA_REPORT_PATH = PROJECT_ROOT / "{report_rel}"
TARGET_HEIGHT = {final_height:.3f}
POLY_BUDGET = {final_budget}
WITH_LODS = {with_lods!r}
WITH_COLLIDER = {with_collider!r}
COLLIDER_PREFIX = "{collider_prefix}"


{pbr_helpers}


def build_asset() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_primary = make_pbr_material("Mat_{clean_slug}_Primary", {rgba_primary}, roughness=0.42, metallic=0.18, noise_scale=14.0)
    mat_secondary = make_pbr_material("Mat_{clean_slug}_Secondary", {rgba_secondary}, roughness=0.58, metallic=0.10, noise_scale=18.0)
    mat_accent = make_pbr_material("Mat_{clean_slug}_Accent", {rgba_accent}, roughness=0.30, metallic=0.65, noise_scale=22.0)
    mat_emissive = make_pbr_material(
        "Mat_{clean_slug}_Emissive", {rgba_accent}, roughness=0.20, metallic=0.10,
        emission_rgba={rgba_accent}, emission_strength=2.8,
    )

{chr(10).join("    " + ln if ln.strip() else "" for ln in geometry_code.splitlines())}

    # Normaliza escala real em metros, centraliza X/Y e apoia pivô em Z=0
    normalize_bounds_and_pivot(created_objects, target_height=TARGET_HEIGHT)
    ensure_uv_unwrap(created_objects)

    extra_objects = generate_lods_and_collider(
        created_objects,
        slug=SLUG,
        with_lods=WITH_LODS,
        with_collider=WITH_COLLIDER,
        collider_prefix=COLLIDER_PREFIX,
    )

    # Relatório técnico de QA + Turnaround 4 ângulos para revisão visual
    qa_metrics = write_mesh_qa_report(
        created_objects,
        QA_REPORT_PATH,
        poly_budget=POLY_BUDGET,
        workflow_mode="{clean_mode}",
        preset="{clean_preset}",
    )
    print(f"[GameForge QA] Tris={{qa_metrics['triangle_count']}}/{{POLY_BUDGET}} | UV={{qa_metrics['has_uv_map']}} | Z0={{qa_metrics['pivot_at_ground_z0']}}")

{turnaround_block}

    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    EXPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Seleciona apenas malhas do asset (e LODs/colisor) para exportação limpa (sem câmeras/gaiolas)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [*created_objects, *extra_objects]:
        if obj.type == "MESH":
            obj.select_set(True)
    if created_objects:
        bpy.context.view_layer.objects.active = created_objects[0]

    {chr(10).join("    " + ln if idx > 0 and ln.strip() else ln for idx, ln in enumerate(export_block.splitlines()))}
    print(f"[GameForge Blender] Salvo em {{BLEND_PATH}}, QA em {{QA_REPORT_PATH}} e exportado em {{EXPORT_PATH}}")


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
                f"Modelo `{clean_preset}` ({style}, modo `{clean_mode}`, altura `{final_height:.2f}m`, budget `<= {final_budget}` tris) "
                f"criado via Blender -> `{export_rel}` -> `{import_dir}/`."
                + (f" {notes}" if notes else "")
            ),
            set_active=True,
        )

    update_hub_doc(
        project_root,
        "asset",
        clean_slug,
        status="in_progress",
        done_items=[
            f"Script Blender `{clean_mode}` gerado em `{script_rel}` (preset `{clean_preset}`, PBR + UV, budget `<= {final_budget}` tris, formato `{fmt}`)"
        ],
        todo_items=[
            f"Executar script no Blender para gerar `{blend_rel}`, `{export_rel}`, previews 4 ângulos e `{report_rel}`",
            f"Revisar visualmente o turnaround 4 ângulos em `{BLENDER_PREVIEWS_DIR}/{clean_slug}_*.png` com o usuário",
            f"Validar QA técnico com `gameforge blender qa {clean_slug}` antes de importar",
            f"Importar `{export_rel}` para `{import_dir}/` e validar visualmente na engine",
        ],
        note=f"Script bpy (`{clean_mode}`) gerado em `{script_rel}` (destino `{import_dir}/{clean_slug}{ext}`).",
        set_active=True,
    )

    return {
        "slug": clean_slug,
        "title": display_title,
        "preset": clean_preset,
        "style": style,
        "workflow_mode": clean_mode,
        "export_format": fmt,
        "target_height_m": final_height,
        "poly_budget": final_budget,
        "with_lods": with_lods,
        "with_collider": with_collider,
        "render_turnaround": render_turnaround,
        "script_path": script_rel,
        "blend_path": blend_rel,
        "export_path": export_rel,
        "qa_report_path": report_rel,
        "preview_paths": preview_paths,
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


def generate_turnaround_preview(
    project_root: Path,
    slug: str,
    *,
    blend_path: str | None = None,
    resolution: int = 768,
    run_now: bool = True,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Gera (e opcionalmente executa no Blender) script de render turnaround 4 ângulos para revisão visual."""
    clean_slug = _sanitize_slug(slug)
    rel_blend = normalize_relative_posix(project_root, blend_path) if blend_path else f"{BLENDER_MODELS_DIR}/{clean_slug}.blend"
    script_rel = f"{BLENDER_SCRIPTS_DIR}/_preview_{clean_slug}.py"
    script_abs = safe_resolve_relative(project_root, script_rel)
    helpers = _render_pbr_and_mesh_helpers()

    content = f'''"""Script de Turnaround 4 Ângulos gerado pelo GameForge para `{clean_slug}`."""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BLEND_PATH = PROJECT_ROOT / "{rel_blend}"
PREVIEWS_DIR = PROJECT_ROOT / "{BLENDER_PREVIEWS_DIR}"
SLUG = "{clean_slug}"


{helpers}


def main() -> None:
    if not BLEND_PATH.is_file():
        raise FileNotFoundError(f"Arquivo .blend não encontrado: {{BLEND_PATH}}")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    views = render_turnaround_views(meshes, PREVIEWS_DIR, SLUG, resolution={int(max(128, resolution))})
    print(f"[GameForge Preview] Renderizados {{len(views)}} ângulo(s): {{views}}")


if __name__ == "__main__":
    main()
'''
    atomic_write_text(script_abs, content)

    run_res: dict[str, Any] | None = None
    if run_now:
        run_res = run_blender_script(project_root, script_rel, timeout_s=timeout_s)

    expected_previews = [f"{BLENDER_PREVIEWS_DIR}/{clean_slug}_{v}.png" for v in TURNAROUND_VIEWS]
    existing_previews = [p for p in expected_previews if safe_resolve_relative(project_root, p).is_file()]

    return {
        "slug": clean_slug,
        "blend_path": rel_blend,
        "preview_script_path": script_rel,
        "expected_previews": expected_previews,
        "existing_previews": existing_previews,
        "executed": run_now,
        "run_result": run_res,
        "guidance_ptbr": (
            "Abra e inspecione visualmente os 4 ângulos (`front`, `side`, `back`, `three_quarter`) com o usuário. "
            "Se a silhueta, proporção ou material PBR ainda não estiver do jeito desejado, ajuste o script e re-renderize antes de importar."
        ),
    }


def evaluate_mesh_qa_report(
    raw_metrics: dict[str, Any],
    *,
    poly_budget: int | None = None,
    preset: str = "prop",
    max_ngon_ratio: float = 0.05,
) -> dict[str, Any]:
    """Avalia deterministicamente um dicionário de métricas de malha 3D e gera veredito + recomendações PT-BR."""
    budget = int(poly_budget or raw_metrics.get("poly_budget") or DEFAULT_POLY_BUDGETS.get(preset, 10000))
    obj_count = int(raw_metrics.get("object_count", 0))
    tris = int(raw_metrics.get("triangle_count", 0))
    polys = int(raw_metrics.get("polygon_count", 0))
    ngons = int(raw_metrics.get("ngon_count", 0))
    non_manifold = int(raw_metrics.get("non_manifold_edges", 0))
    has_uv = bool(raw_metrics.get("has_uv_map", False))
    unapplied_scale = list(raw_metrics.get("unapplied_scale_objects") or [])
    pivot_z0 = bool(raw_metrics.get("pivot_at_ground_z0", False))
    mat_count = int(raw_metrics.get("material_count", 0))

    issues: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    if obj_count <= 0 or tris <= 0:
        issues.append(
            {
                "code": "EMPTY_MESH",
                "message": "Nenhuma malha 3D válida encontrada no asset.",
                "fix": "Verifique se o script criou objetos `MESH` visíveis e salvou o `.blend`.",
            }
        )
    if tris > budget:
        issues.append(
            {
                "code": "OVER_POLY_BUDGET",
                "message": f"Contagem de triângulos ({tris:,}) excede o orçamento ({budget:,}).",
                "fix": "Aplique modificador `Decimate`/retopologia ou ajuste `--poly-budget` conforme `docs/assets/ART_BIBLE.md`.",
            }
        )
    if not has_uv:
        issues.append(
            {
                "code": "MISSING_UV",
                "message": "Pelo menos uma malha está sem mapa UV (`UVMap`).",
                "fix": "Execute `Smart UV Project` ou abra as UVs no Blender antes de texturizar e exportar.",
            }
        )
    if unapplied_scale:
        issues.append(
            {
                "code": "UNAPPLIED_SCALE",
                "message": f"Objeto(s) com escala não aplicada: {', '.join(unapplied_scale[:5])}.",
                "fix": "Rode `Ctrl+A -> Apply Scale` (ou `transform_apply(scale=True)`) para evitar física/animação quebrada na engine.",
            }
        )
    if not pivot_z0:
        issues.append(
            {
                "code": "PIVOT_NOT_AT_Z0",
                "message": f"Base do modelo fora do chão `Z=0` (`pivot_min_z={raw_metrics.get('pivot_min_z')}`).",
                "fix": "Apoie os pés/base do modelo exatamente em `Z=0` para encaixar sem flutuar nem afundar na cena.",
            }
        )
    if mat_count <= 0:
        warnings.append(
            {
                "code": "NO_MATERIALS",
                "message": "Nenhum material PBR atribuído à malha.",
                "fix": "Atribua materiais `Principled BSDF` com roughness/metallic/bump coerentes com a Art Bible.",
            }
        )
    if polys > 0 and (ngons / polys) > max_ngon_ratio:
        warnings.append(
            {
                "code": "HIGH_NGONS",
                "message": f"{ngons} face(s) N-gon (>4 vértices) detectada(s) em {polys} polígonos.",
                "fix": "Triangule ou converta N-gons em quads em áreas que sofrem deformação/rigging.",
            }
        )
    if non_manifold > 0:
        warnings.append(
            {
                "code": "NON_MANIFOLD_EDGES",
                "message": f"{non_manifold} aresta(s) non-manifold detectada(s).",
                "fix": "Use `Mesh -> Clean Up -> Merge by Distance` e feche buracos abertos antes de exportar.",
            }
        )

    passed = len(issues) == 0
    return {
        "passed": passed,
        "score": max(0, 100 - len(issues) * 25 - len(warnings) * 8),
        "poly_budget": budget,
        "metrics": {
            "object_count": obj_count,
            "triangle_count": tris,
            "vertex_count": int(raw_metrics.get("vertex_count", 0)),
            "polygon_count": polys,
            "ngon_count": ngons,
            "non_manifold_edges": non_manifold,
            "has_uv_map": has_uv,
            "unapplied_scale_objects": unapplied_scale,
            "pivot_min_z": raw_metrics.get("pivot_min_z", 0.0),
            "pivot_at_ground_z0": pivot_z0,
            "dimensions_meters": raw_metrics.get("dimensions_meters", {"x": 0.0, "y": 0.0, "z": 0.0}),
            "material_count": mat_count,
        },
        "issues": issues,
        "warnings": warnings,
    }


def inspect_asset_qa(
    project_root: Path,
    slug: str,
    *,
    blend_path: str | None = None,
    poly_budget: int | None = None,
    preset: str = "prop",
    run_blender: bool = False,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Executa/lê o relatório técnico de QA de malha (`assets/blender/reports/<slug>_qa.json`) e registra no MD do asset."""
    clean_slug = _sanitize_slug(slug)
    report_rel = f"{BLENDER_REPORTS_DIR}/{clean_slug}_qa.json"
    report_abs = safe_resolve_relative(project_root, report_rel)

    if run_blender or not report_abs.is_file():
        rel_blend = normalize_relative_posix(project_root, blend_path) if blend_path else f"{BLENDER_MODELS_DIR}/{clean_slug}.blend"
        qa_script_rel = f"{BLENDER_SCRIPTS_DIR}/_qa_{clean_slug}.py"
        qa_script_abs = safe_resolve_relative(project_root, qa_script_rel)
        helpers = _render_pbr_and_mesh_helpers()
        budget_val = int(poly_budget or DEFAULT_POLY_BUDGETS.get(preset, 10000))
        qa_script_content = f'''"""Script de Inspeção QA Técnica gerado pelo GameForge para `{clean_slug}`."""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BLEND_PATH = PROJECT_ROOT / "{rel_blend}"
REPORT_PATH = PROJECT_ROOT / "{report_rel}"


{helpers}


def main() -> None:
    if not BLEND_PATH.is_file():
        raise FileNotFoundError(f"Arquivo .blend não encontrado: {{BLEND_PATH}}")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    data = write_mesh_qa_report(meshes, REPORT_PATH, poly_budget={budget_val}, workflow_mode="inspect", preset="{preset}")
    print(f"[GameForge QA] Relatório gravado em {{REPORT_PATH}} (tris={{data['triangle_count']}})")


if __name__ == "__main__":
    main()
'''
        atomic_write_text(qa_script_abs, qa_script_content)
        if run_blender:
            run_blender_script(project_root, qa_script_rel, timeout_s=timeout_s)

    if not report_abs.is_file():
        raise InvalidPhaseError(
            f"Relatório QA `{report_rel}` ainda não foi gerado.",
            suggestion=(
                f"Execute o script do asset no Blender (`gameforge blender run-script assets/blender/scripts/{clean_slug}.py`) "
                f"ou rode `gameforge blender qa {clean_slug} --run-blender`."
            ),
        )

    try:
        raw_metrics = json.loads(report_abs.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GameForgeIOError(
            f"Falha ao ler relatório QA `{report_rel}`: {exc}",
            suggestion="Regenere o relatório rodando o script do modelo no Blender.",
        ) from exc

    evaluation = evaluate_mesh_qa_report(raw_metrics, poly_budget=poly_budget, preset=preset)
    evaluation["slug"] = clean_slug
    evaluation["report_path"] = report_rel

    # Atualiza docs/assets/<slug>.md se já existir
    doc_rel = f"docs/assets/{clean_slug}.md"
    if safe_resolve_relative(project_root, doc_rel).is_file():
        tris = evaluation["metrics"]["triangle_count"]
        if evaluation["passed"]:
            update_hub_doc(
                project_root,
                "asset",
                clean_slug,
                done_items=[
                    f"QA técnico aprovado (score {evaluation['score']}/100, {tris} tris <= {evaluation['poly_budget']}, UV OK, pivô Z=0)"
                ],
                note=f"QA técnico PASS ({evaluation['score']}/100) em `{report_rel}`.",
            )
        else:
            issue_msgs = [f"Corrigir QA [{it['code']}]: {it['message']}" for it in evaluation["issues"]]
            update_hub_doc(
                project_root,
                "asset",
                clean_slug,
                todo_items=issue_msgs,
                note=f"QA técnico FAIL ({len(evaluation['issues'])} pendência(s)) em `{report_rel}`.",
            )

    return evaluation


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
    """Retorna o próximo passo guiado da orquestração profissional Blender -> Art Bible -> Turnaround/QA -> Engine."""
    status = get_blender_status(project_root)
    engine = status["selected_engine"] or "engine-nao-definida"
    art_bible_present = bool(status["art_bible_present"])

    if status["needs_blender_path"]:
        return {
            "stage": "configure_blender_path",
            "ready": False,
            "selected_engine": engine,
            "art_bible_present": art_bible_present,
            "art_bible_path": ART_BIBLE_REL_PATH,
            "question_for_user_ptbr": "Em qual pasta o Blender está instalado no seu computador?",
            "recommended_command": 'gameforge blender configure --path "<pasta-do-blender>"',
            "next_steps": [
                "Perguntar ao usuário a pasta de instalação do Blender.",
                "Rodar `gameforge blender configure --path \"<pasta>\"` e `gameforge mcp init --engine blender --install-bridge`.",
                "Criar a Art Bible (`gameforge blender art-bible`) para fixar estilo, paleta e poly budget.",
                "Perguntar qual modelo/asset criar primeiro e documentar em `docs/assets/<slug>.md`.",
            ],
        }

    asset_docs = status["asset_docs"]
    in_progress = [d for d in asset_docs if d["status"] in ("planned", "in_progress")]

    if not asset_docs:
        bible_hint = (
            ""
            if art_bible_present
            else " Antes de modelar, recomendo definir a Art Bible (`gameforge blender art-bible`) com estilo, paleta e poly budget."
        )
        return {
            "stage": "plan_first_asset",
            "ready": True,
            "selected_engine": engine,
            "art_bible_present": art_bible_present,
            "art_bible_path": ART_BIBLE_REL_PATH,
            "question_for_user_ptbr": (
                "Qual modelo ou asset visual vamos criar primeiro no Blender e em qual fluxo "
                "(`procedural` bmesh/PBR, `hybrid` Image-to-3D + acabamento Blender, ou `copilot` com referências)?"
                + bible_hint
            ),
            "recommended_command": (
                'gameforge blender art-bible --style stylized --workflow procedural'
                if not art_bible_present
                else 'gameforge blender create-script heroi-principal --title "Herói Principal" --preset character --mode procedural'
            ),
            "next_steps": [
                *([] if art_bible_present else ["Definir estilo visual, paleta e poly budget em `docs/assets/ART_BIBLE.md` (`gameforge blender art-bible`)."]),
                "Alinhar referências (frente/lado), fluxo (`procedural`/`hybrid`/`copilot`), proporções e PBR com o usuário.",
                "Gerar o script Blender + MD em `docs/assets/<slug>.md` com `gameforge blender create-script`.",
                "Rodar no Blender, revisar visualmente os 4 ângulos (`previews/`) e rodar `gameforge blender qa <slug>` antes de importar na engine.",
            ],
        }

    if in_progress:
        focus = in_progress[0]
        slug = focus["slug"]
        qa_report_rel = f"{BLENDER_REPORTS_DIR}/{slug}_qa.json"
        qa_present = safe_resolve_relative(project_root, qa_report_rel).is_file()
        previews_for_slug = [p for p in status["preview_files"] if p.startswith(f"{BLENDER_PREVIEWS_DIR}/{slug}_")]
        return {
            "stage": "build_or_review_asset",
            "ready": True,
            "selected_engine": engine,
            "art_bible_present": art_bible_present,
            "art_bible_path": ART_BIBLE_REL_PATH,
            "active_asset": focus,
            "preview_files": previews_for_slug,
            "qa_report_path": qa_report_rel if qa_present else None,
            "question_for_user_ptbr": (
                f"Estamos trabalhando no asset `{focus['title']}` (`{focus['path']}`). "
                "Quer revisar o turnaround de 4 ângulos e o QA técnico (`gameforge blender qa`), refinar no Blender, importar para a engine ou aprovar?"
            ),
            "recommended_command": (
                f"gameforge blender qa {slug}"
                if qa_present and not any(p.endswith(f"/{slug}.glb") or p.endswith(f"/{slug}.fbx") for p in status["imported_files"])
                else f"gameforge blender import {slug}"
            ),
            "next_steps": [
                f"Revisar `{focus['path']}` ({focus['done_count']} feito(s), {focus['todo_count']} pendente(s)).",
                f"Inspecionar visualmente o turnaround 4 ângulos (`gameforge blender preview {slug}`) e o QA técnico (`gameforge blender qa {slug}`).",
                f"Importar em `{status['engine_import_dir']}` (`gameforge blender import {slug}`) e validar na engine `{engine}`.",
                f"Após aprovação visual final, marcar `--status done` em `docs/assets/{slug}.md`.",
            ],
        }

    return {
        "stage": "next_asset",
        "ready": True,
        "selected_engine": engine,
        "art_bible_present": art_bible_present,
        "art_bible_path": ART_BIBLE_REL_PATH,
        "question_for_user_ptbr": "Todos os assets atuais estão aprovados! Qual é o próximo modelo que vamos criar no Blender?",
        "recommended_command": 'gameforge hub create asset <slug> --title "<Nome do Modelo>" --active',
        "next_steps": [
            "Escolher o próximo modelo com o usuário seguindo `docs/assets/ART_BIBLE.md`.",
            "Documentar em `docs/assets/<slug>.md`, gerar/finalizar no Blender, revisar 4 ângulos + QA e importar na engine.",
        ],
    }
