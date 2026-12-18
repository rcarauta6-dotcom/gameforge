"""Servidores MCP (Model Context Protocol — JSON-RPC 2.0 sobre stdio) para Unity, Unreal 5.9, Godot 4, GameMaker e Blender."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

from gameforge import __version__
from gameforge.blender_pipeline import (
    BLENDER_BRIDGE_REL_PATH,
    MODEL_PRESETS,
    SUPPORTED_EXPORT_FORMATS,
    WORKFLOW_MODES,
    configure_blender,
    generate_blender_model_script,
    generate_turnaround_preview,
    get_blender_status,
    import_asset_to_engine,
    init_art_bible,
    inspect_asset_qa,
    install_blender_bridge,
    run_blender_script,
)
from gameforge.docs_hub import (
    GAME_INDEX_REL_PATH,
    STORY_REL_PATH,
    append_story_note,
    build_resume_brief,
    create_hub_doc,
    list_hub_docs,
    refresh_game_index_if_present,
    sync_game_index,
    update_hub_doc,
)
from gameforge.errors import (
    GameForgeError,
    InvalidPhaseError,
    PathSecurityError,
    ProjectNotFoundError,
    UnknownEngineProfileError,
)
from gameforge.io_utils import atomic_write_json, atomic_write_text, normalize_relative_posix, safe_resolve_relative
from gameforge.state import GAMEFORGE_DIR_NAME, load_state, save_state, utc_local_now_iso

MCP_PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_MCP_ENGINES: tuple[str, ...] = ("unity", "unreal-5.9", "godot4-2d", "gamemaker", "blender")
SUPPORTED_MCP_CLIENTS: tuple[str, ...] = ("antigravity", "gemini-cli", "claude", "cursor", "all")
MCP_CONFIG_REL_PATH = f"{GAMEFORGE_DIR_NAME}/mcp/mcp-config.json"

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
GODOT_BASE_CLASSES: tuple[str, ...] = ("CharacterBody2D", "Node2D", "Area2D", "Node", "Control")

UNREAL_BASE_CLASSES: dict[str, tuple[str, str, str]] = {
    "AActor": ("A", "GameFramework/Actor.h", "AActor"),
    "ACharacter": ("A", "GameFramework/Character.h", "ACharacter"),
    "UActorComponent": ("U", "Components/ActorComponent.h", "UActorComponent"),
    "UGameInstanceSubsystem": ("U", "Subsystems/GameInstanceSubsystem.h", "UGameInstanceSubsystem"),
}


def _validate_mcp_engine(engine: str, *, allow_auto: bool = False) -> str:
    cleaned = engine.strip().lower()
    if allow_auto and cleaned == "auto":
        return "auto"
    if cleaned not in SUPPORTED_MCP_ENGINES:
        valid = ", ".join([*SUPPORTED_MCP_ENGINES, "auto"] if allow_auto else SUPPORTED_MCP_ENGINES)
        raise UnknownEngineProfileError(
            f"Engine MCP não suportada: `{engine}`.",
            suggestion=f"Use uma engine MCP válida: {valid}.",
        )
    return cleaned


def _resolve_runtime_engine(project_root: Path, engine: str) -> str:
    cleaned = _validate_mcp_engine(engine, allow_auto=True)
    if cleaned != "auto":
        return cleaned
    try:
        state = load_state(project_root)
        if state.selected_engine in SUPPORTED_MCP_ENGINES:
            return state.selected_engine
    except ProjectNotFoundError:
        pass
    return "unreal-5.9"


def _bridge_dir_rel(engine: str) -> str:
    return f"{GAMEFORGE_DIR_NAME}/mcp/{engine}-bridge"


def _server_key_for(engine: str) -> str:
    return f"gameforge-{engine}"


def list_mcp_engines() -> list[dict[str, Any]]:
    """Lista os servidores MCP nativos do GameForge e suas ferramentas principais."""
    return [
        {
            "engine": "unity",
            "server_name": _server_key_for("unity"),
            "display_name": "GameForge Unity MCP Server (C# + Editor Bridge + Hub Vivo)",
            "bridge_script": "Assets/Editor/GameForgeMcpBridge.cs",
            "serve_command": "python3 -m gameforge mcp serve --engine unity --project-dir .",
            "tools": [
                "gameforge_get_index",
                "gameforge_resume_session",
                "gameforge_create_doc",
                "gameforge_update_doc",
                "gameforge_append_story_note",
                "gameforge_sync_index",
                "unity_inspect_project",
                "unity_list_scenes_and_scripts",
                "unity_create_script",
                "unity_queue_editor_command",
            ],
        },
        {
            "engine": "unreal-5.9",
            "server_name": _server_key_for("unreal-5.9"),
            "display_name": "GameForge Unreal Engine 5.9 MCP Server (C++ / Python Editor Bridge + Hub Vivo)",
            "bridge_script": "Content/Python/gameforge_mcp_bridge.py",
            "serve_command": "python3 -m gameforge mcp serve --engine unreal-5.9 --project-dir .",
            "tools": [
                "gameforge_get_index",
                "gameforge_resume_session",
                "gameforge_create_doc",
                "gameforge_update_doc",
                "gameforge_append_story_note",
                "gameforge_sync_index",
                "unreal_inspect_project",
                "unreal_create_cpp_class",
                "unreal_create_editor_python_script",
                "unreal_queue_editor_command",
            ],
        },
        {
            "engine": "godot4-2d",
            "server_name": _server_key_for("godot4-2d"),
            "display_name": "GameForge Godot 4 MCP Server (GDScript + Cenas + Hub Vivo)",
            "bridge_script": "project.godot",
            "serve_command": "python3 -m gameforge mcp serve --engine godot4-2d --project-dir .",
            "tools": [
                "gameforge_get_index",
                "gameforge_resume_session",
                "gameforge_create_doc",
                "gameforge_update_doc",
                "gameforge_append_story_note",
                "gameforge_sync_index",
                "godot_inspect_project",
                "godot_create_script",
            ],
        },
        {
            "engine": "gamemaker",
            "server_name": _server_key_for("gamemaker"),
            "display_name": "GameForge GameMaker MCP Server (GML + .yyp + Hub Vivo)",
            "bridge_script": "*.yyp",
            "serve_command": "python3 -m gameforge mcp serve --engine gamemaker --project-dir .",
            "tools": [
                "gameforge_get_index",
                "gameforge_resume_session",
                "gameforge_create_doc",
                "gameforge_update_doc",
                "gameforge_append_story_note",
                "gameforge_sync_index",
                "gamemaker_inspect_project",
                "gamemaker_create_script",
                "gamemaker_create_object",
            ],
        },
        {
            "engine": "blender",
            "server_name": _server_key_for("blender"),
            "display_name": "GameForge Blender MCP Server (Modelos 3D/2D + Importação para Engines + Hub Vivo)",
            "bridge_script": BLENDER_BRIDGE_REL_PATH,
            "serve_command": "python3 -m gameforge mcp serve --engine blender --project-dir .",
            "tools": [
                "gameforge_get_index",
                "gameforge_resume_session",
                "gameforge_create_doc",
                "gameforge_update_doc",
                "gameforge_append_story_note",
                "gameforge_sync_index",
                "blender_configure_path",
                "blender_init_art_bible",
                "blender_inspect_workspace",
                "blender_create_asset_doc",
                "blender_create_model_script",
                "blender_run_script",
                "blender_render_turnaround",
                "blender_inspect_asset_qa",
                "blender_import_to_engine",
                "blender_queue_editor_command",
            ],
        },
    ]


def _detect_local_pythonpath() -> str | None:
    """Retorna o diretório `src/` quando GameForge roda de checkout local (fora de site-packages)."""
    pkg_parent = Path(__file__).resolve().parents[1]
    parts_lower = {p.lower() for p in pkg_parent.parts}
    if "site-packages" in parts_lower or "dist-packages" in parts_lower:
        return None
    if (pkg_parent / "gameforge" / "__init__.py").is_file():
        return str(pkg_parent)
    return None


def _install_engine_bridge_only(project_root: Path, engine: str, *, force: bool = False) -> str | None:
    """Instala apenas o script de bridge do Editor sem sobrescrever manifest.json/ProjectSettings."""
    if engine == "blender":
        res = install_blender_bridge(project_root, force=force)
        return str(res["bridge_path"])
    if engine in ("unity", "unreal-5.9"):
        from gameforge.scaffolder import build_starter_files

        try:
            project_name = load_state(project_root).project_name
        except ProjectNotFoundError:
            project_name = project_root.resolve().name or "GameForgeProject"
        starter = build_starter_files(engine, project_name)
        bridge_rel = (
            "Assets/Editor/GameForgeMcpBridge.cs"
            if engine == "unity"
            else "Content/Python/gameforge_mcp_bridge.py"
        )
        content = starter.get(bridge_rel)
        if content is not None:
            abs_bridge = safe_resolve_relative(project_root, bridge_rel)
            if force or not abs_bridge.exists():
                atomic_write_text(abs_bridge, content)
            return bridge_rel
    return None


def init_mcp_config(
    project_root: Path,
    *,
    engine: str,
    client: str = "all",
    force: bool = False,
    install_bridge: bool = False,
) -> dict[str, Any]:
    """Gera `.gameforge/mcp/mcp-config.json` (e `.mcp.json` se aplicável), cria pastas de bridge e atualiza `state.json`."""
    clean_engine = _validate_mcp_engine(engine, allow_auto=False)
    clean_client = client.strip().lower()
    if clean_client not in SUPPORTED_MCP_CLIENTS:
        raise InvalidPhaseError(
            f"Cliente MCP inválido: `{client}`.",
            suggestion=f"Use um cliente válido: {', '.join(SUPPORTED_MCP_CLIENTS)}.",
        )

    bridge_rel = _bridge_dir_rel(clean_engine)
    inbox_abs = safe_resolve_relative(project_root, f"{bridge_rel}/inbox")
    outbox_abs = safe_resolve_relative(project_root, f"{bridge_rel}/outbox")
    inbox_abs.mkdir(parents=True, exist_ok=True)
    outbox_abs.mkdir(parents=True, exist_ok=True)

    server_key = _server_key_for(clean_engine)
    server_env: dict[str, str] = {
        "GAMEFORGE_MCP_ENGINE": clean_engine,
    }
    local_pythonpath = _detect_local_pythonpath()
    if local_pythonpath:
        server_env["PYTHONPATH"] = local_pythonpath

    server_entry = {
        "command": "python3",
        "args": ["-m", "gameforge", "mcp", "serve", "--engine", clean_engine, "--project-dir", "."],
        "env": server_env,
    }

    config_abs = safe_resolve_relative(project_root, MCP_CONFIG_REL_PATH)
    existing_cfg: dict[str, Any] = {"mcpServers": {}}
    if config_abs.is_file() and not force:
        try:
            loaded = json.loads(config_abs.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("mcpServers"), dict):
                existing_cfg = loaded
        except (OSError, json.JSONDecodeError):
            existing_cfg = {"mcpServers": {}}

    existing_cfg.setdefault("mcpServers", {})[server_key] = server_entry
    atomic_write_json(config_abs, existing_cfg)

    written_files = [MCP_CONFIG_REL_PATH]

    if clean_client in ("claude", "cursor", "all"):
        root_mcp_abs = safe_resolve_relative(project_root, ".mcp.json")
        root_cfg: dict[str, Any] = {"mcpServers": {}}
        if root_mcp_abs.is_file() and not force:
            try:
                loaded_root = json.loads(root_mcp_abs.read_text(encoding="utf-8"))
                if isinstance(loaded_root, dict) and isinstance(loaded_root.get("mcpServers"), dict):
                    root_cfg = loaded_root
            except (OSError, json.JSONDecodeError):
                root_cfg = {"mcpServers": {}}
        root_cfg.setdefault("mcpServers", {})[server_key] = server_entry
        atomic_write_json(root_mcp_abs, root_cfg)
        written_files.append(".mcp.json")

    installed_bridge_path: str | None = None
    if install_bridge:
        installed_bridge_path = _install_engine_bridge_only(project_root, clean_engine, force=force)
        if installed_bridge_path and installed_bridge_path not in written_files:
            written_files.append(installed_bridge_path)

    now = utc_local_now_iso()
    try:
        state = load_state(project_root)
        state.mcp_servers[clean_engine] = {
            "server_name": server_key,
            "config_path": MCP_CONFIG_REL_PATH,
            "bridge_dir": bridge_rel,
            "bridge_script": installed_bridge_path,
            "client": clean_client,
            "initialized_at": now,
        }
        state.updated_at = now
        save_state(project_root, state)
        refresh_game_index_if_present(project_root)
    except ProjectNotFoundError:
        pass

    return {
        "engine": clean_engine,
        "server_name": server_key,
        "client": clean_client,
        "config_path": MCP_CONFIG_REL_PATH,
        "written_files": written_files,
        "installed_bridge_path": installed_bridge_path,
        "bridge_inbox": f"{bridge_rel}/inbox",
        "bridge_outbox": f"{bridge_rel}/outbox",
        "server_entry": server_entry,
    }


def get_mcp_status(project_root: Path) -> dict[str, Any]:
    """Reporta estado dos servidores MCP e bridges configurados no workspace."""
    config_abs = safe_resolve_relative(project_root, MCP_CONFIG_REL_PATH)
    configured_servers: dict[str, Any] = {}
    if config_abs.is_file():
        try:
            data = json.loads(config_abs.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("mcpServers"), dict):
                configured_servers = data["mcpServers"]
        except (OSError, json.JSONDecodeError):
            configured_servers = {}

    selected_engine: str | None = None
    state_mcp: dict[str, Any] = {}
    try:
        state = load_state(project_root)
        selected_engine = state.selected_engine
        state_mcp = dict(state.mcp_servers)
    except ProjectNotFoundError:
        pass

    bridges: dict[str, Any] = {}
    for eng in SUPPORTED_MCP_ENGINES:
        rel = _bridge_dir_rel(eng)
        inbox = safe_resolve_relative(project_root, f"{rel}/inbox")
        outbox = safe_resolve_relative(project_root, f"{rel}/outbox")
        bridges[eng] = {
            "bridge_dir": rel,
            "ready": inbox.is_dir() and outbox.is_dir(),
            "pending_inbox": len(list(inbox.glob("*.json"))) if inbox.is_dir() else 0,
            "completed_outbox": len(list(outbox.glob("*.json"))) if outbox.is_dir() else 0,
        }

    return {
        "selected_engine": selected_engine,
        "config_exists": config_abs.is_file(),
        "config_path": MCP_CONFIG_REL_PATH,
        "root_mcp_exists": safe_resolve_relative(project_root, ".mcp.json").is_file(),
        "configured_servers": list(configured_servers.keys()),
        "registered_in_state": state_mcp,
        "bridges": bridges,
    }


def _queue_bridge_command(
    project_root: Path,
    engine: str,
    action: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    clean_action = action.strip()
    if not clean_action:
        raise InvalidPhaseError("O campo `action` do comando de bridge não pode ser vazio.")

    bridge_rel = _bridge_dir_rel(engine)
    inbox_abs = safe_resolve_relative(project_root, f"{bridge_rel}/inbox")
    outbox_abs = safe_resolve_relative(project_root, f"{bridge_rel}/outbox")
    inbox_abs.mkdir(parents=True, exist_ok=True)
    outbox_abs.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    cmd_id = f"cmd-{stamp}"
    payload = {
        "command_id": cmd_id,
        "engine": engine,
        "action": clean_action,
        "params": params or {},
        "queued_at": utc_local_now_iso(),
    }
    rel_file = f"{bridge_rel}/inbox/{cmd_id}.json"
    atomic_write_json(safe_resolve_relative(project_root, rel_file), payload)

    outbox_results = sorted(p.name for p in outbox_abs.glob("*.json"))[-5:]
    return {
        "queued": True,
        "command_id": cmd_id,
        "engine": engine,
        "action": clean_action,
        "inbox_path": rel_file,
        "recent_outbox_files": outbox_results,
    }


class GameForgeMcpServer:
    """Servidor MCP JSON-RPC 2.0 real para Unity e Unreal Engine 5.9 integrado ao Hub Vivo."""

    def __init__(self, project_root: Path, engine: str = "auto") -> None:
        self.project_root = project_root.resolve()
        self.engine = _resolve_runtime_engine(self.project_root, engine)
        self.server_name = f"gameforge-{self.engine}-mcp"

    def _tool_definitions(self) -> list[dict[str, Any]]:
        shared: list[dict[str, Any]] = [
            {
                "name": "gameforge_get_index",
                "description": "Lê o índice mestre compacto docs/GAME_INDEX.md para orientar a IA sem perder contexto.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "gameforge_resume_session",
                "description": "Retorna o briefing instantâneo de retomada (índice, mecânica/cenário ativo, pendências e próximos passos).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "gameforge_create_doc",
                "description": "Cria um MD modular (mechanic, enemy, world, system, asset, story) com perguntas de alinhamento e sincroniza docs/GAME_INDEX.md.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": ["mechanic", "enemy", "world", "system", "asset", "story"]},
                        "slug": {"type": "string"},
                        "title": {"type": "string"},
                        "summary": {"type": "string"},
                        "active": {"type": "boolean"},
                    },
                    "required": ["category", "slug", "title"],
                },
            },
            {
                "name": "gameforge_update_doc",
                "description": "Atualiza status, o que está certo (approved), o que foi feito (done), o que falta (todo) e notas de um MD modular.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": ["mechanic", "enemy", "world", "system", "asset", "story"]},
                        "slug": {"type": "string"},
                        "status": {"type": "string", "enum": ["planned", "in_progress", "done", "blocked"]},
                        "approved": {"type": "array", "items": {"type": "string"}},
                        "done": {"type": "array", "items": {"type": "string"}},
                        "todo": {"type": "array", "items": {"type": "string"}},
                        "note": {"type": "string"},
                        "active": {"type": "boolean"},
                    },
                    "required": ["category", "slug"],
                },
            },
            {
                "name": "gameforge_append_story_note",
                "description": "Registra decisão criativa ou ideia na história viva (docs/story/historia.md) e sincroniza docs/GAME_INDEX.md.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "note": {"type": "string"},
                        "summary": {"type": "string"},
                    },
                    "required": ["note"],
                },
            },
            {
                "name": "gameforge_sync_index",
                "description": "Sincroniza e compacta docs/GAME_INDEX.md (<= 120 linhas).",
                "inputSchema": {
                    "type": "object",
                    "properties": {"max_lines": {"type": "integer"}},
                },
            },
        ]

        if self.engine == "unity":
            specific: list[dict[str, Any]] = [
                {
                    "name": "unity_inspect_project",
                    "description": "Inspeciona ProjectSettings/ProjectVersion.txt, Packages/manifest.json e ponte MCP do projeto Unity.",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "unity_list_scenes_and_scripts",
                    "description": "Lista cenas (.unity), prefabs (.prefab) e scripts C# (.cs) dentro de Assets/.",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "unity_create_script",
                    "description": "Cria um script C# seguro em Assets/Scripts/ (MonoBehaviour ou ScriptableObject) opcionalmente ligado a um MD de mecânica.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "class_name": {"type": "string"},
                            "subfolder": {"type": "string"},
                            "base_class": {"type": "string", "enum": ["MonoBehaviour", "ScriptableObject"]},
                            "namespace": {"type": "string"},
                            "summary": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["class_name"],
                    },
                },
                {
                    "name": "unity_queue_editor_command",
                    "description": "Enfileira um comando JSON na ponte .gameforge/mcp/unity-bridge/inbox/ para Assets/Editor/GameForgeMcpBridge.cs.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "action": {"type": "string"},
                            "params": {"type": "object"},
                        },
                        "required": ["action"],
                    },
                },
            ]
        elif self.engine == "unreal-5.9":
            specific = [
                {
                    "name": "unreal_inspect_project",
                    "description": "Inspeciona o arquivo .uproject (confirmando Unreal Engine 5.9), módulos C++, plugins e scripts Python Editor.",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "unreal_create_cpp_class",
                    "description": "Cria par .h/.cpp C++ padrão Unreal Engine 5.9 (UCLASS AActor/ACharacter/UActorComponent/UGameInstanceSubsystem) em Source/<Module>/.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "class_name": {"type": "string"},
                            "module_name": {"type": "string"},
                            "base_class": {
                                "type": "string",
                                "enum": ["AActor", "ACharacter", "UActorComponent", "UGameInstanceSubsystem"],
                            },
                            "summary": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["class_name"],
                    },
                },
                {
                    "name": "unreal_create_editor_python_script",
                    "description": "Cria script Python de automação do Editor Unreal Engine 5.9 (`import unreal`) em Content/Python/.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "script_name": {"type": "string"},
                            "summary": {"type": "string"},
                            "body": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["script_name"],
                    },
                },
                {
                    "name": "unreal_queue_editor_command",
                    "description": "Enfileira um comando JSON na ponte .gameforge/mcp/unreal-5.9-bridge/inbox/ para Content/Python/gameforge_mcp_bridge.py.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "action": {"type": "string"},
                            "params": {"type": "object"},
                        },
                        "required": ["action"],
                    },
                },
            ]
        elif self.engine == "godot4-2d":
            specific = [
                {
                    "name": "godot_inspect_project",
                    "description": "Inspeciona project.godot, cenas (.tscn) e scripts GDScript (.gd) do projeto Godot 4.",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "godot_create_script",
                    "description": "Cria um script GDScript (.gd) seguro em scripts/ para Godot 4.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "script_name": {"type": "string"},
                            "subfolder": {"type": "string"},
                            "base_class": {"type": "string", "enum": list(GODOT_BASE_CLASSES)},
                            "summary": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["script_name"],
                    },
                },
            ]
        elif self.engine == "gamemaker":
            specific = [
                {
                    "name": "gamemaker_inspect_project",
                    "description": "Inspeciona o arquivo .yyp do GameMaker, listando objetos, scripts GML, rooms e sprites.",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "gamemaker_create_script",
                    "description": "Cria um script GML (.gml + .yy) em scripts/<nome>/ e registra no arquivo .yyp.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "script_name": {"type": "string"},
                            "summary": {"type": "string"},
                            "body": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["script_name"],
                    },
                },
                {
                    "name": "gamemaker_create_object",
                    "description": "Cria um objeto GameMaker (.yy + Create_0.gml + Step_0.gml) em objects/<nome>/ e registra no arquivo .yyp.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "object_name": {"type": "string"},
                            "summary": {"type": "string"},
                            "create_code": {"type": "string"},
                            "step_code": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["object_name"],
                    },
                },
            ]
        else:
            specific = [
                {
                    "name": "blender_configure_path",
                    "description": "Configura e valida a pasta/executável do Blender, o formato de exportação (glb, fbx, obj, png_sprite) e a pasta de importação na engine.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "blender_path": {"type": "string"},
                            "export_format": {"type": "string", "enum": list(SUPPORTED_EXPORT_FORMATS)},
                            "import_dir": {"type": "string"},
                        },
                    },
                },
                {
                    "name": "blender_inspect_workspace",
                    "description": "Inspeciona se a pasta do Blender está configurada, arquivos .blend, scripts bpy, exports, MDs de assets e ponte MCP.",
                    "inputSchema": {"type": "object", "properties": {}},
                },
                {
                    "name": "blender_create_asset_doc",
                    "description": "Cria um MD de asset/modelo em docs/assets/<slug>.md com perguntas de alinhamento visual e sincroniza docs/GAME_INDEX.md.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "slug": {"type": "string"},
                            "title": {"type": "string"},
                            "summary": {"type": "string"},
                            "active": {"type": "boolean"},
                        },
                        "required": ["slug", "title"],
                    },
                },
                {
                    "name": "blender_init_art_bible",
                    "description": "Cria/atualiza docs/assets/ART_BIBLE.md com direção visual, paleta, escala real, poly budgets e fluxo 3D padrão (procedural/hybrid/copilot).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "style": {"type": "string"},
                            "camera": {"type": "string"},
                            "default_workflow": {"type": "string", "enum": list(WORKFLOW_MODES)},
                            "primary_color": {"type": "string"},
                            "secondary_color": {"type": "string"},
                            "accent_color": {"type": "string"},
                            "reference_notes": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                    },
                },
                {
                    "name": "blender_create_model_script",
                    "description": "Gera um script Blender profissional (bmesh + modificadores + PBR + UV + LOD/colisor + turnaround 4 ângulos + QA JSON) nos modos procedural, hybrid (Image-to-3D/base mesh) ou copilot + atualiza docs/assets/<slug>.md.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "slug": {"type": "string"},
                            "title": {"type": "string"},
                            "preset": {"type": "string", "enum": list(MODEL_PRESETS)},
                            "style": {"type": "string"},
                            "workflow_mode": {"type": "string", "enum": list(WORKFLOW_MODES)},
                            "export_format": {"type": "string", "enum": list(SUPPORTED_EXPORT_FORMATS)},
                            "primary_color": {"type": "string"},
                            "secondary_color": {"type": "string"},
                            "accent_color": {"type": "string"},
                            "scale": {"type": "number"},
                            "target_height": {"type": "number"},
                            "poly_budget": {"type": "integer"},
                            "source_mesh": {"type": "string"},
                            "reference_front": {"type": "string"},
                            "reference_side": {"type": "string"},
                            "with_lods": {"type": "boolean"},
                            "with_collider": {"type": "boolean"},
                            "render_turnaround": {"type": "boolean"},
                            "notes": {"type": "string"},
                            "overwrite": {"type": "boolean"},
                        },
                        "required": ["slug"],
                    },
                },
                {
                    "name": "blender_run_script",
                    "description": "Executa um script Blender (.py) em modo headless (`blender --background --python`) usando a pasta configurada do Blender.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "script_path": {"type": "string"},
                            "timeout_s": {"type": "number"},
                        },
                        "required": ["script_path"],
                    },
                },
                {
                    "name": "blender_render_turnaround",
                    "description": "Renderiza turnaround de 4 ângulos (front, side, back, three_quarter) em PNG transparente para revisão visual com o criador.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "slug": {"type": "string"},
                            "blend_path": {"type": "string"},
                            "resolution": {"type": "integer"},
                            "run_now": {"type": "boolean"},
                            "timeout_s": {"type": "number"},
                        },
                        "required": ["slug"],
                    },
                },
                {
                    "name": "blender_inspect_asset_qa",
                    "description": "Audita qualidade técnica 3D (poly budget, UV, escala aplicada, pivô Z=0, N-gons, arestas non-manifold) e registra o veredito em docs/assets/<slug>.md.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "slug": {"type": "string"},
                            "blend_path": {"type": "string"},
                            "preset": {"type": "string", "enum": list(MODEL_PRESETS)},
                            "poly_budget": {"type": "integer"},
                            "run_blender": {"type": "boolean"},
                            "timeout_s": {"type": "number"},
                        },
                        "required": ["slug"],
                    },
                },
                {
                    "name": "blender_import_to_engine",
                    "description": "Importa o modelo/sprite exportado do Blender para a pasta da engine ativa (Unity Assets/Models ou Assets/Sprites, Unreal Content/Models, Godot, GameMaker), atualiza docs/assets/<slug>.md e dispara refresh na Unity.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "slug": {"type": "string"},
                            "source_path": {"type": "string"},
                            "export_format": {"type": "string", "enum": list(SUPPORTED_EXPORT_FORMATS)},
                            "engine": {"type": "string"},
                        },
                        "required": ["slug"],
                    },
                },
                {
                    "name": "blender_queue_editor_command",
                    "description": "Enfileira um comando JSON na ponte .gameforge/mcp/blender-bridge/inbox/ para assets/blender/gameforge_blender_bridge.py.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "action": {"type": "string"},
                            "params": {"type": "object"},
                        },
                        "required": ["action"],
                    },
                },
            ]

        return [*shared, *specific]

    def _list_resources(self) -> list[dict[str, Any]]:
        resources: list[dict[str, Any]] = [
            {
                "uri": "gameforge://index",
                "name": "Índice Mestre do Jogo (docs/GAME_INDEX.md)",
                "mimeType": "text/markdown",
            },
            {
                "uri": "gameforge://story",
                "name": "História & Ideias Vivas (docs/story/historia.md)",
                "mimeType": "text/markdown",
            },
            {
                "uri": "gameforge://state",
                "name": "Estado do Projeto (.gameforge/state.json)",
                "mimeType": "application/json",
            },
        ]
        try:
            for doc in list_hub_docs(self.project_root):
                resources.append(
                    {
                        "uri": f"gameforge://doc/{doc['category']}/{doc['slug']}",
                        "name": f"{doc['title']} ({doc['path']})",
                        "mimeType": "text/markdown",
                    }
                )
        except ProjectNotFoundError:
            pass
        return resources

    def _read_resource(self, uri: str) -> dict[str, Any]:
        if uri == "gameforge://index":
            target = safe_resolve_relative(self.project_root, GAME_INDEX_REL_PATH)
            text = target.read_text(encoding="utf-8") if target.is_file() else "docs/GAME_INDEX.md ainda não criado."
            return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": text}]}
        if uri == "gameforge://story":
            target = safe_resolve_relative(self.project_root, STORY_REL_PATH)
            text = target.read_text(encoding="utf-8") if target.is_file() else "docs/story/historia.md ainda não criado."
            return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": text}]}
        if uri == "gameforge://state":
            state = load_state(self.project_root)
            return {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(state.to_dict(), indent=2, ensure_ascii=False),
                    }
                ]
            }
        if uri.startswith("gameforge://doc/"):
            rest = uri.removeprefix("gameforge://doc/")
            parts = rest.split("/", 1)
            if len(parts) != 2:
                raise InvalidPhaseError(f"URI de documento inválida: `{uri}`.")
            cat, slug = parts
            docs = list_hub_docs(self.project_root, category=cat)
            found = next((d for d in docs if d["slug"] == slug), None)
            if found is None:
                raise InvalidPhaseError(f"Recurso `{uri}` não encontrado.")
            target = safe_resolve_relative(self.project_root, found["path"])
            return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": target.read_text(encoding="utf-8")}]}
        raise InvalidPhaseError(f"URI MCP desconhecida: `{uri}`.")

    def _unity_inspect(self) -> dict[str, Any]:
        ver_path = safe_resolve_relative(self.project_root, "ProjectSettings/ProjectVersion.txt")
        manifest_path = safe_resolve_relative(self.project_root, "Packages/manifest.json")
        bridge_path = safe_resolve_relative(self.project_root, "Assets/Editor/GameForgeMcpBridge.cs")
        version_text = ver_path.read_text(encoding="utf-8").strip() if ver_path.is_file() else None
        packages: dict[str, Any] = {}
        if manifest_path.is_file():
            try:
                packages = json.loads(manifest_path.read_text(encoding="utf-8")).get("dependencies", {})
            except (OSError, json.JSONDecodeError):
                packages = {}
        return {
            "engine": "unity",
            "project_version": version_text,
            "packages_count": len(packages),
            "packages": packages,
            "bridge_script_present": bridge_path.is_file(),
            "bridge_script_path": "Assets/Editor/GameForgeMcpBridge.cs",
        }

    def _unity_list_assets(self) -> dict[str, Any]:
        assets_dir = safe_resolve_relative(self.project_root, "Assets")
        if not assets_dir.is_dir():
            return {"scenes": [], "prefabs": [], "scripts": []}
        scenes = sorted(p.relative_to(self.project_root).as_posix() for p in assets_dir.rglob("*.unity"))
        prefabs = sorted(p.relative_to(self.project_root).as_posix() for p in assets_dir.rglob("*.prefab"))
        scripts = sorted(p.relative_to(self.project_root).as_posix() for p in assets_dir.rglob("*.cs"))
        return {"scenes": scenes, "prefabs": prefabs, "scripts": scripts}

    def _unity_create_script(self, args: dict[str, Any]) -> dict[str, Any]:
        class_name = str(args.get("class_name", "")).strip()
        if not IDENTIFIER_RE.match(class_name):
            raise InvalidPhaseError(f"Nome de classe C# inválido: `{class_name}`.")
        base_class = str(args.get("base_class", "MonoBehaviour")).strip() or "MonoBehaviour"
        if base_class not in ("MonoBehaviour", "ScriptableObject"):
            raise InvalidPhaseError(f"Classe base Unity inválida: `{base_class}`.")
        subfolder = str(args.get("subfolder", "")).strip().strip("/")
        namespace = str(args.get("namespace", "GameForge.Game")).strip() or "GameForge.Game"
        summary = str(args.get("summary", f"Script Unity {class_name} gerado via GameForge MCP.")).strip()
        overwrite = bool(args.get("overwrite", False))

        rel_path = f"Assets/Scripts/{subfolder}/{class_name}.cs" if subfolder else f"Assets/Scripts/{class_name}.cs"
        abs_path = safe_resolve_relative(self.project_root, rel_path)
        if abs_path.exists() and not overwrite:
            raise InvalidPhaseError(f"Script `{rel_path}` já existe. Informe `overwrite: true` para substituir.")

        attr = (
            f'    [CreateAssetMenu(fileName = "{class_name}", menuName = "GameForge/{class_name}")]\n'
            if base_class == "ScriptableObject"
            else ""
        )
        body = (
            "        private void Start()\n        {\n        }\n\n"
            "        private void Update()\n        {\n        }\n"
            if base_class == "MonoBehaviour"
            else "        public string description = \"\";\n"
        )
        content = (
            "using UnityEngine;\n\n"
            f"namespace {namespace}\n"
            "{\n"
            "    /// <summary>\n"
            f"    /// {summary}\n"
            "    /// </summary>\n"
            f"{attr}"
            f"    public class {class_name} : {base_class}\n"
            "    {\n"
            f"{body}"
            "    }\n"
            "}\n"
        )
        atomic_write_text(abs_path, content)
        return {"created": True, "path": normalize_relative_posix(self.project_root, rel_path), "class_name": class_name}

    def _find_uproject(self) -> Path | None:
        matches = sorted(self.project_root.glob("*.uproject"))
        return matches[0] if matches else None

    def _unreal_inspect(self) -> dict[str, Any]:
        uproject_path = self._find_uproject()
        uproject_data: dict[str, Any] = {}
        if uproject_path and uproject_path.is_file():
            try:
                uproject_data = json.loads(uproject_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                uproject_data = {}

        bridge_path = safe_resolve_relative(self.project_root, "Content/Python/gameforge_mcp_bridge.py")
        source_dir = safe_resolve_relative(self.project_root, "Source")
        cpp_files = (
            sorted(p.relative_to(self.project_root).as_posix() for p in source_dir.rglob("*") if p.suffix in (".h", ".cpp"))
            if source_dir.is_dir()
            else []
        )
        py_dir = safe_resolve_relative(self.project_root, "Content/Python")
        py_scripts = (
            sorted(p.relative_to(self.project_root).as_posix() for p in py_dir.rglob("*.py"))
            if py_dir.is_dir()
            else []
        )
        return {
            "engine": "unreal-5.9",
            "uproject_path": uproject_path.name if uproject_path else None,
            "engine_association": uproject_data.get("EngineAssociation"),
            "is_unreal_5_9": str(uproject_data.get("EngineAssociation", "")) == "5.9",
            "modules": [m.get("Name") for m in uproject_data.get("Modules", []) if isinstance(m, dict)],
            "plugins": [
                {"name": p.get("Name"), "enabled": bool(p.get("Enabled"))}
                for p in uproject_data.get("Plugins", [])
                if isinstance(p, dict)
            ],
            "bridge_script_present": bridge_path.is_file(),
            "cpp_files": cpp_files,
            "python_editor_scripts": py_scripts,
        }

    def _unreal_create_cpp_class(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_name = str(args.get("class_name", "")).strip()
        if not IDENTIFIER_RE.match(raw_name):
            raise InvalidPhaseError(f"Nome de classe C++ inválido: `{raw_name}`.")
        base_class = str(args.get("base_class", "AActor")).strip() or "AActor"
        if base_class not in UNREAL_BASE_CLASSES:
            raise InvalidPhaseError(
                f"Classe base Unreal inválida: `{base_class}`. Use: {', '.join(UNREAL_BASE_CLASSES.keys())}."
            )
        prefix, base_header, parent_type = UNREAL_BASE_CLASSES[base_class]
        ue_class_name = raw_name if raw_name.startswith(prefix) else f"{prefix}{raw_name}"
        file_stem = raw_name[1:] if raw_name.startswith(prefix) and len(raw_name) > 1 else raw_name

        module_name = str(args.get("module_name", "")).strip()
        if not module_name:
            info = self._unreal_inspect()
            mods = info.get("modules") or []
            module_name = str(mods[0]) if mods else "GameForgeModule"
        if not IDENTIFIER_RE.match(module_name):
            raise InvalidPhaseError(f"Nome de módulo Unreal inválido: `{module_name}`.")

        summary = str(args.get("summary", f"Classe Unreal Engine 5.9 {ue_class_name} gerada via GameForge MCP.")).strip()
        overwrite = bool(args.get("overwrite", False))

        h_rel = f"Source/{module_name}/Public/{file_stem}.h"
        cpp_rel = f"Source/{module_name}/Private/{file_stem}.cpp"
        h_abs = safe_resolve_relative(self.project_root, h_rel)
        cpp_abs = safe_resolve_relative(self.project_root, cpp_rel)
        if (h_abs.exists() or cpp_abs.exists()) and not overwrite:
            raise InvalidPhaseError(f"Arquivos `{h_rel}` ou `{cpp_rel}` já existem. Informe `overwrite: true`.")

        api_macro = f"{module_name.upper()}_API"
        h_content = f"""#pragma once

