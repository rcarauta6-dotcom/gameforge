"""Manifesto mínimo de contexto documental para economia de tokens (RF-04, RN-04, EC-03)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from gameforge.io_utils import safe_resolve_relative
from gameforge.state import ProjectState, load_state

MAX_PHASE5_FILES = 4

ARTIFACT_REGENERATE_COMMAND: dict[str, str] = {
    "game-brief": "/start",
    "gdd": "/design-gdd",
    "context-digest": "/design-gdd",
    "tech-stack": "/prototype",
    "prototype-report": "/prototype",
    "art-audio-plan": "/art-pipeline",
    "backlog": "/implement-feature",
    "feature-spec": "/implement-feature",
    "qa-report": "/qa-run",
    "release-checklist": "/polish-release",
}

DEFAULT_ARTIFACT_PATHS: dict[str, str] = {
    "game-brief": "docs/game/game-brief.md",
    "gdd": "docs/game/gdd.md",
    "context-digest": "docs/game/context-digest.md",
    "tech-stack": "docs/game/tech-stack.md",
    "prototype-report": "docs/game/prototype-report.md",
    "art-audio-plan": "docs/game/art-audio-plan.md",
    "backlog": "docs/features/backlog.md",
    "qa-report": "docs/qa/qa-report.md",
    "release-checklist": "docs/game/release-checklist.md",
}


def estimate_tokens(char_count: int) -> int:
    """Heurística determinística leve (~4 chars/token) sem dependências externas."""
    if char_count <= 0:
        return 0
    return math.ceil(char_count / 4)


def _artifact_path_for(state: ProjectState, logical_name: str) -> str:
    return state.artifacts.get(logical_name, DEFAULT_ARTIFACT_PATHS[logical_name])


def _select_candidates_for_phase(project_root: Path, state: ProjectState) -> list[tuple[str, str, bool]]:
    """Retorna lista de `(logical_name, relative_path, required)` mínima para a fase atual."""
    phase = state.current_phase

    def is_registered(name: str) -> bool:
        return name in state.artifacts

    def exists_on_disk(rel_path: str) -> bool:
        try:
            return safe_resolve_relative(project_root, rel_path).is_file()
        except Exception:
            return False

    def choose_digest_or_gdd() -> tuple[str, str, bool]:
        digest_path = _artifact_path_for(state, "context-digest")
        if exists_on_disk(digest_path):
            return ("context-digest", digest_path, True)
        gdd_path = _artifact_path_for(state, "gdd")
        return ("gdd", gdd_path, is_registered("gdd") or phase not in ("ideation", "design"))

    candidates: list[tuple[str, str, bool]] = []

    if phase == "ideation":
        brief_path = _artifact_path_for(state, "game-brief")
        if is_registered("game-brief") or exists_on_disk(brief_path):
            candidates.append(("game-brief", brief_path, is_registered("game-brief")))
    elif phase == "design":
        candidates.append(("game-brief", _artifact_path_for(state, "game-brief"), True))
        gdd_path = _artifact_path_for(state, "gdd")
        if is_registered("gdd") or exists_on_disk(gdd_path):
            candidates.append(("gdd", gdd_path, is_registered("gdd")))
    elif phase == "prototype":
        candidates.append(("game-brief", _artifact_path_for(state, "game-brief"), True))
        candidates.append(("gdd", _artifact_path_for(state, "gdd"), True))
        tech_path = _artifact_path_for(state, "tech-stack")
        if is_registered("tech-stack") or exists_on_disk(tech_path):
            candidates.append(("tech-stack", tech_path, is_registered("tech-stack")))
    elif phase == "art_audio":
        candidates.append(("game-brief", _artifact_path_for(state, "game-brief"), True))
        candidates.append(choose_digest_or_gdd())
        art_path = _artifact_path_for(state, "art-audio-plan")
        if is_registered("art-audio-plan") or exists_on_disk(art_path):
            candidates.append(("art-audio-plan", art_path, is_registered("art-audio-plan")))
    elif phase == "implementation":
        # Regra RN-04: no máximo 4 arquivos .md essenciais por feature ativa
        candidates.append(("game-brief", _artifact_path_for(state, "game-brief"), True))
        candidates.append(choose_digest_or_gdd())
        backlog_path = _artifact_path_for(state, "backlog")
        if is_registered("backlog") or exists_on_disk(backlog_path):
            candidates.append(("backlog", backlog_path, is_registered("backlog")))
        if state.active_feature:
            feat_key = f"feature:{state.active_feature}"
            feat_path = state.artifacts.get(feat_key, f"docs/features/{state.active_feature}.md")
            candidates.append(("feature-spec", feat_path, True))
        candidates = candidates[:MAX_PHASE5_FILES]
    elif phase == "qa":
        candidates.append(choose_digest_or_gdd())
        backlog_path = _artifact_path_for(state, "backlog")
        if is_registered("backlog") or exists_on_disk(backlog_path):
            candidates.append(("backlog", backlog_path, is_registered("backlog")))
        qa_path = _artifact_path_for(state, "qa-report")
        if is_registered("qa-report") or exists_on_disk(qa_path):
            candidates.append(("qa-report", qa_path, is_registered("qa-report")))
    else:  # release | completed
        candidates.append(("game-brief", _artifact_path_for(state, "game-brief"), True))
        candidates.append(("qa-report", _artifact_path_for(state, "qa-report"), is_registered("qa-report")))
        rel_path = _artifact_path_for(state, "release-checklist")
        if is_registered("release-checklist") or exists_on_disk(rel_path):
            candidates.append(("release-checklist", rel_path, is_registered("release-checklist")))

    return candidates


def build_context_manifest(project_root: Path) -> dict[str, Any]:
    """Monta o manifesto mínimo de arquivos `.md` essenciais para a sessão ativa (RF-04, RN-04, EC-03)."""
    state = load_state(project_root)
    candidates = _select_candidates_for_phase(project_root, state)

    files: list[dict[str, Any]] = []
    missing_files: list[dict[str, Any]] = []
    total_chars = 0
    total_tokens = 0

    for logical_name, rel_path, required in candidates:
        resolved = safe_resolve_relative(project_root, rel_path)
        if resolved.is_file():
            content = resolved.read_text(encoding="utf-8")
            chars = len(content)
            tokens = estimate_tokens(chars)
            total_chars += chars
            total_tokens += tokens
            files.append(
                {
                    "logical_name": logical_name,
                    "path": rel_path,
                    "status": "OK",
                    "chars": chars,
                    "estimated_tokens": tokens,
                }
            )
        elif required:
            missing_files.append(
                {
                    "logical_name": logical_name,
                    "path": rel_path,
                    "status": "MISSING",
                    "regenerate_command": ARTIFACT_REGENERATE_COMMAND.get(logical_name, "/start"),
                }
            )

    game_index_path = state.artifacts.get("game-index", "docs/GAME_INDEX.md")
    game_index_resolved = safe_resolve_relative(project_root, game_index_path)
    if game_index_resolved.is_file():
        idx_content = game_index_resolved.read_text(encoding="utf-8")
        game_index_info: dict[str, Any] = {
            "path": game_index_path,
            "status": "OK",
            "chars": len(idx_content),
            "estimated_tokens": estimate_tokens(len(idx_content)),
        }
    else:
        game_index_info = {
            "path": game_index_path,
            "status": "MISSING",
            "regenerate_command": "gameforge hub sync",
        }

    return {
        "project_name": state.project_name,
        "phase": state.current_phase,
        "phase_status": state.phase_status,
        "active_feature": state.active_feature,
        "active_doc": state.active_doc,
        "game_index": game_index_info,
        "files": files,
        "missing_files": missing_files,
        "total_files": len(files),
        "total_chars": total_chars,
        "total_estimated_tokens": total_tokens,
    }
