"""Checkpoints atômicos, listagem, rotação (50 regulares + backups) e rollback (RF-02, RF-05, RN-05, RN-07)."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gameforge.errors import (
    CheckpointNotFoundError,
    CorruptedStateError,
    GameForgeIOError,
    InvalidPhaseError,
)
from gameforge.io_utils import atomic_write_json, normalize_relative_posix
from gameforge.state import (
    PIPELINE_PHASES,
    ProjectState,
    VALID_PHASE_STATUSES,
    VALID_PHASES,
    checkpoints_dir,
    load_state,
    next_phase_after,
    save_state,
    state_file_path,
    utc_local_now_iso,
)

MAX_REGULAR_CHECKPOINTS = 50
KIND_REGULAR = "regular"
KIND_ROLLBACK_BACKUP = "rollback_backup"


@dataclass
class CheckpointSnapshot:
    checkpoint_id: str
    kind: str
    timestamp: str
    phase: str
    feature: str | None
    summary: str
    state_snapshot: ProjectState

    def to_dict(self) -> dict[str, Any]:
        return {
            "checkpoint_id": self.checkpoint_id,
            "kind": self.kind,
            "timestamp": self.timestamp,
            "phase": self.phase,
            "feature": self.feature,
            "summary": self.summary,
            "state_snapshot": self.state_snapshot.to_dict(),
        }

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "checkpoint_id": self.checkpoint_id,
            "kind": self.kind,
            "timestamp": self.timestamp,
            "phase": self.phase,
            "feature": self.feature,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "CheckpointSnapshot":
        if not isinstance(data, dict):
            raise ValueError("Snapshot de checkpoint deve ser um objeto JSON.")
        return cls(
            checkpoint_id=str(data["checkpoint_id"]),
            kind=str(data.get("kind", KIND_REGULAR)),
            timestamp=str(data["timestamp"]),
            phase=str(data["phase"]),
            feature=str(data["feature"]) if data.get("feature") is not None else None,
            summary=str(data["summary"]),
            state_snapshot=ProjectState.from_dict(data["state_snapshot"]),
        )


def _next_checkpoint_id(cp_dir: Path, prefix: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    base = f"{prefix}-{stamp}"
    seq = 1
    while (cp_dir / f"{base}-{seq:03d}.json").exists():
        seq += 1
    return f"{base}-{seq:03d}"


def _rotate_regular_checkpoints(cp_dir: Path, max_regular: int = MAX_REGULAR_CHECKPOINTS) -> list[str]:
    """Mantém apenas os últimos `max_regular` checkpoints regulares; preserva todos os backups de rollback (RN-07)."""
    regular_files: list[tuple[str, Path]] = []
    for path in sorted(cp_dir.glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            kind = raw.get("kind", KIND_REGULAR if path.name.startswith("cp-") else KIND_ROLLBACK_BACKUP)
            if kind == KIND_REGULAR:
                regular_files.append((str(raw.get("checkpoint_id", path.stem)), path))
        except Exception:
            # Arquivos não reconhecidos não são apagados silenciosamente
            continue

    removed: list[str] = []
    if len(regular_files) > max_regular:
        to_remove = regular_files[: len(regular_files) - max_regular]
        for cp_id, path in to_remove:
            try:
                path.unlink()
                removed.append(cp_id)
            except OSError:
                continue
    return removed


def save_checkpoint(
    project_root: Path,
    *,
    summary: str,
    phase: str | None = None,
    phase_status: str | None = None,
    feature: str | None = None,
    artifacts: dict[str, str] | None = None,
    selected_engine: str | None = None,
) -> CheckpointSnapshot:
    """Atualiza `ProjectState`, grava snapshot atômico e aplica rotação de checkpoints regulares."""
    cleaned_summary = summary.strip()
    if not cleaned_summary:
        raise InvalidPhaseError(
            "O resumo do checkpoint (`--summary`) não pode ser vazio.",
            suggestion='Informe um resumo curto, por exemplo: --summary "Brief inicial aprovado".',
        )

    state = load_state(project_root)

    if phase is not None:
        if phase not in VALID_PHASES:
            raise InvalidPhaseError(
                f"Fase inválida: `{phase}`.",
                suggestion=f"Use uma fase válida: {', '.join(VALID_PHASES)}.",
            )
        state.current_phase = phase

    if phase_status is not None:
        if phase_status not in VALID_PHASE_STATUSES:
            raise InvalidPhaseError(
                f"Status de fase inválido: `{phase_status}`.",
                suggestion=f"Use um status válido: {', '.join(VALID_PHASE_STATUSES)}.",
            )
        state.phase_status = phase_status

    if feature is not None:
        state.active_feature = None if feature.lower() in ("none", "null", "") else feature.strip()

    if selected_engine is not None:
        state.selected_engine = None if selected_engine.lower() in ("none", "null", "") else selected_engine.strip()

    if artifacts:
        for logical_name, rel_path in artifacts.items():
            state.artifacts[logical_name.strip()] = normalize_relative_posix(project_root, rel_path)

    recorded_phase = state.current_phase

    # Quando uma fase é concluída, registra em completed_phases e prepara avanço para a próxima fase
    if state.phase_status == "completed" and state.current_phase in PIPELINE_PHASES:
        if state.current_phase not in state.completed_phases:
            state.completed_phases.append(state.current_phase)
        if state.current_phase in state.needs_revalidation:
            state.needs_revalidation.remove(state.current_phase)
        next_phase = next_phase_after(state.current_phase)
        state.current_phase = next_phase
        state.phase_status = "completed" if next_phase == "completed" else "not_started"

    cp_dir = checkpoints_dir(project_root)
    try:
        cp_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise GameForgeIOError(
            f"Não foi possível preparar a pasta de checkpoints `{cp_dir}`: {exc}",
            suggestion="Verifique as permissões de escrita do diretório `.gameforge/`.",
        ) from exc

    now = utc_local_now_iso()
    cp_id = _next_checkpoint_id(cp_dir, "cp")
    state.updated_at = now
    state.last_checkpoint_id = cp_id

    snapshot = CheckpointSnapshot(
        checkpoint_id=cp_id,
        kind=KIND_REGULAR,
        timestamp=now,
        phase=recorded_phase,
        feature=state.active_feature,
        summary=cleaned_summary,
        state_snapshot=ProjectState.from_dict(state.to_dict()),
    )

    atomic_write_json(cp_dir / f"{cp_id}.json", snapshot.to_dict())
    save_state(project_root, state)
    _rotate_regular_checkpoints(cp_dir)
    from gameforge.docs_hub import refresh_game_index_if_present

    refresh_game_index_if_present(project_root)
    return snapshot


def list_checkpoints(project_root: Path) -> list[CheckpointSnapshot]:
    """Lista snapshots válidos (regulares e backups de rollback) do mais recente para o mais antigo."""
    cp_dir = checkpoints_dir(project_root)
    if not cp_dir.is_dir():
        return []

    items: list[CheckpointSnapshot] = []
    for path in cp_dir.glob("*.json"):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            items.append(CheckpointSnapshot.from_dict(raw))
        except Exception:
            continue

    items.sort(key=lambda c: (c.timestamp, c.checkpoint_id), reverse=True)
    return items


def _load_checkpoint_by_id(project_root: Path, checkpoint_id: str) -> CheckpointSnapshot:
    cp_dir = checkpoints_dir(project_root)
    # Proteção contra path traversal no identificador
    if "/" in checkpoint_id or "\\" in checkpoint_id or ".." in checkpoint_id:
        raise CheckpointNotFoundError(
            f"Identificador de checkpoint inválido: `{checkpoint_id}`.",
            suggestion="Execute `gameforge checkpoint list` para ver os IDs válidos.",
        )

    target_file = cp_dir / f"{checkpoint_id}.json"
    if not target_file.is_file():
        raise CheckpointNotFoundError(
            f"Checkpoint `{checkpoint_id}` não encontrado em `.gameforge/checkpoints/`.",
            suggestion="Execute `gameforge checkpoint list` para conferir os checkpoints disponíveis.",
        )

    try:
        raw = json.loads(target_file.read_text(encoding="utf-8"))
        return CheckpointSnapshot.from_dict(raw)
    except (OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
        raise CheckpointNotFoundError(
            f"Checkpoint `{checkpoint_id}` está corrompido ou ilegível ({exc}).",
            suggestion="Escolha outro checkpoint listado em `gameforge checkpoint list`.",
        ) from exc


def rollback_to_checkpoint(project_root: Path, checkpoint_id: str) -> dict[str, Any]:
    """Restaura `state.json` para um checkpoint anterior, preservando backup pré-rollback (RF-05, RN-05)."""
    target_snapshot = _load_checkpoint_by_id(project_root, checkpoint_id)
    cp_dir = checkpoints_dir(project_root)
    cp_dir.mkdir(parents=True, exist_ok=True)

    backup_checkpoint_id: str | None = None
    corrupted_backup_path: str | None = None

    state_path = state_file_path(project_root)
    if state_path.exists():
        try:
            current_state = load_state(project_root)
            backup_id = _next_checkpoint_id(cp_dir, "backup")
            now = utc_local_now_iso()
            backup_snapshot = CheckpointSnapshot(
                checkpoint_id=backup_id,
                kind=KIND_ROLLBACK_BACKUP,
                timestamp=now,
                phase=current_state.current_phase,
                feature=current_state.active_feature,
                summary=f"Backup automático antes de rollback para {checkpoint_id}",
                state_snapshot=ProjectState.from_dict(current_state.to_dict()),
            )
            atomic_write_json(cp_dir / f"{backup_id}.json", backup_snapshot.to_dict())
            backup_checkpoint_id = backup_id
        except CorruptedStateError:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            raw_backup = cp_dir / f"corrupted-state-{stamp}.raw"
            try:
                shutil.copy2(state_path, raw_backup)
            except OSError as exc:
                raise GameForgeIOError(
                    f"Não foi possível criar cópia do state.json corrompido: {exc}",
                    suggestion="Verifique permissões de escrita em `.gameforge/checkpoints/`.",
                ) from exc
            corrupted_backup_path = str(raw_backup)

    restored = ProjectState.from_dict(target_snapshot.state_snapshot.to_dict())
    restored.updated_at = utc_local_now_iso()
    restored.last_checkpoint_id = target_snapshot.checkpoint_id
    save_state(project_root, restored)

    return {
        "restored_checkpoint_id": target_snapshot.checkpoint_id,
        "backup_checkpoint_id": backup_checkpoint_id,
        "corrupted_backup_path": corrupted_backup_path,
        "state": restored.to_dict(),
    }