#include "CoreMinimal.h"
#include "{base_header}"
#include "{file_stem}.generated.h"

/**
 * {summary}
 * Alvo: Unreal Engine 5.9
 */
UCLASS(Blueprintable)
class {api_macro} {ue_class_name} : public {parent_type}
{{
\tGENERATED_BODY()

public:
\t{ue_class_name}();
}};
"""
        cpp_content = f"""#include "{file_stem}.h"

{ue_class_name}::{ue_class_name}()
{{
}}
"""
        atomic_write_text(h_abs, h_content)
        atomic_write_text(cpp_abs, cpp_content)
        return {
            "created": True,
            "engine": "unreal-5.9",
            "class_name": ue_class_name,
            "module_name": module_name,
            "header_path": normalize_relative_posix(self.project_root, h_rel),
            "source_path": normalize_relative_posix(self.project_root, cpp_rel),
        }

    def _unreal_create_python_script(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_name = str(args.get("script_name", "")).strip()
        clean_stem = raw_name.removesuffix(".py")
        if not IDENTIFIER_RE.match(clean_stem):
            raise InvalidPhaseError(f"Nome de script Python Editor inválido: `{raw_name}`.")
        summary = str(args.get("summary", f"Script Editor Unreal Engine 5.9 `{clean_stem}`.")).strip()
        body = str(args.get("body", "unreal.log('GameForge UE 5.9 script executado com sucesso.')")).strip()
        overwrite = bool(args.get("overwrite", False))

        rel_path = f"Content/Python/{clean_stem}.py"
        abs_path = safe_resolve_relative(self.project_root, rel_path)
        if abs_path.exists() and not overwrite:
            raise InvalidPhaseError(f"Script `{rel_path}` já existe. Informe `overwrite: true`.")

        content = f'''"""{summary} (Unreal Engine 5.9 Editor Python Script)."""

import unreal


def run() -> None:
    {body}


if __name__ == "__main__":
    run()
'''
        atomic_write_text(abs_path, content)
        return {"created": True, "engine": "unreal-5.9", "path": normalize_relative_posix(self.project_root, rel_path)}

    def _godot_inspect(self) -> dict[str, Any]:
        proj_path = safe_resolve_relative(self.project_root, "project.godot")
        proj_text = proj_path.read_text(encoding="utf-8") if proj_path.is_file() else ""
        name_match = re.search(r'^config/name="([^"]+)"', proj_text, re.MULTILINE)
        main_match = re.search(r'^run/main_scene="([^"]+)"', proj_text, re.MULTILINE)
        scenes = sorted(p.relative_to(self.project_root).as_posix() for p in self.project_root.rglob("*.tscn"))
        scripts = sorted(p.relative_to(self.project_root).as_posix() for p in self.project_root.rglob("*.gd"))
        return {
            "engine": "godot4-2d",
            "project_godot_present": proj_path.is_file(),
            "project_name": name_match.group(1) if name_match else None,
            "main_scene": main_match.group(1) if main_match else None,
            "scenes": scenes,
            "scripts": scripts,
        }

    def _godot_create_script(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_name = str(args.get("script_name", "")).strip()
        clean_stem = raw_name.removesuffix(".gd")
        if not IDENTIFIER_RE.match(clean_stem):
            raise InvalidPhaseError(f"Nome de script GDScript inválido: `{raw_name}`.")
        base_class = str(args.get("base_class", "Node2D")).strip() or "Node2D"
        if base_class not in GODOT_BASE_CLASSES:
            raise InvalidPhaseError(
                f"Classe base Godot inválida: `{base_class}`. Use: {', '.join(GODOT_BASE_CLASSES)}."
            )
        subfolder = str(args.get("subfolder", "")).strip().strip("/")
        summary = str(args.get("summary", f"Script Godot 4 {clean_stem} gerado via GameForge MCP.")).strip()
        overwrite = bool(args.get("overwrite", False))

        rel_path = f"scripts/{subfolder}/{clean_stem}.gd" if subfolder else f"scripts/{clean_stem}.gd"
        abs_path = safe_resolve_relative(self.project_root, rel_path)
        if abs_path.exists() and not overwrite:
            raise InvalidPhaseError(f"Script `{rel_path}` já existe. Informe `overwrite: true` para substituir.")

        content = (
            f"extends {base_class}\n\n"
            f"# {summary}\n\n"
            "func _ready() -> void:\n"
            "\tpass\n\n"
            "func _physics_process(_delta: float) -> void:\n"
            "\tpass\n"
        )
        atomic_write_text(abs_path, content)
        return {
            "created": True,
            "engine": "godot4-2d",
            "base_class": base_class,
            "path": normalize_relative_posix(self.project_root, rel_path),
        }

    def _find_yyp(self) -> Path | None:
        matches = sorted(self.project_root.glob("*.yyp"))
        return matches[0] if matches else None

    def _register_gamemaker_resource(self, res_name: str, res_path: str) -> bool:
        yyp_path = self._find_yyp()
        if yyp_path is None or not yyp_path.is_file():
            return False
        try:
            data = json.loads(yyp_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        if not isinstance(data, dict):
            return False
        resources = data.setdefault("resources", [])
        if not isinstance(resources, list):
            return False
        already = any(
            isinstance(item, dict) and isinstance(item.get("id"), dict) and item["id"].get("name") == res_name
            for item in resources
        )
        if not already:
            resources.append({"id": {"name": res_name, "path": res_path}})
            atomic_write_json(yyp_path, data)
        return True

    def _gamemaker_inspect(self) -> dict[str, Any]:
        yyp_path = self._find_yyp()
        yyp_data: dict[str, Any] = {}
        if yyp_path and yyp_path.is_file():
            try:
                yyp_data = json.loads(yyp_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                yyp_data = {}

        objects_dir = safe_resolve_relative(self.project_root, "objects")
        scripts_dir = safe_resolve_relative(self.project_root, "scripts")
        rooms_dir = safe_resolve_relative(self.project_root, "rooms")
        sprites_dir = safe_resolve_relative(self.project_root, "sprites")
        return {
            "engine": "gamemaker",
            "yyp_path": yyp_path.name if yyp_path else None,
            "project_name": yyp_data.get("name"),
            "ide_version": (yyp_data.get("MetaData") or {}).get("IDEVersion") if isinstance(yyp_data.get("MetaData"), dict) else None,
            "resources_count": len(yyp_data.get("resources", [])) if isinstance(yyp_data.get("resources"), list) else 0,
            "objects": sorted(p.relative_to(self.project_root).as_posix() for p in objects_dir.rglob("*.yy")) if objects_dir.is_dir() else [],
            "scripts": sorted(p.relative_to(self.project_root).as_posix() for p in scripts_dir.rglob("*.gml")) if scripts_dir.is_dir() else [],
            "rooms": sorted(p.relative_to(self.project_root).as_posix() for p in rooms_dir.rglob("*.yy")) if rooms_dir.is_dir() else [],
            "sprites": sorted(p.relative_to(self.project_root).as_posix() for p in sprites_dir.rglob("*.yy")) if sprites_dir.is_dir() else [],
        }

    def _gamemaker_create_script(self, args: dict[str, Any]) -> dict[str, Any]:
        raw_name = str(args.get("script_name", "")).strip()
        clean_name = raw_name.removesuffix(".gml")
        if not IDENTIFIER_RE.match(clean_name):
            raise InvalidPhaseError(f"Nome de script GML inválido: `{raw_name}`.")
        summary = str(args.get("summary", f"Script GML `{clean_name}` gerado via GameForge MCP.")).strip()
        body = str(args.get("body", "return true;")).strip()
        overwrite = bool(args.get("overwrite", False))

        gml_rel = f"scripts/{clean_name}/{clean_name}.gml"
        yy_rel = f"scripts/{clean_name}/{clean_name}.yy"
        gml_abs = safe_resolve_relative(self.project_root, gml_rel)
        yy_abs = safe_resolve_relative(self.project_root, yy_rel)
        if (gml_abs.exists() or yy_abs.exists()) and not overwrite:
            raise InvalidPhaseError(f"Script `{gml_rel}` já existe. Informe `overwrite: true`.")

        gml_content = f"/// @description {summary}\n\nfunction {clean_name}() {{\n    {body}\n}}\n"
        yy_content = json.dumps(
            {
                "$GMScript": "v1",
                "%Name": clean_name,
                "isCompatibility": False,
                "isDnD": False,
                "name": clean_name,
                "parent": {"name": "Scripts", "path": "folders/Scripts.yy"},
                "resourceType": "GMScript",
                "resourceVersion": "2.0",
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n"
        atomic_write_text(gml_abs, gml_content)
        atomic_write_text(yy_abs, yy_content)
        registered = self._register_gamemaker_resource(clean_name, yy_rel)
        return {
            "created": True,
            "engine": "gamemaker",
            "script_name": clean_name,
            "gml_path": normalize_relative_posix(self.project_root, gml_rel),
            "yy_path": normalize_relative_posix(self.project_root, yy_rel),
            "registered_in_yyp": registered,
        }

    def _gamemaker_create_object(self, args: dict[str, Any]) -> dict[str, Any]:
        clean_name = str(args.get("object_name", "")).strip()
        if not IDENTIFIER_RE.match(clean_name):
            raise InvalidPhaseError(f"Nome de objeto GameMaker inválido: `{clean_name}`.")
        summary = str(args.get("summary", f"Objeto GameMaker `{clean_name}` gerado via GameForge MCP.")).strip()
        create_code = str(args.get("create_code", "hp = 100;\nmove_speed = 3;")).strip()
        step_code = str(args.get("step_code", "// Atualize a logica do objeto aqui")).strip()
        overwrite = bool(args.get("overwrite", False))

        yy_rel = f"objects/{clean_name}/{clean_name}.yy"
        create_rel = f"objects/{clean_name}/Create_0.gml"
        step_rel = f"objects/{clean_name}/Step_0.gml"
        yy_abs = safe_resolve_relative(self.project_root, yy_rel)
        create_abs = safe_resolve_relative(self.project_root, create_rel)
        step_abs = safe_resolve_relative(self.project_root, step_rel)
        if (yy_abs.exists() or create_abs.exists() or step_abs.exists()) and not overwrite:
            raise InvalidPhaseError(f"Objeto `{clean_name}` já existe em `objects/{clean_name}/`. Informe `overwrite: true`.")

        yy_content = json.dumps(
            {
                "$GMObject": "",
                "%Name": clean_name,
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
                ],
                "managed": True,
                "name": clean_name,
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

        atomic_write_text(yy_abs, yy_content)
        atomic_write_text(create_abs, f"/// @description {summary} — Create\n{create_code}\n")
        atomic_write_text(step_abs, f"/// @description {summary} — Step\n{step_code}\n")
        registered = self._register_gamemaker_resource(clean_name, yy_rel)
        return {
            "created": True,
            "engine": "gamemaker",
            "object_name": clean_name,
            "yy_path": normalize_relative_posix(self.project_root, yy_rel),
            "create_path": normalize_relative_posix(self.project_root, create_rel),
            "step_path": normalize_relative_posix(self.project_root, step_rel),
            "registered_in_yyp": registered,
        }

    def _call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        args = arguments if isinstance(arguments, dict) else {}

        if name == "gameforge_get_index":
            target = safe_resolve_relative(self.project_root, GAME_INDEX_REL_PATH)
            if not target.is_file():
                sync_game_index(self.project_root)
            return {"path": GAME_INDEX_REL_PATH, "content": target.read_text(encoding="utf-8")}
        if name == "gameforge_resume_session":
            return build_resume_brief(self.project_root)
        if name == "gameforge_create_doc":
            return create_hub_doc(
                self.project_root,
                str(args["category"]),
                str(args["slug"]),
                str(args["title"]),
                summary=args.get("summary"),
                set_active=bool(args.get("active", True)),
            )
        if name == "gameforge_update_doc":
            return update_hub_doc(
                self.project_root,
                str(args["category"]),
                str(args["slug"]),
                status=args.get("status"),
                approved_items=args.get("approved"),
                done_items=args.get("done"),
                todo_items=args.get("todo"),
                note=args.get("note"),
                set_active=bool(args.get("active", False)),
            )
        if name == "gameforge_append_story_note":
            return append_story_note(self.project_root, str(args.get("note", "")), summary=args.get("summary"))
        if name == "gameforge_sync_index":
            return sync_game_index(self.project_root, max_lines=int(args.get("max_lines", 120)))

        if self.engine == "unity":
            if name == "unity_inspect_project":
                return self._unity_inspect()
            if name == "unity_list_scenes_and_scripts":
                return self._unity_list_assets()
            if name == "unity_create_script":
                return self._unity_create_script(args)
            if name == "unity_queue_editor_command":
                return _queue_bridge_command(
                    self.project_root, "unity", str(args.get("action", "")), args.get("params")
                )

        if self.engine == "unreal-5.9":
            if name == "unreal_inspect_project":
                return self._unreal_inspect()
            if name == "unreal_create_cpp_class":
                return self._unreal_create_cpp_class(args)
            if name == "unreal_create_editor_python_script":
                return self._unreal_create_python_script(args)
            if name == "unreal_queue_editor_command":
                return _queue_bridge_command(
                    self.project_root, "unreal-5.9", str(args.get("action", "")), args.get("params")
                )

        if self.engine == "godot4-2d":
            if name == "godot_inspect_project":
                return self._godot_inspect()
            if name == "godot_create_script":
                return self._godot_create_script(args)

        if self.engine == "gamemaker":
            if name == "gamemaker_inspect_project":
                return self._gamemaker_inspect()
            if name == "gamemaker_create_script":
                return self._gamemaker_create_script(args)
            if name == "gamemaker_create_object":
                return self._gamemaker_create_object(args)

        if self.engine == "blender":
            if name == "blender_configure_path":
                return configure_blender(
                    self.project_root,
                    blender_path=args.get("blender_path"),
                    export_format=args.get("export_format"),
                    import_dir=args.get("import_dir"),
                )
            if name == "blender_init_art_bible":
                return init_art_bible(
                    self.project_root,
                    style=str(args.get("style", "stylized")),
                    camera=str(args.get("camera", "3rd-person")),
                    primary_color=str(args.get("primary_color", "#4dabf7")),
                    secondary_color=str(args.get("secondary_color", "#2b3a4a")),
                    accent_color=str(args.get("accent_color", "#ffd43b")),
                    default_workflow=str(args.get("default_workflow", "procedural")),
                    reference_notes=args.get("reference_notes"),
                    overwrite=bool(args.get("overwrite", False)),
                )
            if name == "blender_inspect_workspace":
                return get_blender_status(self.project_root)
            if name == "blender_create_asset_doc":
                return create_hub_doc(
                    self.project_root,
                    "asset",
                    str(args["slug"]),
                    str(args["title"]),
                    summary=args.get("summary"),
                    set_active=bool(args.get("active", True)),
                )
            if name == "blender_create_model_script":
                return generate_blender_model_script(
                    self.project_root,
                    str(args["slug"]),
                    title=args.get("title"),
                    preset=str(args.get("preset", "prop")),
                    style=str(args.get("style", "stylized")),
                    workflow_mode=str(args.get("workflow_mode", "procedural")),
                    export_format=args.get("export_format"),
                    primary_color=str(args.get("primary_color", "#4dabf7")),
                    secondary_color=str(args.get("secondary_color", "#2b3a4a")),
                    accent_color=str(args.get("accent_color", "#ffd43b")),
                    scale=float(args.get("scale", 1.0)),
                    target_height=float(args["target_height"]) if args.get("target_height") is not None else None,
                    poly_budget=int(args["poly_budget"]) if args.get("poly_budget") is not None else None,
                    source_mesh=args.get("source_mesh"),
                    reference_front=args.get("reference_front"),
                    reference_side=args.get("reference_side"),
                    with_lods=bool(args.get("with_lods", False)),
                    with_collider=bool(args.get("with_collider", False)),
                    render_turnaround=bool(args.get("render_turnaround", True)),
                    notes=args.get("notes"),
                    overwrite=bool(args.get("overwrite", False)),
                )
            if name == "blender_run_script":
                return run_blender_script(
                    self.project_root,
                    str(args["script_path"]),
                    timeout_s=float(args.get("timeout_s", 120.0)),
                )
            if name == "blender_render_turnaround":
                return generate_turnaround_preview(
                    self.project_root,
                    str(args["slug"]),
                    blend_path=args.get("blend_path"),
                    resolution=int(args.get("resolution", 768)),
                    run_now=bool(args.get("run_now", True)),
                    timeout_s=float(args.get("timeout_s", 120.0)),
                )
            if name == "blender_inspect_asset_qa":
                return inspect_asset_qa(
                    self.project_root,
                    str(args["slug"]),
                    blend_path=args.get("blend_path"),
                    poly_budget=int(args["poly_budget"]) if args.get("poly_budget") is not None else None,
                    preset=str(args.get("preset", "prop")),
                    run_blender=bool(args.get("run_blender", False)),
                    timeout_s=float(args.get("timeout_s", 120.0)),
                )
            if name == "blender_import_to_engine":
                return import_asset_to_engine(
                    self.project_root,
                    str(args["slug"]),
                    source_path=args.get("source_path"),
                    export_format=args.get("export_format"),
                    engine=args.get("engine"),
                )
            if name == "blender_queue_editor_command":
                return _queue_bridge_command(
                    self.project_root, "blender", str(args.get("action", "")), args.get("params")
                )

        raise InvalidPhaseError(f"Ferramenta MCP desconhecida para `{self.engine}`: `{name}`.")

    def handle_request(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """Processa uma mensagem JSON-RPC 2.0 MCP e retorna a resposta (ou None para notificações)."""
        if not isinstance(request, dict):
            return {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Requisição JSON-RPC inválida."},
            }

        req_id = request.get("id")
        method = str(request.get("method", ""))
        params = request.get("params") or {}

        # Notificações (sem id) não retornam resposta
        if method == "notifications/initialized" or (req_id is None and method.startswith("notifications/")):
            return None

        try:
            if method == "initialize":
                result: Any = {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {
                        "name": self.server_name,
                        "version": __version__,
                        "engine": self.engine,
                    },
                }
            elif method == "ping":
                result = {}
            elif method == "resources/list":
                result = {"resources": self._list_resources()}
            elif method == "resources/read":
                result = self._read_resource(str(params.get("uri", "")))
            elif method == "tools/list":
                result = {"tools": self._tool_definitions()}
            elif method == "tools/call":
                tool_name = str(params.get("name", ""))
                tool_args = params.get("arguments") or {}
                try:
                    data = self._call_tool(tool_name, tool_args)
                    result = {
                        "content": [{"type": "text", "text": json.dumps(data, indent=2, ensure_ascii=False)}],
                        "isError": False,
                    }
                except (GameForgeError, KeyError, ValueError, PathSecurityError) as tool_exc:
                    err_text = tool_exc.format_human() if isinstance(tool_exc, GameForgeError) else str(tool_exc)
                    result = {
                        "content": [{"type": "text", "text": err_text}],
                        "isError": True,
                    }
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Método MCP não encontrado: `{method}`."},
                }

            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except (GameForgeError, ValueError, KeyError) as exc:
            msg = exc.format_human() if isinstance(exc, GameForgeError) else str(exc)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": msg},
            }

    def serve_stdio(
        self,
        *,
        input_stream: TextIO | None = None,
        output_stream: TextIO | None = None,
    ) -> int:
        """Executa loop síncrono JSON-RPC 2.0 (line-delimited JSON) sobre stdin/stdout."""
        in_io = input_stream if input_stream is not None else sys.stdin
        out_io = output_stream if output_stream is not None else sys.stdout

        for raw_line in in_io:
            line = raw_line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"JSON inválido: {exc}"},
                }
                out_io.write(json.dumps(err_resp, ensure_ascii=False) + "\n")
                out_io.flush()
                continue

            response = self.handle_request(payload)
            if response is not None:
                out_io.write(json.dumps(response, ensure_ascii=False) + "\n")
                out_io.flush()

        return 0
