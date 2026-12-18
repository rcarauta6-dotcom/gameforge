"""Validador determinístico de artefatos Markdown, métricas QA/Release e score 0–100 (T006)."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

from gameforge.errors import GameForgeIOError, InvalidArtifactTypeError
from gameforge.io_utils import normalize_relative_posix, safe_resolve_relative
from gameforge.state import load_state
from gameforge.templates import TEMPLATE_BY_TYPE, SectionSpec, TemplateSpec

MIN_SCORE_FOR_SCORED_ARTIFACTS = 80
MIN_WORDS_PER_SECTION = 8

PLACEHOLDER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bTODO\s*:", re.IGNORECASE),
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"\[(?:PREENCHER|INDEFINIDO|INSERIR|PLACEHOLDER)[^\]]*\]", re.IGNORECASE),
    re.compile(r"<(?:preencher|inserir|descrever)[^>]*>", re.IGNORECASE),
)

NA_JUSTIFICATION_RE = re.compile(r"\bN\s*/\s*A\b\s*(?:—|--|-|:)\s*justificativa\s*:\s*\S+", re.IGNORECASE)
VAGUE_TERMS_RE = re.compile(r"\b(a definir|em breve|veremos depois|mais tarde|etc\.{2,})\b", re.IGNORECASE)
HEADING_RE = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
LEADING_NUMBER_RE = re.compile(r"^\d+(?:\.\d+)*\.?\s*[-—:]?\s*")
CHECKBOX_OPEN_RE = re.compile(r"^\s*[-*]\s*\[\s\]\s+(.+?)\s*$")
CHECKBOX_CLOSED_RE = re.compile(r"^\s*[-*]\s*\[[xX]\]\s+(.+?)\s*$")


def normalize_heading(text: str) -> str:
    """Normaliza título removendo acentos, pontuação lateral, numeração inicial e maiúsculas (RN-03)."""
    decomposed = unicodedata.normalize("NFD", text.strip())
    without_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    cleaned = LEADING_NUMBER_RE.sub("", without_accents.lower()).strip()
    cleaned = re.sub(r"[^\w\s-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _parse_sections_and_placeholders(text: str) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """Extrai conteúdo por cabeçalho normalizado e detecta placeholders fora de blocos de código."""
    sections: dict[str, list[str]] = {}
    placeholders: list[dict[str, Any]] = []
    current_heading: str | None = None
    in_code_fence = False

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            if current_heading is not None:
                sections[current_heading].append(raw_line)
            continue

        if not in_code_fence:
            for pattern in PLACEHOLDER_PATTERNS:
                match = pattern.search(raw_line)
                if match:
                    placeholders.append({"line": line_no, "text": stripped[:120]})
                    break

            h_match = HEADING_RE.match(raw_line)
            if h_match:
                current_heading = normalize_heading(h_match.group(2))
                sections.setdefault(current_heading, [])
                continue

        if current_heading is not None:
            sections[current_heading].append(raw_line)

    joined = {key: "\n".join(lines).strip() for key, lines in sections.items()}
    return joined, placeholders


def _find_section_body(sections: dict[str, str], spec: SectionSpec) -> str | None:
    aliases = {normalize_heading(a) for a in spec.aliases}
    aliases.add(normalize_heading(spec.display_name))
    for heading_key, body in sections.items():
        if heading_key in aliases:
            return body
        # Match parcial seguro quando o título contém o alias principal
        for alias in aliases:
            if len(alias) >= 5 and alias in heading_key:
                return body
    return None


def _is_section_meaningfully_filled(body: str) -> bool:
    if not body or not body.strip():
        return False
    if NA_JUSTIFICATION_RE.search(body):
        return True
    # Remove linhas só de separador ou cabeçalho de tabela vazia
    non_decor = [ln.strip() for ln in body.splitlines() if ln.strip() and not set(ln.strip()) <= set("|-: ")]
    return len(non_decor) > 0


def _compute_scored_metrics(
    spec: TemplateSpec,
    sections: dict[str, str],
    found_bodies: list[str],
    placeholders: list[dict[str, Any]],
) -> tuple[int, dict[str, int], list[str]]:
    """Calcula score determinístico 0–100 para `game-brief` e `gdd` (RN-07)."""
    total_req = len(spec.required_sections)
    filled_count = sum(1 for body in found_bodies if _is_section_meaningfully_filled(body))
    sections_pts = round((filled_count / total_req) * 40) if total_req else 40

    warnings: list[str] = []
    quality_pts = 0.0
    per_section_max = 40.0 / total_req if total_req else 40.0

    for sec_spec in spec.required_sections:
        body = _find_section_body(sections, sec_spec)
        if body is None or not _is_section_meaningfully_filled(body):
            continue
        if NA_JUSTIFICATION_RE.search(body):
            quality_pts += per_section_max
            continue
        words = re.findall(r"\b\w+\b", body)
        sec_score = per_section_max
        if len(words) < MIN_WORDS_PER_SECTION:
            sec_score *= 0.35
            warnings.append(
                f"Seção `{sec_spec.display_name}` está muito curta ({len(words)} palavras; recomendado >= {MIN_WORDS_PER_SECTION})."
            )
        if VAGUE_TERMS_RE.search(body):
            sec_score *= 0.4
            warnings.append(f"Seção `{sec_spec.display_name}` contém termo vago (ex.: 'a definir', 'em breve').")
        quality_pts += sec_score

    content_quality_pts = min(40, round(quality_pts))
    no_placeholders_pts = max(0, 20 - (len(placeholders) * 5))
    total_score = max(0, min(100, sections_pts + content_quality_pts + no_placeholders_pts))

    breakdown = {
        "sections": sections_pts,
        "content_quality": content_quality_pts,
        "no_placeholders": no_placeholders_pts,
    }
    return total_score, breakdown, warnings


def _extract_qa_metrics(text: str) -> dict[str, Any]:
    open_blockers = 0
    open_majors = 0
    open_minors = 0
    closed_bugs = 0

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or line.startswith("|---") or line.startswith("| ---"):
            continue
        cells = [c.strip().lower() for c in line.strip("|").split("|")]
        if len(cells) < 4:
            continue
        if cells[0] in ("id", "bug"):
            continue
        severity = cells[-2]
        status = cells[-1]
        if severity not in ("blocker", "major", "minor"):
            continue
        if status in ("closed", "fixed", "resolvido", "fechado"):
            closed_bugs += 1
        elif status in ("open", "aberto", "in_progress", "reopened"):
            if severity == "blocker":
                open_blockers += 1
            elif severity == "major":
                open_majors += 1
            else:
                open_minors += 1

    return {
        "open_blockers": open_blockers,
        "open_majors": open_majors,
        "open_minors": open_minors,
        "closed_bugs": closed_bugs,
        "release_ready": open_blockers == 0,
    }


def _extract_release_metrics(text: str) -> dict[str, Any]:
    checked = 0
    unchecked_labels: list[str] = []
    for raw_line in text.splitlines():
        m_open = CHECKBOX_OPEN_RE.match(raw_line)
        if m_open:
            unchecked_labels.append(m_open.group(1))
            continue
        if CHECKBOX_CLOSED_RE.match(raw_line):
            checked += 1
    return {
        "checked_items": checked,
        "unchecked_items": len(unchecked_labels),
        "unchecked_labels": unchecked_labels,
    }


def resolve_artifact_type(artifact_type: str) -> TemplateSpec:
    spec = TEMPLATE_BY_TYPE.get(artifact_type.strip().lower())
    if spec is None:
        valid = ", ".join(TEMPLATE_BY_TYPE.keys())
        raise InvalidArtifactTypeError(
            f"Tipo de artefato inválido para validação: `{artifact_type}`.",
            suggestion=f"Use um tipo suportado: {valid}.",
        )
    return spec


def infer_artifact_type_from_key(state_key: str) -> str | None:
    if state_key in TEMPLATE_BY_TYPE:
        return state_key
    if state_key.startswith("feature:"):
        return "feature-spec"
    return None


def validate_artifact(project_root: Path, relative_path: str, artifact_type: str) -> dict[str, Any]:
    """Valida um artefato Markdown determinísticamente em modo somente leitura (RF-03, RF-04, RF-05, RN-07)."""
    spec = resolve_artifact_type(artifact_type)
    normalized_path = normalize_relative_posix(project_root, relative_path)
    resolved = safe_resolve_relative(project_root, normalized_path)

    if not resolved.is_file():
        return {
            "file_path": normalized_path,
            "artifact_type": spec.artifact_type,
            "passed": False,
            "status": "MISSING",
            "score": 0 if spec.scored else None,
            "min_score_required": MIN_SCORE_FOR_SCORED_ARTIFACTS if spec.scored else None,
            "score_breakdown": None,
            "missing_sections": [s.display_name for s in spec.required_sections],
            "empty_sections": [],
            "unfilled_placeholders": [],
            "warnings": [f"Arquivo `{normalized_path}` não encontrado. Crie com `gameforge template init {spec.artifact_type}`."],
            "metrics": {"required_sections_total": len(spec.required_sections), "required_sections_found": 0},
        }

    try:
        text = resolved.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise GameForgeIOError(
            f"O arquivo `{normalized_path}` não está codificado em UTF-8 válido ({exc}).",
            suggestion="Converta o arquivo para UTF-8 sem BOM e execute `gameforge validate` novamente.",
        ) from exc
    except OSError as exc:
        raise GameForgeIOError(
            f"Falha de leitura ao abrir `{normalized_path}`: {exc}",
            suggestion="Verifique permissões e disponibilidade do disco/diretório.",
        ) from exc

    sections, placeholders = _parse_sections_and_placeholders(text)

    missing_sections: list[str] = []
    empty_sections: list[str] = []
    found_bodies: list[str] = []

    for sec_spec in spec.required_sections:
        body = _find_section_body(sections, sec_spec)
        if body is None:
            missing_sections.append(sec_spec.display_name)
        elif not _is_section_meaningfully_filled(body):
            empty_sections.append(sec_spec.display_name)
        else:
            found_bodies.append(body)

    metrics: dict[str, Any] = {
        "required_sections_total": len(spec.required_sections),
        "required_sections_found": len(found_bodies),
    }
    warnings: list[str] = []
    score: int | None = None
    min_score: int | None = None
    score_breakdown: dict[str, int] | None = None

    if spec.scored:
        score, score_breakdown, score_warnings = _compute_scored_metrics(spec, sections, found_bodies, placeholders)
        min_score = MIN_SCORE_FOR_SCORED_ARTIFACTS
        warnings.extend(score_warnings)

    passed = not missing_sections and not empty_sections and not placeholders

    if spec.scored and score is not None and min_score is not None and score < min_score:
        passed = False
        warnings.append(f"Score {score}/100 abaixo do mínimo exigido ({min_score}/100) para `{spec.artifact_type}`.")

    if spec.artifact_type == "qa-report":
        qa_metrics = _extract_qa_metrics(text)
        metrics.update(qa_metrics)
        if qa_metrics["open_blockers"] > 0:
            passed = False
            warnings.append(
                f"Existem {qa_metrics['open_blockers']} bug(s) de severidade `blocker` ainda em aberto (`release_ready = false`)."
            )

    if spec.artifact_type == "release-checklist":
        rel_metrics = _extract_release_metrics(text)
        metrics.update(rel_metrics)
        if rel_metrics["unchecked_items"] > 0:
            passed = False
            warnings.append(
                f"Existem {rel_metrics['unchecked_items']} item(ns) desmarcados `[ ]` no checklist de lançamento."
            )

    return {
        "file_path": normalized_path,
        "artifact_type": spec.artifact_type,
        "passed": passed,
        "status": "PASS" if passed else "FAIL",
        "score": score,
        "min_score_required": min_score,
        "score_breakdown": score_breakdown,
        "missing_sections": missing_sections,
        "empty_sections": empty_sections,
        "unfilled_placeholders": placeholders,
        "warnings": warnings,
        "metrics": metrics,
    }


def validate_all_artifacts(project_root: Path) -> dict[str, Any]:
    """Valida todos os artefatos registrados em `.gameforge/state.json#artifacts`."""
    state = load_state(project_root)
    reports: list[dict[str, Any]] = []

    for key, rel_path in state.artifacts.items():
        inferred = infer_artifact_type_from_key(key)
        if inferred is None:
            continue
        reports.append(validate_artifact(project_root, rel_path, inferred))

    all_passed = all(r["passed"] for r in reports) if reports else True
    return {
        "project_name": state.project_name,
        "all_passed": all_passed,
        "total_validated": len(reports),
        "failed_count": sum(1 for r in reports if not r["passed"]),
        "reports": reports,
    }
