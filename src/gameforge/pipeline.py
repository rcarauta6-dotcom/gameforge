"""Máquina de estados das 7 fases, gates, fila de features e `gameforge next` (T004, T005)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gameforge.agents import agents_for_phase
from gameforge.checkpoints import save_checkpoint
from gameforge.errors import FeatureQueueError, InvalidPhaseError
from gameforge.io_utils import atomic_write_text, safe_resolve_relative
from gameforge.state import (
    PHASE_COMMANDS,
    PHASE_LABELS_PTBR,
    PIPELINE_PHASES,
    ProjectState,
    load_state,
    save_state,
    utc_local_now_iso,
)
from gameforge.templates import init_template
from gameforge.validator import validate_artifact


@dataclass(frozen=True)
class PhaseDefinition:
    phase: str
    command: str
    title: str
    required_inputs: tuple[tuple[str, str], ...]  # (artifact_type, default_path)
    expected_output: str
    output_artifact_type: str


PIPELINE_DEFINITIONS: tuple[PhaseDefinition, ...] = (
    PhaseDefinition(
        phase="ideation",
        command="/start",
        title=PHASE_LABELS_PTBR["ideation"],
        required_inputs=(),
        expected_output="docs/game/game-brief.md",
        output_artifact_type="game-brief",
    ),
    PhaseDefinition(
        phase="design",
        command="/design-gdd",
        title=PHASE_LABELS_PTBR["design"],
        required_inputs=(("game-brief", "docs/game/game-brief.md"),),
        expected_output="docs/game/gdd.md",
        output_artifact_type="gdd",
    ),
    PhaseDefinition(
        phase="prototype",
        command="/prototype",
        title=PHASE_LABELS_PTBR["prototype"],
        required_inputs=(("gdd", "docs/game/gdd.md"),),
        expected_output="docs/game/prototype-report.md",
        output_artifact_type="prototype-report",
    ),
    PhaseDefinition(
        phase="art_audio",
        command="/art-pipeline",
        title=PHASE_LABELS_PTBR["art_audio"],
        required_inputs=(("prototype-report", "docs/game/prototype-report.md"),),
        expected_output="docs/game/art-audio-plan.md",
        output_artifact_type="art-audio-plan",
    ),
    PhaseDefinition(
        phase="implementation",
        command="/implement-feature",
        title=PHASE_LABELS_PTBR["implementation"],
        required_inputs=(("art-audio-plan", "docs/game/art-audio-plan.md"),),
        expected_output="docs/features/backlog.md",
        output_artifact_type="backlog",
    ),
    PhaseDefinition(
        phase="qa",
        command="/qa-run",
        title=PHASE_LABELS_PTBR["qa"],
        required_inputs=(),
        expected_output="docs/qa/qa-report.md",
        output_artifact_type="qa-report",
    ),
    PhaseDefinition(
        phase="release",
        command="/polish-release",
        title=PHASE_LABELS_PTBR["release"],
        required_inputs=(("qa-report", "docs/qa/qa-report.md"),),
        expected_output="docs/game/release-checklist.md",
        output_artifact_type="release-checklist",
    ),
)

PHASE_DEF_BY_NAME: dict[str, PhaseDefinition] = {d.phase: d for d in PIPELINE_DEFINITIONS}

START_GUIDES: dict[str, dict[str, Any]] = {
    "vague": {
        "clarity": "vague",
        "title": "Roteiro Guiado — Ideia Inicial (Ainda Aberta)",
        "agents": ["creative-director", "game-designer"],
        "questions": [
            "Qual sensação ou tema te anima mais criar? (ex.: explorar cavernas, puzzle relaxante, aventura espacial 2D)",
            "Cite 1 a 3 jogos que você gosta e o que mais te diverte neles.",
            "Qual gênero 2D parece combinar melhor? (plataforma, puzzle, RPG, arcade/shooter, aventura)",
            "Onde você quer que as pessoas joguem? (navegador/itch.io, PC Windows/Linux/Mac)",
            "Qual seria o tamanho realista da sua primeira versão publicável em 30 dias? (ex.: 5 a 10 fases curtas)",
        ],
    },
    "partial": {
        "clarity": "partial",
        "title": "Roteiro Guiado — Ideia Parcial (Conceito em Formação)",
        "agents": ["creative-director", "game-designer"],
        "questions": [
            "Resuma em 2 frases o que o jogador faz nos primeiros 60 segundos do jogo.",
            "Quais são os 3 pilares que tornam seu jogo diferente ou divertido?",
            "Qual é o escopo mínimo da v1 (número de fases, inimigos, telas) para publicar em até 30 dias?",
        ],
    },
    "clear": {
        "clarity": "clear",
        "title": "Roteiro Rápido — Ideia Estruturada",
        "agents": ["creative-director", "game-designer"],
        "questions": [
            "Confirme os 3 pilares principais e as plataformas alvo (Web / Desktop).",
            "Confirme o que fica explicitamente fora da v1 para manter o foco no lançamento.",
        ],
    },
}


def _phase_status_in_project(state: ProjectState, phase: str) -> str:
    if phase in state.needs_revalidation:
        return "needs_revalidation"
    if state.current_phase == phase:
        return "current"
    if phase in state.completed_phases:
        return "completed"
    return "pending"


def show_pipeline(project_root: Path) -> dict[str, Any]:
    """Retorna o mapa oficial das 7 fases com comandos, agentes e status no projeto (RF-01)."""
    state = load_state(project_root)
    phases_view: list[dict[str, Any]] = []
    for defn in PIPELINE_DEFINITIONS:
        phases_view.append(
            {
                "phase": defn.phase,
                "title": defn.title,
                "command": defn.command,
                "status": _phase_status_in_project(state, defn.phase),
                "agents": agents_for_phase(defn.phase),
                "required_inputs": [path for _, path in defn.required_inputs],
                "expected_output": defn.expected_output,
            }
        )
    return {
        "project_name": state.project_name,
        "current_phase": state.current_phase,
        "phase_status": state.phase_status,
        "completed_phases": list(state.completed_phases),
        "needs_revalidation": list(state.needs_revalidation),
        "phases": phases_view,
    }


def can_enter_phase(project_root: Path, target_phase: str) -> dict[str, Any]:
    """Valida determinísticamente pré-requisitos, artefatos e blockers antes de entrar em uma fase (RF-02, RF-05, RN-01..04, RN-07)."""
    cleaned = target_phase.strip().lower()
    if cleaned not in PHASE_DEF_BY_NAME:
        raise InvalidPhaseError(
            f"Fase desconhecida: `{target_phase}`.",
            suggestion=f"Use uma das 7 fases oficiais: {', '.join(PIPELINE_PHASES)}.",
        )

    state = load_state(project_root)
    target_idx = PIPELINE_PHASES.index(cleaned)
    missing_prereqs: list[str] = []
    first_missing_phase: str | None = None
    open_blockers: int | None = None

    # 1. Verificar todas as fases anteriores concluídas e sem revalidação pendente
    for prev_phase in PIPELINE_PHASES[:target_idx]:
        if prev_phase not in state.completed_phases:
            missing_prereqs.append(f"Fase anterior não concluída: `{prev_phase}` ({PHASE_COMMANDS[prev_phase]}).")
            if first_missing_phase is None:
                first_missing_phase = prev_phase
        elif prev_phase in state.needs_revalidation:
            missing_prereqs.append(f"Fase `{prev_phase}` marcada para revalidação após reabertura.")
            if first_missing_phase is None:
                first_missing_phase = prev_phase

    # 2. Regras específicas de entrada por fase
    defn = PHASE_DEF_BY_NAME[cleaned]

    if cleaned == "art_audio":
        if not state.selected_engine:
            missing_prereqs.append("Nenhuma engine 2D selecionada ainda (`gameforge engine select <perfil>`).")
            if first_missing_phase is None:
                first_missing_phase = "prototype"
        tech_path = state.artifacts.get("tech-stack", "docs/game/tech-stack.md")
        if not safe_resolve_relative(project_root, tech_path).is_file():
            missing_prereqs.append(f"Documento técnico ausente: `{tech_path}`.")
            if first_missing_phase is None:
                first_missing_phase = "prototype"

    if cleaned == "qa" and state.feature_queue:
        unfinished = [f["slug"] for f in state.feature_queue if f.get("status") != "done"]
        if unfinished:
            missing_prereqs.append(f"Feature(s) ainda não concluída(s) na Fase 5: {', '.join(unfinished)}.")
            if first_missing_phase is None:
                first_missing_phase = "implementation"

    # 3. Validação determinística dos artefatos obrigatórios de entrada (via Módulo 2)
    for art_type, default_path in defn.required_inputs:
        rel_path = state.artifacts.get(art_type, default_path)
        report = validate_artifact(project_root, rel_path, art_type)
        if art_type == "qa-report":
            open_blockers = int(report.get("metrics", {}).get("open_blockers", 0))
        if not report["passed"]:
            reason = f"Artefato obrigatório `{rel_path}` ({art_type}) não aprovado ({report['status']}"
            if report.get("score") is not None:
                reason += f", score {report['score']}/{report['min_score_required']}"
            if art_type == "qa-report" and open_blockers:
                reason += f", {open_blockers} bug(s) blocker em aberto"
            reason += ")."
            missing_prereqs.append(reason)
            if first_missing_phase is None:
                first_missing_phase = PIPELINE_PHASES[max(0, target_idx - 1)]

    allowed = len(missing_prereqs) == 0
    if allowed:
        recommended_cmd = defn.command
    elif cleaned == "release" and open_blockers and open_blockers > 0:
        recommended_cmd = "/qa-run"
    elif first_missing_phase is not None:
        recommended_cmd = PHASE_COMMANDS[first_missing_phase]
    else:
        recommended_cmd = PHASE_COMMANDS[state.current_phase] if state.current_phase in PHASE_COMMANDS else "/start"

    payload: dict[str, Any] = {
        "target_phase": cleaned,
        "allowed": allowed,
        "missing_prerequisites": missing_prereqs,
        "recommended_command": recommended_cmd,
    }
    if open_blockers is not None:
        payload["open_blockers"] = open_blockers
    return payload


def get_start_guide(clarity: str) -> dict[str, Any]:
    """Retorna roteiro adaptativo da Fase 1 (`/start`) conforme clareza da ideia (RF-03)."""
    cleaned = clarity.strip().lower()
    guide = START_GUIDES.get(cleaned)
    if guide is None:
        raise InvalidPhaseError(
            f"Nível de clareza inválido: `{clarity}`.",
            suggestion="Use `--clarity vague`, `--clarity partial` ou `--clarity clear`.",
        )
    return dict(guide)


def reopen_phase(project_root: Path, target_phase: str, *, reason: str) -> dict[str, Any]:
    """Reabre fase anterior concluída com motivo, checkpoint de auditoria e marcação de revalidação (RF-07, RN-05)."""
    cleaned = target_phase.strip().lower()
    if cleaned not in PHASE_DEF_BY_NAME:
        raise InvalidPhaseError(
            f"Fase desconhecida para reabertura: `{target_phase}`.",
            suggestion=f"Use uma das 7 fases oficiais: {', '.join(PIPELINE_PHASES)}.",
        )
    cleaned_reason = reason.strip()
    if not cleaned_reason:
        raise InvalidPhaseError(
            "É obrigatório informar o motivo da reabertura (`--reason`).",
            suggestion='Exemplo: `gameforge phase reopen design --reason "Ajustar controles no GDD"`.',
        )

    state = load_state(project_root)
    target_idx = PIPELINE_PHASES.index(cleaned)

    subsequent_affected: list[str] = []
    for later_phase in PIPELINE_PHASES[target_idx + 1 :]:
        if later_phase in state.completed_phases or (
            later_phase == state.current_phase and state.phase_status != "not_started"
        ):
            if later_phase not in state.needs_revalidation:
                state.needs_revalidation.append(later_phase)
            subsequent_affected.append(later_phase)

    if cleaned in state.completed_phases:
        state.completed_phases.remove(cleaned)
    if cleaned in state.needs_revalidation:
        state.needs_revalidation.remove(cleaned)

    state.current_phase = cleaned
    state.phase_status = "in_progress"
    state.updated_at = utc_local_now_iso()
    save_state(project_root, state)

    cp = save_checkpoint(
        project_root,
        summary=f"Fase `{cleaned}` reaberta: {cleaned_reason}",
        phase=cleaned,
        phase_status="in_progress",
    )

    updated = load_state(project_root)
    return {
        "reopened_phase": cleaned,
        "reason": cleaned_reason,
        "current_phase": updated.current_phase,
        "needs_revalidation": list(updated.needs_revalidation),
        "checkpoint_id": cp.checkpoint_id,
    }


def _sanitize_slug(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    if not slug:
        raise FeatureQueueError(
            f"Slug de feature inválido: `{raw}`.",
            suggestion="Use letras minúsculas, números e hífens (ex.: `movimento-jogador`).",
        )
    return slug


def _sync_backlog_markdown(project_root: Path, state: ProjectState) -> str:
    """Sincroniza `docs/features/backlog.md` atomicamente a partir de `state.feature_queue`."""
    now = utc_local_now_iso()
    rows = []
    for item in state.feature_queue:
        deps = ", ".join(item.get("depends_on", [])) or "-"
        rows.append(
            f"| {item['feature_id']} | {item['slug']} | {item['title']} | {deps} | {item['status']} |"
        )
    table_body = "\n".join(rows) if rows else "| - | - | Nenhuma feature cadastrada ainda | - | pending |"

    md = f"""# Backlog de Features: {state.project_name}

