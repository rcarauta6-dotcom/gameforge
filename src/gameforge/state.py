"""Modelo ProjectState, inicialização e leitura/escrita do estado do projeto."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gameforge.errors import (
    CorruptedStateError,
    GameForgeIOError,
    InvalidPhaseError,
    ProjectAlreadyExistsError,
    ProjectNotFoundError,
)
from gameforge.io_utils import atomic_write_json, normalize_relative_posix

SCHEMA_VERSION = "1.0"
GAMEFORGE_DIR_NAME = ".gameforge"
STATE_FILE_NAME = "state.json"
CHECKPOINTS_DIR_NAME = "checkpoints"

PIPELINE_PHASES: tuple[str, ...] = (
    "ideation",
    "design",
    "prototype",
    "art_audio",
    "implementation",
    "qa",
    "release",
)

VALID_PHASES: tuple[str, ...] = (*PIPELINE_PHASES, "completed")
VALID_PHASE_STATUSES: tuple[str, ...] = ("not_started", "in_progress", "paused", "completed")

PHASE_COMMANDS: dict[str, str] = {
    "ideation": "/start",
    "design": "/design-gdd",
    "prototype": "/prototype",
    "art_audio": "/art-pipeline",
    "implementation": "/implement-feature",
    "qa": "/qa-run",
    "release": "/polish-release",
}

PHASE_LABELS_PTBR: dict[str, str] = {
    "ideation": "Fase 1 — Ideação & Conceito",
    "design": "Fase 2 — Design (GDD)",
    "prototype": "Fase 3 — Prototipagem",
    "art_audio": "Fase 4 — Produção de Arte & Áudio",
    "implementation": "Fase 5 — Implementação (Produção)",
    "qa": "Fase 6 — QA & Testes",
    "release": "Fase 7 — Polimento & Lançamento",
    "completed": "Projeto Concluído",
}


def utc_local_now_iso() -> str:
    """Retorna timestamp ISO 8601 com fuso horário local e precisão de segundos."""
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def gameforge_dir(project_root: Path) -> Path:
    return project_root / GAMEFORGE_DIR_NAME


def state_file_path(project_root: Path) -> Path:
    return gameforge_dir(project_root) / STATE_FILE_NAME


def checkpoints_dir(project_root: Path) -> Path:
    return gameforge_dir(project_root) / CHECKPOINTS_DIR_NAME


def next_phase_after(phase: str) -> str:
    """Retorna a próxima fase na sequência oficial das 7 fases (ou `completed`)."""
    if phase == "completed":
        return "completed"
    if phase not in PIPELINE_PHASES:
        raise InvalidPhaseError(
            f"Fase desconhecida: `{phase}`.",
            suggestion=f"Use uma fase válida: {', '.join(VALID_PHASES)}.",
        )
    idx = PIPELINE_PHASES.index(phase)
    if idx + 1 < len(PIPELINE_PHASES):
        return PIPELINE_PHASES[idx + 1]
    return "completed"


@dataclass
class ProjectState:
    schema_version: str
    project_name: str
    created_at: str
    updated_at: str
    current_phase: str = "ideation"
    phase_status: str = "not_started"
    active_feature: str | None = None
    selected_engine: str | None = None
    engine_commands: dict[str, str] = field(default_factory=dict)
    completed_phases: list[str] = field(default_factory=list)
    needs_revalidation: list[str] = field(default_factory=list)
    feature_queue: list[dict[str, Any]] = field(default_factory=list)
    artifacts: dict[str, str] = field(default_factory=dict)
    last_checkpoint_id: str | None = None
    active_doc: str | None = None
    story_summary: str | None = None
    doc_hub: list[dict[str, Any]] = field(default_factory=list)
    mcp_servers: dict[str, dict[str, Any]] = field(default_factory=dict)
    blender_config: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "project_name": self.project_name,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "current_phase": self.current_phase,
            "phase_status": self.phase_status,
            "active_feature": self.active_feature,
            "selected_engine": self.selected_engine,
            "engine_commands": dict(self.engine_commands),
            "completed_phases": list(self.completed_phases),
            "needs_revalidation": list(self.needs_revalidation),
            "feature_queue": [dict(item) for item in self.feature_queue],
            "artifacts": dict(self.artifacts),
            "last_checkpoint_id": self.last_checkpoint_id,
            "active_doc": self.active_doc,
            "story_summary": self.story_summary,
            "doc_hub": [dict(item) for item in self.doc_hub],
            "mcp_servers": {str(k): dict(v) for k, v in self.mcp_servers.items()},
            "blender_config": dict(self.blender_config),
        }

    @classmethod
    def from_dict(cls, data: Any) -> "ProjectState":
        if not isinstance(data, dict):
            raise ValueError("Conteúdo de state.json deve ser um objeto JSON.")

        required = ("schema_version", "project_name", "created_at", "updated_at", "current_phase", "phase_status")
        missing = [k for k in required if k not in data]
        if missing:
            raise ValueError(f"Campos obrigatórios ausentes em state.json: {', '.join(missing)}")

        current_phase = str(data["current_phase"])
        phase_status = str(data["phase_status"])
        if current_phase not in VALID_PHASES:
            raise ValueError(f"Fase inválida em state.json: {current_phase}")
        if phase_status not in VALID_PHASE_STATUSES:
            raise ValueError(f"Status de fase inválido em state.json: {phase_status}")

        completed_raw = data.get("completed_phases", [])
        reval_raw = data.get("needs_revalidation", [])
        queue_raw = data.get("feature_queue", [])
        artifacts_raw = data.get("artifacts", {})
        commands_raw = data.get("engine_commands", {})
        doc_hub_raw = data.get("doc_hub", [])
        mcp_raw = data.get("mcp_servers", {})
        blender_raw = data.get("blender_config", {})
        if (
            not isinstance(completed_raw, list)
            or not isinstance(reval_raw, list)
            or not isinstance(queue_raw, list)
            or not isinstance(artifacts_raw, dict)
            or not isinstance(commands_raw, dict)
            or not isinstance(doc_hub_raw, list)
            or not isinstance(mcp_raw, dict)
            or not isinstance(blender_raw, dict)
        ):
            raise ValueError(
                "Campos `completed_phases`, `needs_revalidation`, `feature_queue`, `artifacts`, `engine_commands`, `doc_hub`, `mcp_servers` ou `blender_config` possuem tipos inválidos."
            )

        return cls(
            schema_version=str(data["schema_version"]),
            project_name=str(data["project_name"]),
            created_at=str(data["created_at"]),
            updated_at=str(data["updated_at"]),
            current_phase=current_phase,
            phase_status=phase_status,
            active_feature=str(data["active_feature"]) if data.get("active_feature") is not None else None,
            selected_engine=str(data["selected_engine"]) if data.get("selected_engine") is not None else None,
            engine_commands={str(k): str(v) for k, v in commands_raw.items()},
            completed_phases=[str(p) for p in completed_raw],
            needs_revalidation=[str(p) for p in reval_raw],
            feature_queue=[dict(item) for item in queue_raw if isinstance(item, dict)],
            artifacts={str(k): str(v) for k, v in artifacts_raw.items()},
            last_checkpoint_id=str(data["last_checkpoint_id"]) if data.get("last_checkpoint_id") is not None else None,
            active_doc=str(data["active_doc"]) if data.get("active_doc") is not None else None,
            story_summary=str(data["story_summary"]) if data.get("story_summary") is not None else None,
            doc_hub=[dict(item) for item in doc_hub_raw if isinstance(item, dict)],
            mcp_servers={str(k): dict(v) for k, v in mcp_raw.items() if isinstance(v, dict)},
            blender_config=dict(blender_raw),
        )


def _find_latest_valid_checkpoint_id(project_root: Path) -> str | None:
    cp_dir = checkpoints_dir(project_root)
    if not cp_dir.is_dir():
        return None
    candidates = sorted(cp_dir.glob("*.json"), reverse=True)
    for path in candidates:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and "checkpoint_id" in raw and "state_snapshot" in raw:
                ProjectState.from_dict(raw["state_snapshot"])
                return str(raw["checkpoint_id"])
        except Exception:
            continue
    return None


def init_project(project_root: Path, project_name: str) -> ProjectState:
    """Inicializa um novo workspace GameForge sem sobrescrever projeto pré-existente (RF-01, RN-03)."""
    cleaned_name = project_name.strip()
    if not cleaned_name:
        raise InvalidPhaseError(
            "O nome do projeto não pode ser vazio.",
            suggestion="Execute `gameforge init <nome-do-jogo>` informando um nome válido.",
        )

    state_path = state_file_path(project_root)
    if state_path.exists():
        raise ProjectAlreadyExistsError(
            f"Já existe um projeto GameForge inicializado em `{project_root}`.",
            suggestion="Execute `gameforge status` ou `gameforge resume` para continuar o projeto existente.",
        )

    now = utc_local_now_iso()
    state = ProjectState(
        schema_version=SCHEMA_VERSION,
        project_name=cleaned_name,
        created_at=now,
        updated_at=now,
        current_phase="ideation",
        phase_status="not_started",
    )

    try:
        (project_root / GAMEFORGE_DIR_NAME / CHECKPOINTS_DIR_NAME).mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "game").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "features").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "qa").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "story").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "mechanics").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "world").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "enemies").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "systems").mkdir(parents=True, exist_ok=True)
        (project_root / "docs" / "assets").mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise GameForgeIOError(
            f"Não foi possível criar a estrutura de diretórios do projeto em `{project_root}`: {exc}",
            suggestion="Verifique as permissões de escrita e o espaço em disco na pasta escolhida.",
        ) from exc

    save_state(project_root, state)

    from gameforge.docs_hub import init_docs_hub

    init_docs_hub(project_root)
    return load_state(project_root)


def load_state(project_root: Path) -> ProjectState:
    """Carrega `.gameforge/state.json`, detectando ausência ou corrupção sem sobrescrever (EC-01)."""
    state_path = state_file_path(project_root)
    if not state_path.exists():
        raise ProjectNotFoundError(
            f"Nenhum projeto GameForge encontrado em `{project_root}`.",
            suggestion="Execute `gameforge init <nome-do-jogo>` para criar um novo projeto nesta pasta.",
        )

    try:
        raw_text = state_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise GameForgeIOError(
            f"Não foi possível ler `{state_path}`: {exc}",
            suggestion="Verifique as permissões de leitura do arquivo `.gameforge/state.json`.",
        ) from exc

    try:
        parsed = json.loads(raw_text)
        state = ProjectState.from_dict(parsed)
    except (json.JSONDecodeError, ValueError) as exc:
        latest_cp = _find_latest_valid_checkpoint_id(project_root)
        raise CorruptedStateError(
            f"O arquivo `{state_path}` está corrompido ou inválido ({exc}). O arquivo original foi mantido intacto.",
            latest_valid_checkpoint=latest_cp,
        ) from exc

    # Valida segurança de caminhos registrados
    validated_artifacts: dict[str, str] = {}
    for key, rel_path in state.artifacts.items():
        validated_artifacts[key] = normalize_relative_posix(project_root, rel_path)
    state.artifacts = validated_artifacts
    return state


def save_state(project_root: Path, state: ProjectState) -> None:
    """Persiste `ProjectState` atomicamente em `.gameforge/state.json`."""
    validated_artifacts: dict[str, str] = {}
    for key, rel_path in state.artifacts.items():
        validated_artifacts[key] = normalize_relative_posix(project_root, rel_path)
    state.artifacts = validated_artifacts
    atomic_write_json(state_file_path(project_root), state.to_dict())


def recommended_next_command(state: ProjectState) -> str:
    """Retorna o comando recomendado para o estado atual do projeto."""
    if state.current_phase == "completed":
        return "Projeto concluído! Revise o checklist de lançamento em docs/game/release-checklist.md."
    if state.current_phase == "implementation":
        if state.active_feature:
            return f"/implement-feature {state.active_feature}"
        return "/implement-feature <nome-da-feature>"
    return PHASE_COMMANDS[state.current_phase]
