"""Gerador de resumo documental compacto (`docs/game/context-digest.md`) <= 120 linhas (T007)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from gameforge.context import estimate_tokens
from gameforge.errors import InvalidPhaseError
from gameforge.io_utils import atomic_write_text, safe_resolve_relative
from gameforge.state import PHASE_LABELS_PTBR, load_state, save_state, utc_local_now_iso
from gameforge.validator import _parse_sections_and_placeholders

DEFAULT_MAX_LINES = 120
MIN_MAX_LINES = 20
DIGEST_REL_PATH = "docs/game/context-digest.md"


def _excerpt_lines(body: str, limit: int) -> list[str]:
    cleaned = [ln.rstrip() for ln in body.splitlines() if ln.strip()]
    if len(cleaned) <= limit:
        return cleaned
    return [*cleaned[: max(1, limit - 1)], "- *(resumido; ver documento completo)*"]


def _read_optional_markdown(project_root: Path, rel_path: str) -> str | None:
    try:
        resolved = safe_resolve_relative(project_root, rel_path)
        if resolved.is_file():
            return resolved.read_text(encoding="utf-8")
    except Exception:
        return None
    return None


def build_context_digest(project_root: Path, *, max_lines: int = DEFAULT_MAX_LINES) -> dict[str, Any]:
    """Gera `docs/game/context-digest.md` com no máximo `max_lines` linhas e registra no `state.json` (RF-06, RN-06)."""
    if max_lines < MIN_MAX_LINES:
        raise InvalidPhaseError(
            f"`--max-lines` muito pequeno ({max_lines}); o mínimo permitido é {MIN_MAX_LINES}.",
            suggestion=f"Use `--max-lines {DEFAULT_MAX_LINES}` ou um valor >= {MIN_MAX_LINES}.",
        )

    state = load_state(project_root)
    now = utc_local_now_iso()
    sources: list[str] = []

    lines: list[str] = [
        f"# Context Digest: {state.project_name}",
        "",
        f"> Gerado automaticamente em {now} | Teto: <= {max_lines} linhas",
        "",
        "## Estado Atual",
        f"- **Fase:** {PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase)} ({state.phase_status})",
        f"- **Engine escolhida:** {state.selected_engine or 'não definida ainda'}",
        f"- **Feature ativa:** {state.active_feature or 'nenhuma'}",
        f"- **Último checkpoint:** {state.last_checkpoint_id or 'nenhum'}",
        "",
    ]

    brief_path = state.artifacts.get("game-brief", "docs/game/game-brief.md")
    brief_text = _read_optional_markdown(project_root, brief_path)
    if brief_text:
        sources.append(brief_path)
        sec_map, _ = _parse_sections_and_placeholders(brief_text)
        lines.append("## Visão e Pilares (Game Brief)")
        added = False
        for key, body in sec_map.items():
            if any(token in key for token in ("visao", "conceito", "genero", "pilares", "escopo")):
                lines.append(f"### {key.title()}")
                lines.extend(_excerpt_lines(body, 6))
                added = True
        if not added:
            lines.extend(_excerpt_lines(brief_text, 10))
        lines.append("")

    gdd_path = state.artifacts.get("gdd", "docs/game/gdd.md")
    gdd_text = _read_optional_markdown(project_root, gdd_path)
    if gdd_text:
        sources.append(gdd_path)
        sec_map, _ = _parse_sections_and_placeholders(gdd_text)
        lines.append("## Design Essencial (GDD)")
        added = False
        for key, body in sec_map.items():
            if any(token in key for token in ("loop", "mecanica", "sistema", "arte", "audio")):
                lines.append(f"### {key.title()}")
                lines.extend(_excerpt_lines(body, 6))
                added = True
        if not added:
            lines.extend(_excerpt_lines(gdd_text, 15))
        lines.append("")

    backlog_path = state.artifacts.get("backlog", "docs/features/backlog.md")
    backlog_text = _read_optional_markdown(project_root, backlog_path)
    if backlog_text:
        sources.append(backlog_path)
        lines.append("## Resumo do Backlog")
        backlog_items = [
            ln.rstrip()
            for ln in backlog_text.splitlines()
            if ln.strip().startswith(("- [", "| F-", "| f-"))
        ]
        if backlog_items:
            lines.extend(_excerpt_lines("\n".join(backlog_items), 15))
        else:
            lines.extend(_excerpt_lines(backlog_text, 10))
        lines.append("")

    if state.artifacts:
        lines.append("## Artefatos Registrados")
        for key, rel in sorted(state.artifacts.items()):
            if key == "context-digest":
                continue
            lines.append(f"- `{key}`: `{rel}`")
        lines.append("")

    # Garante teto estrito <= max_lines
    if len(lines) > max_lines:
        lines = lines[: max_lines - 1]
        lines.append("*(Resumo truncado no limite de linhas; consulte os arquivos em `docs/` para detalhes completos.)*")

    content = "\n".join(lines).rstrip() + "\n"
    final_line_count = len(content.splitlines())
    target = safe_resolve_relative(project_root, DIGEST_REL_PATH)
    atomic_write_text(target, content)

    state.artifacts["context-digest"] = DIGEST_REL_PATH
    state.updated_at = now
    save_state(project_root, state)

    return {
        "path": DIGEST_REL_PATH,
        "lines": final_line_count,
        "max_lines": max_lines,
        "chars": len(content),
        "estimated_tokens": estimate_tokens(len(content)),
        "sources": sources,
    }