> Fase 5 — Implementação (uma feature por vez) | Sincronizado em {now}

## 1. Ordem de Implementação

Features implementadas estritamente uma por vez (`/implement-feature <slug>`) respeitando checkpoints e economia de tokens.

## 2. Lista de Features

| ID | Slug | Título | Dependências | Status |
|----|------|--------|--------------|--------|
{table_body}

---
Sincronizado automaticamente pelo GameForge em {now}
"""
    rel_path = "docs/features/backlog.md"
    atomic_write_text(safe_resolve_relative(project_root, rel_path), md)
    state.artifacts["backlog"] = rel_path
    return rel_path


def add_feature(
    project_root: Path,
    slug: str,
    title: str,
    *,
    depends_on: list[str] | None = None,
) -> dict[str, Any]:
    """Cadastra uma nova feature na fila da Fase 5 e sincroniza `docs/features/backlog.md` (RF-04)."""
    clean_slug = _sanitize_slug(slug)
    clean_title = title.strip()
    if not clean_title:
        raise FeatureQueueError(
            "O título da feature (`--title`) não pode ser vazio.",
            suggestion='Exemplo: `gameforge feature add movimento-jogador --title "Movimento e pulo 2D"`.',
        )

    state = load_state(project_root)
    if any(item.get("slug") == clean_slug for item in state.feature_queue):
        raise FeatureQueueError(
            f"Já existe uma feature com o slug `{clean_slug}` no backlog.",
            suggestion="Execute `gameforge feature list` para consultar as features cadastradas.",
        )

    next_num = len(state.feature_queue) + 1
    feature_id = f"F-{next_num:02d}"
    spec_path = f"docs/features/{clean_slug}.md"
    entry: dict[str, Any] = {
        "feature_id": feature_id,
        "slug": clean_slug,
        "title": clean_title,
        "status": "pending",
        "spec_path": spec_path,
        "depends_on": [d.strip() for d in (depends_on or []) if d.strip()],
    }
    state.feature_queue.append(entry)
    _sync_backlog_markdown(project_root, state)
    state.updated_at = utc_local_now_iso()
    save_state(project_root, state)
    from gameforge.docs_hub import refresh_game_index_if_present

    refresh_game_index_if_present(project_root)
    return entry


def list_features(project_root: Path) -> list[dict[str, Any]]:
    state = load_state(project_root)
    return [dict(item) for item in state.feature_queue]


def start_feature(project_root: Path, slug: str) -> dict[str, Any]:
    """Inicia (ou retoma) uma feature da fila garantindo no máximo 1 `in_progress` por vez (RF-04, RN-03, EC-02)."""
    clean_slug = _sanitize_slug(slug)
    state = load_state(project_root)

    target = next((item for item in state.feature_queue if item.get("slug") == clean_slug), None)
    if target is None:
        available = ", ".join(item["slug"] for item in state.feature_queue) or "nenhuma cadastrada"
        raise FeatureQueueError(
            f"Feature `{clean_slug}` não encontrada no backlog (disponíveis: {available}).",
            suggestion=f'Cadastre antes com `gameforge feature add {clean_slug} --title "<descrição>"`.',
        )

    active_other = next(
        (item for item in state.feature_queue if item.get("status") == "in_progress" and item.get("slug") != clean_slug),
        None,
    )
    if active_other is not None:
        raise FeatureQueueError(
            f"Já existe uma feature ativa em andamento: `{active_other['slug']}` ({active_other['feature_id']}).",
            suggestion=(
                f"Conclua com `gameforge feature done {active_other['slug']}` ou pause com "
                f"`gameforge feature pause` antes de iniciar `{clean_slug}`."
            ),
        )

    if target.get("status") == "done":
        raise FeatureQueueError(
            f"A feature `{clean_slug}` já está marcada como concluída (`done`).",
            suggestion="Execute `gameforge feature list` para escolher uma feature pendente.",
        )

    target["status"] = "in_progress"
    state.active_feature = clean_slug
    if state.current_phase == "implementation":
        state.phase_status = "in_progress"
    _sync_backlog_markdown(project_root, state)
    state.updated_at = utc_local_now_iso()
    save_state(project_root, state)

    # Cria spec da feature se ainda não existir em disco
    spec_resolved = safe_resolve_relative(project_root, target["spec_path"])
    if not spec_resolved.is_file():
        init_template(project_root, "feature-spec", feature_slug=clean_slug)

    from gameforge.docs_hub import refresh_game_index_if_present

    refresh_game_index_if_present(project_root)
    return dict(target)


def pause_feature(project_root: Path, *, summary: str = "Feature pausada para próxima sessão") -> dict[str, Any]:
    """Pausa a feature ativa na Fase 5 e grava checkpoint atômico para retomada futura."""
    state = load_state(project_root)
    if not state.active_feature:
        raise FeatureQueueError(
            "Não há nenhuma feature ativa no momento para pausar.",
            suggestion="Execute `gameforge feature list` para conferir o backlog.",
        )

    slug = state.active_feature
    target = next((item for item in state.feature_queue if item.get("slug") == slug), None)
    if target is not None:
        target["status"] = "paused"
    state.phase_status = "paused"
    _sync_backlog_markdown(project_root, state)
    state.updated_at = utc_local_now_iso()
    save_state(project_root, state)

    cp = save_checkpoint(
        project_root,
        summary=summary,
        phase=state.current_phase,
        phase_status="paused",
        feature=slug,
    )
    return {"slug": slug, "status": "paused", "checkpoint_id": cp.checkpoint_id}


def complete_feature(project_root: Path, slug: str, *, summary: str | None = None) -> dict[str, Any]:
    """Marca uma feature como concluída (`done`), limpa `active_feature` e salva checkpoint."""
    clean_slug = _sanitize_slug(slug)
    state = load_state(project_root)
    target = next((item for item in state.feature_queue if item.get("slug") == clean_slug), None)
    if target is None:
        raise FeatureQueueError(
            f"Feature `{clean_slug}` não encontrada no backlog.",
            suggestion="Execute `gameforge feature list` para conferir os slugs válidos.",
        )

    target["status"] = "done"
    if state.active_feature == clean_slug:
        state.active_feature = None
    _sync_backlog_markdown(project_root, state)
    state.updated_at = utc_local_now_iso()
    save_state(project_root, state)

    cp = save_checkpoint(
        project_root,
        summary=summary or f"Feature `{clean_slug}` concluída e validada",
        phase=state.current_phase,
        phase_status="in_progress",
        feature="none",
    )
    return {"slug": clean_slug, "status": "done", "checkpoint_id": cp.checkpoint_id}


def recommend_next_action(project_root: Path) -> dict[str, Any]:
    """Analisa o estado completo do projeto e recomenda exatamente 1 próximo comando claro (RF-06, RN-06)."""
    state = load_state(project_root)
    done_count = len([p for p in state.completed_phases if p in PIPELINE_PHASES])
    total = len(PIPELINE_PHASES)

    if state.current_phase == "completed":
        return {
            "project_name": state.project_name,
            "phase": "completed",
            "summary_lines": [
                f"Projeto `{state.project_name}` concluiu todas as {total}/{total} fases do GameForge!",
                f"Último checkpoint: {state.last_checkpoint_id or 'registrado'}.",
            ],
            "recommended_command": "gameforge build",
            "reason": "Build final e checklist de lançamento concluídos; pronto para publicar e vender.",
        }

    # Prioridade 1: bug blocker aberto na Fase 6 (QA)
    if state.current_phase == "qa":
        qa_path = state.artifacts.get("qa-report", "docs/qa/qa-report.md")
        if safe_resolve_relative(project_root, qa_path).is_file():
            qa_report = validate_artifact(project_root, qa_path, "qa-report")
            blockers = int(qa_report.get("metrics", {}).get("open_blockers", 0))
            if blockers > 0:
                return {
                    "project_name": state.project_name,
                    "phase": "qa",
                    "summary_lines": [
                        f"Projeto `{state.project_name}` ({done_count}/{total} fases concluídas) está em QA.",
                        f"Foram encontrados {blockers} bug(s) blocker em aberto em `{qa_path}` bloqueando o lançamento.",
                    ],
                    "recommended_command": "/qa-run",
                    "reason": "Corrija e reteste os bugs blocker antes de avançar para `/polish-release`.",
                }

    # Prioridade 2: Fase 5 (Implementação) com feature pausada, ativa ou pendente
    if state.current_phase == "implementation":
        in_prog = next((f for f in state.feature_queue if f.get("status") == "in_progress"), None)
        if in_prog:
            return {
                "project_name": state.project_name,
                "phase": "implementation",
                "summary_lines": [
                    f"Projeto `{state.project_name}` ({done_count}/{total} fases concluídas) na Fase 5.",
                    f"Feature ativa em andamento: `{in_prog['slug']}` ({in_prog['title']}).",
                ],
                "recommended_command": f"/implement-feature {in_prog['slug']}",
                "reason": "Continue implementando a feature ativa antes de abrir a próxima.",
            }
        paused = next((f for f in state.feature_queue if f.get("status") == "paused"), None)
        if paused:
            return {
                "project_name": state.project_name,
                "phase": "implementation",
                "summary_lines": [
                    f"Projeto `{state.project_name}` ({done_count}/{total} fases concluídas) pausado na Fase 5.",
                    f"Feature pausada pronta para retomada: `{paused['slug']}` ({paused['title']}).",
                ],
                "recommended_command": f"/implement-feature {paused['slug']}",
                "reason": "Retome de onde parou sem perder o contexto salvo no checkpoint.",
            }
        pending = next((f for f in state.feature_queue if f.get("status") == "pending"), None)
        if pending:
            return {
                "project_name": state.project_name,
                "phase": "implementation",
                "summary_lines": [
                    f"Projeto `{state.project_name}` ({done_count}/{total} fases concluídas) na Fase 5.",
                    f"Próxima feature na fila: `{pending['slug']}` ({pending['title']}).",
                ],
                "recommended_command": f"/implement-feature {pending['slug']}",
                "reason": "Implemente uma feature por vez mantendo baixo consumo de tokens.",
            }
        if state.feature_queue and all(f.get("status") == "done" for f in state.feature_queue):
            return {
                "project_name": state.project_name,
                "phase": "implementation",
                "summary_lines": [
                    f"Projeto `{state.project_name}` ({done_count}/{total} fases concluídas) finalizou todas as features do backlog.",
                    "Salve o checkpoint final da Fase 5 para entrar em QA.",
                ],
                "recommended_command": '/qa-run',
                "reason": "Todas as features cadastradas foram concluídas; hora de rodar QA e testes.",
            }

    # Caso padrão: orientar fase atual (sinalizando eventual revalidação pendente)
    phase_label = PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase)
    cmd = PHASE_COMMANDS.get(state.current_phase, "/start")
    summary = [
        f"Projeto `{state.project_name}`: {done_count}/{total} fases concluídas.",
        f"Etapa atual: {phase_label} ({state.phase_status}).",
    ]
    if state.needs_revalidation:
        summary.append(f"Atenção: fases pendentes de revalidação após reabertura: {', '.join(state.needs_revalidation)}.")

    return {
        "project_name": state.project_name,
        "phase": state.current_phase,
        "summary_lines": summary[:3],
        "recommended_command": cmd,
        "reason": f"Execute `{cmd}` para avançar com segurança na {phase_label}.",
    }
