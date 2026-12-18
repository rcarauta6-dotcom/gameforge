"""Interface de linha de comando (CLI) do GameForge (T012)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from gameforge import __version__
from gameforge.agents import agents_for_phase, list_agents, render_agents_help
from gameforge.assets_gen import (
    PALETTES,
    SFX_PRESETS,
    SPRITE_GRIDS,
    generate_asset_pack,
    generate_sfx,
    generate_sprite,
    list_asset_presets,
)
from gameforge.blender_pipeline import (
    ART_STYLES,
    MODEL_PRESETS,
    SUPPORTED_EXPORT_FORMATS,
    WORKFLOW_MODES,
    configure_blender,
    generate_blender_model_script,
    generate_turnaround_preview,
    get_asset_orchestration_plan,
    get_blender_status,
    import_asset_to_engine,
    init_art_bible,
    inspect_asset_qa,
    install_blender_bridge,
    run_blender_script,
)
from gameforge.checkpoints import list_checkpoints, rollback_to_checkpoint, save_checkpoint
from gameforge.context import build_context_manifest
from gameforge.digest import DEFAULT_MAX_LINES, build_context_digest
from gameforge.docs_hub import (
    CATEGORY_BY_ID,
    DEFAULT_INDEX_MAX_LINES,
    VALID_DOC_STATUSES,
    append_story_note,
    build_resume_brief,
    create_hub_doc,
    get_discovery_questions,
    list_hub_docs,
    sync_game_index,
    update_hub_doc,
)
from gameforge.engine_advisor import (
    check_environment,
    list_engine_profiles,
    recommend_engines,
    run_engine_command,
    select_engine,
    verify_environment,
)
from gameforge.errors import (
    EXIT_ENV_ERROR,
    EXIT_OK,
    EXIT_USER_ERROR,
    GameForgeError,
    InvalidPhaseError,
)
from gameforge.mcp_server import (
    SUPPORTED_MCP_CLIENTS,
    SUPPORTED_MCP_ENGINES,
    GameForgeMcpServer,
    get_mcp_status,
    init_mcp_config,
    list_mcp_engines,
)
from gameforge.pipeline import (
    add_feature,
    can_enter_phase,
    complete_feature,
    get_start_guide,
    list_features,
    pause_feature,
    recommend_next_action,
    reopen_phase,
    show_pipeline,
    start_feature,
)
from gameforge.scaffolder import SUPPORTED_SCAFFOLD_PROFILES, scaffold_project
from gameforge.skills_installer import TARGET_SKILL_DIRS, install_skills, uninstall_skills
from gameforge.wizard import run_wizard
from gameforge.state import (
    PHASE_LABELS_PTBR,
    PIPELINE_PHASES,
    VALID_PHASE_STATUSES,
    VALID_PHASES,
    init_project,
    load_state,
    recommended_next_command,
)
from gameforge.templates import init_template, list_templates
from gameforge.validator import validate_all_artifacts, validate_artifact


def _print_json(data: Any) -> None:
    sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _parse_artifacts(raw_items: list[str] | None) -> dict[str, str]:
    parsed: dict[str, str] = {}
    if not raw_items:
        return parsed
    for item in raw_items:
        if "=" not in item:
            raise InvalidPhaseError(
                f"Formato inválido em `--artifact`: `{item}`.",
                suggestion="Use o formato `nome=caminho/relativo.md`, ex.: `--artifact gdd=docs/game/gdd.md`.",
            )
        key, value = item.split("=", 1)
        if not key.strip() or not value.strip():
            raise InvalidPhaseError(
                f"Nome ou caminho vazio em `--artifact`: `{item}`.",
                suggestion="Informe chave e caminho relativo separados por `=`.",
            )
        parsed[key.strip()] = value.strip()
    return parsed


def _resolve_project_dir(raw_dir: str) -> Path:
    path = Path(raw_dir)
    if path.exists() and not path.is_dir():
        raise GameForgeError(
            f"O caminho informado não é um diretório: `{path}`.",
            suggestion="Informe uma pasta válida em `--project-dir`.",
            exit_code=EXIT_ENV_ERROR,
        )
    return path


def _handle_init(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    state = init_project(project_root, args.name)
    next_cmd = recommended_next_command(state)

    if args.json:
        _print_json({"state": state.to_dict(), "next_command": next_cmd})
        return EXIT_OK

    print(f"Projeto GameForge '{state.project_name}' criado com sucesso em: {project_root.resolve()}")
    print("Estrutura criada: .gameforge/state.json, docs/GAME_INDEX.md, docs/story/historia.md, docs/{mechanics,world,enemies,systems,assets,game,features,qa}/")
    print(f"Próximo passo recomendado: {next_cmd}")
    return EXIT_OK


def _handle_status(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    state = load_state(project_root)
    next_cmd = recommended_next_command(state)
    completed_count = len([p for p in state.completed_phases if p in PIPELINE_PHASES])
    total_phases = len(PIPELINE_PHASES)

    payload = {
        "project_name": state.project_name,
        "current_phase": state.current_phase,
        "phase_label": PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase),
        "phase_status": state.phase_status,
        "active_feature": state.active_feature,
        "selected_engine": state.selected_engine,
        "completed_phases_count": completed_count,
        "total_phases": total_phases,
        "last_checkpoint_id": state.last_checkpoint_id,
        "next_command": next_cmd,
        "state": state.to_dict(),
    }

    if args.json:
        _print_json(payload)
        return EXIT_OK

    print(f"GameForge — Projeto: {state.project_name}")
    print(f"Progresso: {completed_count}/{total_phases} fases concluídas")
    print(f"Fase atual: {payload['phase_label']} ({state.phase_status})")
    if state.active_feature:
        print(f"Feature ativa: {state.active_feature}")
    if state.selected_engine:
        print(f"Engine escolhida: {state.selected_engine}")
    print(f"Último checkpoint: {state.last_checkpoint_id or 'nenhum salvo ainda'}")
    print(f"Próximo passo recomendado: {next_cmd}")
    return EXIT_OK


def _handle_context(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    manifest = build_context_manifest(project_root)

    if args.json:
        _print_json(manifest)
        return EXIT_OK

    print(f"Contexto mínimo — {manifest['project_name']} (fase: {manifest['phase']})")
    if manifest["active_feature"]:
        print(f"Feature ativa: {manifest['active_feature']}")
    if manifest["files"]:
        print("Arquivos essenciais para carregar nesta sessão:")
        for entry in manifest["files"]:
            print(
                f"  - [{entry['status']}] {entry['path']} "
                f"({entry['chars']} chars, ~{entry['estimated_tokens']} tokens)"
            )
    else:
        print("Nenhum documento .md obrigatório existente para esta fase ainda.")

    if manifest["missing_files"]:
        print("ATENÇÃO — Artefatos registrados ausentes no disco:")
        for missing in manifest["missing_files"]:
            print(
                f"  - [MISSING] {missing['path']} "
                f"(regenere executando: {missing['regenerate_command']})"
            )

    print(
        f"Total carregado: {manifest['total_files']} arquivo(s), "
        f"{manifest['total_chars']} caracteres (~{manifest['total_estimated_tokens']} tokens)"
    )
    return EXIT_OK


def _handle_checkpoint_save(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    artifacts = _parse_artifacts(args.artifact)
    snapshot = save_checkpoint(
        project_root,
        summary=args.summary,
        phase=args.phase,
        phase_status=args.status,
        feature=args.feature,
        artifacts=artifacts,
        selected_engine=args.engine,
    )
    state = load_state(project_root)
    next_cmd = recommended_next_command(state)

    if args.json:
        _print_json({"checkpoint": snapshot.to_summary_dict(), "state": state.to_dict(), "next_command": next_cmd})
        return EXIT_OK

    print(f"Checkpoint salvo com sucesso: {snapshot.checkpoint_id}")
    print(f"Resumo: {snapshot.summary}")
    print(f"Fase atual após checkpoint: {PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase)}")
    print(f"Próximo passo recomendado: {next_cmd}")
    return EXIT_OK


def _handle_checkpoint_list(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    # Garante erro amigável caso esteja fora de um projeto GameForge (sem quebrar se state estiver corrompido)
    if not (project_root / ".gameforge").is_dir():
        load_state(project_root)

    checkpoints = list_checkpoints(project_root)
    summaries = [cp.to_summary_dict() for cp in checkpoints]

    if args.json:
        _print_json({"checkpoints": summaries, "total": len(summaries)})
        return EXIT_OK

    if not summaries:
        print("Nenhum checkpoint salvo ainda. Use `gameforge checkpoint save --summary \"...\"`.")
        return EXIT_OK

    print(f"Checkpoints disponíveis ({len(summaries)}):")
    for item in summaries:
        tag = "BACKUP" if item["kind"] == "rollback_backup" else "CP"
        feat_str = f" | feature: {item['feature']}" if item["feature"] else ""
        print(f"  - [{tag}] {item['checkpoint_id']} | {item['phase']}{feat_str} | {item['summary']}")
    return EXIT_OK


def _handle_rollback(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = rollback_to_checkpoint(project_root, args.checkpoint_id)

    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Estado restaurado com sucesso para o checkpoint: {result['restored_checkpoint_id']}")
    if result["backup_checkpoint_id"]:
        print(f"Backup automático do estado anterior salvo como: {result['backup_checkpoint_id']}")
    if result["corrupted_backup_path"]:
        print(f"Cópia do state.json corrompido preservada em: {result['corrupted_backup_path']}")
    return EXIT_OK


def _handle_template_list(args: argparse.Namespace) -> int:
    items = list_templates()
    if args.json:
        _print_json({"templates": items, "total": len(items)})
        return EXIT_OK

    print(f"Templates oficiais do GameForge ({len(items)}):")
    for item in items:
        score_tag = " [score 0-100]" if item["scored"] else ""
        print(f"  - {item['type']} ({item['phase']}) -> {item['default_path']}{score_tag}")
        print(f"      {item['description']}")
    return EXIT_OK


def _handle_template_init(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = init_template(
        project_root,
        args.type,
        feature_slug=args.feature,
        overwrite=args.overwrite,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Template `{result['type']}` criado com sucesso em: {result['path']}")
    if result["registered_in_state"]:
        print(f"Registrado em `.gameforge/state.json` sob a chave `{result['state_key']}`.")
    print(f"Após preencher o arquivo, valide com: gameforge validate {result['path']} --type {result['type']}")
    return EXIT_OK


def _print_validation_report_human(report: dict[str, Any]) -> None:
    score_txt = ""
    if report["score"] is not None:
        score_txt = f" | score: {report['score']}/100 (mínimo {report['min_score_required']})"
    print(f"[{report['status']}] {report['file_path']} ({report['artifact_type']}){score_txt}")
    if report["missing_sections"]:
        print("  Seções obrigatórias ausentes:")
        for sec in report["missing_sections"]:
            print(f"    - {sec}")
    if report["empty_sections"]:
        print("  Seções obrigatórias vazias:")
        for sec in report["empty_sections"]:
            print(f"    - {sec}")
    if report["unfilled_placeholders"]:
        print("  Marcadores pendentes encontrados:")
        for ph in report["unfilled_placeholders"]:
            print(f"    - Linha {ph['line']}: {ph['text']}")
    for warn in report["warnings"]:
        print(f"  Aviso: {warn}")


def _handle_validate(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    if args.all:
        summary = validate_all_artifacts(project_root)
        if args.json:
            _print_json(summary)
        else:
            if not summary["reports"]:
                print("Nenhum artefato registrado em `.gameforge/state.json` para validar.")
            for rep in summary["reports"]:
                _print_validation_report_human(rep)
            overall = "PASS" if summary["all_passed"] else "FAIL"
            print(f"Resultado geral: {overall} ({summary['total_validated']} validado(s), {summary['failed_count']} falha(s))")
        return EXIT_OK if summary["all_passed"] else EXIT_USER_ERROR

    if not args.path or not args.type:
        raise InvalidPhaseError(
            "Informe `<caminho> --type <tipo>` ou use `--all` para validar todos os artefatos registrados.",
            suggestion="Exemplo: `gameforge validate docs/game/game-brief.md --type game-brief` ou `gameforge validate --all`.",
        )

    report = validate_artifact(project_root, args.path, args.type)
    if args.json:
        _print_json(report)
    else:
        _print_validation_report_human(report)
    return EXIT_OK if report["passed"] else EXIT_USER_ERROR


def _handle_digest_build(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = build_context_digest(project_root, max_lines=args.max_lines)
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Resumo compacto gerado com sucesso em: {result['path']}")
    print(
        f"Tamanho: {result['lines']}/{result['max_lines']} linhas, "
        f"{result['chars']} caracteres (~{result['estimated_tokens']} tokens)"
    )
    return EXIT_OK


def _handle_agents_list(args: argparse.Namespace) -> int:
    agents = list_agents(tier=args.tier)
    if args.json:
        _print_json({"agents": agents, "total": len(agents)})
        return EXIT_OK

    print(f"Agentes do GameForge ({len(agents)}):")
    for tier in (1, 2, 3):
        tier_items = [a for a in agents if a["tier"] == tier]
        if not tier_items:
            continue
        print(f"  Tier {tier}:")
        for a in tier_items:
            phases = ", ".join(a["phases"])
            print(f"    - {a['id']} ({a['display_name']}) | fases: {phases}")
    return EXIT_OK


def _handle_agents_for_phase(args: argparse.Namespace) -> int:
    agents = agents_for_phase(args.phase)
    if args.json:
        _print_json({"phase": args.phase, "agents": agents, "total": len(agents)})
        return EXIT_OK

    print(f"Agentes ativos na fase `{args.phase}` ({len(agents)}):")
    for a in agents:
        print(f"  - {a['display_name']} (Tier {a['tier']}): {a['summary_ptbr']} [{a['agent_doc_relpath']}]")
    return EXIT_OK


def _handle_agents_help(args: argparse.Namespace) -> int:
    text = render_agents_help(phase=args.phase)
    if args.json:
        agents = agents_for_phase(args.phase) if args.phase else list_agents()
        _print_json({"phase": args.phase, "help_text": text, "agents": agents})
        return EXIT_OK
    print(text)
    return EXIT_OK


def _handle_install_skills(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = install_skills(
        project_root,
        target=args.target,
        dest=args.dest,
        force=args.force,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    targets_str = ", ".join(result["targets"])
    print(f"Agent Skills do GameForge instalados com sucesso para: {targets_str}")
    print(
        f"Total gravado: {result['installed_count']} arquivo(s) "
        f"({result['root_skills_count']} skills raiz + {result['agents_count']} papéis em gameforge/agents/)"
    )
    print(f"Manifesto registrado em: {result['manifest_path']}")
    print("Próximo passo: digite `/start` no seu assistente de IA para começar seu jogo!")
    return EXIT_OK


def _handle_uninstall_skills(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = uninstall_skills(project_root)
    if args.json:
        _print_json(result)
        return EXIT_OK

    if result["removed_count"] == 0 and not result["manifest_removed"]:
        print("Nenhum skill do GameForge instalado neste workspace.")
        return EXIT_OK

    print(f"Desinstalação concluída: {result['removed_count']} arquivo(s) do GameForge removido(s).")
    print("Skills de outros frameworks na mesma pasta foram preservados.")
    return EXIT_OK


def _handle_env_check(args: argparse.Namespace) -> int:
    report = check_environment()
    if args.json:
        _print_json(report)
        return EXIT_OK

    print(f"Diagnóstico local — SO: {report['os_name']} | Python: {report['python_version']}")
    for name, info in report["detected_tools"].items():
        tag = "(OK)" if info["available"] else f"({info['status'].upper()})"
        ver = f" — {info['version']}" if info["version"] else ""
        print(f"  - {name}: {tag}{ver}")
    return EXIT_OK


def _handle_env_verify(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = verify_environment(project_root)
    if args.json:
        _print_json(result)
        return EXIT_OK if result["ready"] else EXIT_USER_ERROR

    print(f"Verificando ambiente para `{result['selected_engine']}`...")
    print(f"Comando executado: {result['command']}")
    if result["ready"]:
        print("AMBIENTE PRONTO (READY)!")
        if result["output"]:
            print(f"Saída: {result['output']}")
        print("Agora você já pode executar seu jogo com: gameforge run")
        return EXIT_OK

    print(f"AMBIENTE PENDENTE (NOT_READY): {result['error']}")
    if result["install_guide"]:
        print(f"Como preparar ({result['os_name']}): {result['install_guide']}")
    return EXIT_USER_ERROR


def _handle_engine_profiles(args: argparse.Namespace) -> int:
    profiles = list_engine_profiles()
    if args.json:
        _print_json({"profiles": profiles, "total": len(profiles)})
        return EXIT_OK

    print(f"Perfis de engine 2D do GameForge ({len(profiles)}):")
    for p in profiles:
        exports = ", ".join(p["export_targets"])
        print(f"  - {p['id']}: {p['display_name']} | exportação: {exports} | setup: {p['setup_difficulty']}")
        print(f"      {p['notes_ptbr']}")
    return EXIT_OK


def _handle_engine_recommend(args: argparse.Namespace) -> int:
    env_report = check_environment()
    ranked = recommend_engines(env_report, genre=args.genre)
    if args.json:
        _print_json({"environment": env_report, "recommendations": ranked})
        return EXIT_OK

    print("Recomendações de engine 2D para o seu PC:")
    for idx, item in enumerate(ranked, start=1):
        print(f"  {idx}. {item['id']} ({item['display_name']}) — afinidade: {item['fit_score']} pts")
        print(f"     Motivo: {item['reason_ptbr']}")
    return EXIT_OK


def _handle_engine_select(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = select_engine(
        project_root,
        args.profile,
        rationale=args.rationale,
        setup_cmd=args.setup_cmd,
        verify_cmd=args.verify_cmd,
        run_cmd=args.run_cmd,
        test_cmd=args.test_cmd,
        build_cmd=args.build_cmd,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Engine selecionada com sucesso: {result['selected_engine']} ({result['display_name']})")
    print(f"Documentação gerada em: {result['tech_stack_path']}")
    print("Próximo passo: execute `gameforge env verify` para confirmar que o ambiente está pronto.")
    return EXIT_OK


def _make_engine_wrapper_handler(action: str):
    def _handler(args: argparse.Namespace) -> int:
        project_root = _resolve_project_dir(args.project_dir)
        state = load_state(project_root)
        planned_cmd = (state.engine_commands or {}).get(action, "").strip()
        if planned_cmd and not args.json:
            print(f"[GameForge {action}] Executando comando: {planned_cmd}")
        result = run_engine_command(project_root, action, capture=args.json)
        if args.json:
            _print_json(result)
        return int(result["returncode"])

    return _handler


def _handle_pipeline_show(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    view = show_pipeline(project_root)
    if args.json:
        _print_json(view)
        return EXIT_OK

    print(f"Pipeline GameForge (7 fases) — Projeto: {view['project_name']}")
    for idx, item in enumerate(view["phases"], start=1):
        agents_names = ", ".join(a["display_name"] for a in item["agents"])
        print(f"  {idx}. [{item['status'].upper()}] {item['title']} ({item['command']})")
        print(f"     Agentes: {agents_names} | Saída: {item['expected_output']}")
    return EXIT_OK


def _handle_phase_can_enter(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = can_enter_phase(project_root, args.phase)
    if args.json:
        _print_json(result)
        return EXIT_OK if result["allowed"] else EXIT_USER_ERROR

    if result["allowed"]:
        print(f"[LIBERADO] Pré-requisitos satisfeitos para entrar em `{result['target_phase']}` ({result['recommended_command']}).")
        return EXIT_OK

    print(f"[BLOQUEADO] Ainda não é possível entrar em `{result['target_phase']}`:")
    for item in result["missing_prerequisites"]:
        print(f"  - {item}")
    print(f"Próximo comando recomendado: {result['recommended_command']}")
    return EXIT_USER_ERROR


def _handle_phase_start_guide(args: argparse.Namespace) -> int:
    guide = get_start_guide(args.clarity)
    if args.json:
        _print_json(guide)
        return EXIT_OK

    print(guide["title"])
    for idx, q in enumerate(guide["questions"], start=1):
        print(f"  {idx}. {q}")
    return EXIT_OK


def _handle_phase_reopen(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = reopen_phase(project_root, args.phase, reason=args.reason)
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Fase `{result['reopened_phase']}` reaberta com checkpoint de auditoria: {result['checkpoint_id']}")
    if result["needs_revalidation"]:
        print(f"Fases marcadas para revalidação: {', '.join(result['needs_revalidation'])}")
    return EXIT_OK


def _handle_feature_add(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    deps = [d.strip() for d in args.depends_on.split(",") if d.strip()] if args.depends_on else []
    entry = add_feature(project_root, args.slug, args.title, depends_on=deps)
    if args.json:
        _print_json(entry)
        return EXIT_OK

    print(f"Feature cadastrada: {entry['feature_id']} `{entry['slug']}` — {entry['title']}")
    print("Backlog atualizado em: docs/features/backlog.md")
    return EXIT_OK


def _handle_feature_list(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    items = list_features(project_root)
    if args.json:
        _print_json({"features": items, "total": len(items)})
        return EXIT_OK

    if not items:
        print("Nenhuma feature cadastrada ainda. Use `gameforge feature add <slug> --title \"...\"`.")
        return EXIT_OK

    print(f"Fila de features ({len(items)}):")
    for item in items:
        print(f"  - [{item['status'].upper()}] {item['feature_id']} {item['slug']} — {item['title']}")
    return EXIT_OK


def _handle_feature_start(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    entry = start_feature(project_root, args.slug)
    if args.json:
        _print_json(entry)
        return EXIT_OK

    print(f"Feature ativa iniciada: {entry['feature_id']} `{entry['slug']}` — {entry['title']}")
    print(f"Spec: {entry['spec_path']}")
    return EXIT_OK


def _handle_feature_pause(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = pause_feature(project_root, summary=args.summary)
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Feature `{result['slug']}` pausada com segurança (checkpoint: {result['checkpoint_id']}).")
    print("Quando voltar, digite `gameforge next` para retomar exatamente deste ponto.")
    return EXIT_OK


def _handle_feature_done(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = complete_feature(project_root, args.slug, summary=args.summary)
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(f"Feature `{result['slug']}` concluída (checkpoint: {result['checkpoint_id']}).")
    print("Execute `gameforge next` para ver o próximo passo recomendado.")
    return EXIT_OK


def _handle_next(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    rec = recommend_next_action(project_root)
    if args.json:
        _print_json(rec)
        return EXIT_OK

    for line in rec["summary_lines"]:
        print(line)
    print(f"Próximo passo recomendado: {rec['recommended_command']}")
    print(f"Por quê: {rec['reason']}")
    return EXIT_OK


def _handle_scaffold(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = scaffold_project(
        project_root,
        profile=args.profile,
        dry_run=args.dry_run,
        force=args.force,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    if result["dry_run"]:
        print(f"[DRY-RUN] Starter `{result['profile']}` criaria {len(result['created_files'])} arquivo(s):")
        for rel in result["created_files"]:
            print(f"  - {rel}")
        if result["conflicts"]:
            print(f"Conflitos detectados (exigirão --force): {', '.join(result['conflicts'])}")
        return EXIT_OK

    print(f"Starter `{result['profile']}` criado com sucesso ({len(result['created_files'])} arquivo(s)):")
    for rel in result["created_files"]:
        print(f"  - {rel}")
    print(f"Checkpoint salvo: {result['checkpoint_id']}")
    print("Próximo passo: rode `gameforge test` e `gameforge run` para ver o protótipo em ação!")
    return EXIT_OK


def _handle_assets_list(args: argparse.Namespace) -> int:
    catalog = list_asset_presets()
    if args.json:
        _print_json(catalog)
        return EXIT_OK

    print("Catálogo procedural de assets do GameForge (zero dependências):")
    print(f"  Sprites 2D (PNG RGBA): {', '.join(catalog['sprites'])}")
    print(f"  Paletas disponíveis: {', '.join(catalog['palettes'])}")
    print("  Efeitos sonoros (WAV 16-bit PCM):")
    for item in catalog["sfx"]:
        print(f"    - {item['preset']} ({int(item['duration_s'] * 1000)}ms): {item['description']}")
    return EXIT_OK


def _handle_assets_sprite(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = generate_sprite(
        project_root,
        args.preset,
        palette=args.palette,
        scale=args.scale,
        output=args.output,
        force=args.force,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(
        f"Sprite PNG gerado: {result['path']} "
        f"({result['width']}x{result['height']} px, paleta `{result['palette']}`, {result['bytes']} bytes)"
    )
    return EXIT_OK


def _handle_assets_sfx(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = generate_sfx(
        project_root,
        args.preset,
        output=args.output,
        force=args.force,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(
        f"Efeito sonoro WAV gerado: {result['path']} "
        f"({result['duration_ms']}ms, {result['sample_rate']} Hz, {result['bytes']} bytes)"
    )
    return EXIT_OK


def _handle_assets_pack(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    result = generate_asset_pack(
        project_root,
        palette=args.palette,
        scale=args.scale,
        force=args.force,
    )
    if args.json:
        _print_json(result)
        return EXIT_OK

    print(
        f"Pacote de assets gerado com sucesso (paleta `{result['palette']}`, escala {result['scale']}x): "
        f"{len(result['sprites'])} sprite(s) PNG + {len(result['sfx'])} efeito(s) WAV."
    )
    print(f"Manifesto: {result['manifest_path']}")
    if result["checkpoint_id"]:
        print(f"Checkpoint salvo: {result['checkpoint_id']}")
    return EXIT_OK


def _handle_resume(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    brief = build_resume_brief(project_root)

    if args.json:
        _print_json(brief)
        return EXIT_OK

    print(f"GameForge Retomada Rápida — {brief['project_name']}")
    print(f"Índice Mestre (leia primeiro): {brief['index_path']}")
    print(f"Engine: {brief['selected_engine'] or 'não definida'} | Fase: {brief['phase_label']} ({brief['phase_status']})")
    if brief["active_doc"]:
        doc = brief["active_doc"]
        print(
            f"Foco ativo: [{doc['status'].upper()}] {doc['title']} ({doc['path']}) "
            f"| certo: {doc['approved_count']} | feito: {doc['done_count']} | falta: {doc['todo_count']}"
        )
        if doc["todo_items"]:
            print("Pendências abertas:")
            for item in doc["todo_items"][:5]:
                print(f"  - [ ] {item}")
    print(f"Ordem recomendada de leitura: {', '.join(brief['recommended_read_order'])}")
    print(f"Orientação: {brief['guidance_ptbr']}")
    return EXIT_OK


def _handle_hub_sync(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = sync_game_index(project_root, max_lines=args.max_lines)
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Índice mestre sincronizado em: {res['path']} ({res['lines']}/{res['max_lines']} linhas)")
    print(f"Documentos modulares indexados: {res['total_hub_docs']} | Foco ativo: {res['active_doc'] or 'nenhum'}")
    return EXIT_OK


def _handle_hub_list(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    items = list_hub_docs(project_root, category=args.category)
    if args.json:
        _print_json({"docs": items, "total": len(items)})
        return EXIT_OK

    if not items:
        print("Nenhum documento modular criado ainda. Use `gameforge hub create mechanic <slug> --title \"...\"`.")
        return EXIT_OK

    print(f"Documentos no Hub Vivo ({len(items)}):")
    for item in items:
        mark = " [ATIVO]" if item["is_active"] else ""
        print(
            f"  - [{item['status'].upper()}] {item['key']} — {item['title']} ({item['path']}) "
            f"| certo: {item['approved_count']} | feito: {item['done_count']} | falta: {item['todo_count']}{mark}"
        )
    return EXIT_OK


def _handle_hub_create(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = create_hub_doc(
        project_root,
        args.category,
        args.slug,
        args.title,
        summary=args.summary,
        set_active=args.active,
        overwrite=args.overwrite,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Documento modular criado: {res['path']} (índice atualizado: {res['index_path']}, {res['index_lines']} linhas)")
    print("Perguntas de alinhamento recomendadas antes de implementar:")
    for idx, q in enumerate(res["discovery_questions"], start=1):
        print(f"  {idx}. {q}")
    return EXIT_OK


def _handle_hub_update(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = update_hub_doc(
        project_root,
        args.category,
        args.slug,
        status=args.status,
        approved_items=args.approved,
        done_items=args.done,
        todo_items=args.todo,
        note=args.note,
        set_active=args.active,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    prog = res["progress"]
    print(
        f"Documento atualizado: {res['path']} [{res['status'].upper()}] "
        f"(certo: {prog['approved_count']}, feito: {prog['done_count']}, falta: {prog['todo_count']})"
    )
    print(f"Índice mestre sincronizado: {res['index_path']} ({res['index_lines']} linhas)")
    return EXIT_OK


def _handle_hub_questions(args: argparse.Namespace) -> int:
    res = get_discovery_questions(args.category, title=args.title)
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Perguntas de alinhamento — {res['label_ptbr']}:")
    for idx, q in enumerate(res["questions"], start=1):
        print(f"  {idx}. {q}")
    return EXIT_OK


def _handle_story_note(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = append_story_note(project_root, args.text, summary=args.summary)
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"História viva atualizada em: {res['story_path']}")
    print(f"Índice mestre sincronizado em: {res['index_path']} ({res['index_lines']} linhas)")
    return EXIT_OK


def _handle_mcp_list(args: argparse.Namespace) -> int:
    engines = list_mcp_engines()
    if args.json:
        _print_json({"mcp_servers": engines, "total": len(engines)})
        return EXIT_OK

    print(f"Servidores MCP nativos do GameForge ({len(engines)}):")
    for item in engines:
        print(f"  - {item['engine']} ({item['server_name']}): {item['display_name']}")
        print(f"      Bridge: {item['bridge_script']} | Tools: {len(item['tools'])}")
        print(f"      Comando: {item['serve_command']}")
    return EXIT_OK


def _handle_mcp_init(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = init_mcp_config(
        project_root,
        engine=args.engine,
        client=args.client,
        force=args.force,
        install_bridge=args.install_bridge,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Servidor MCP `{res['server_name']}` inicializado com sucesso!")
    print(f"Arquivos gerados: {', '.join(res['written_files'])}")
    if res.get("installed_bridge_path"):
        print(f"Script de ponte instalado: {res['installed_bridge_path']}")
    print(f"Ponte do editor: {res['bridge_inbox']} -> {res['bridge_outbox']}")
    print(f"Para iniciar manualmente: python3 -m gameforge mcp serve --engine {res['engine']}")
    return EXIT_OK


def _handle_mcp_status(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    status = get_mcp_status(project_root)
    if args.json:
        _print_json(status)
        return EXIT_OK

    print(f"GameForge MCP Status — Engine selecionada: {status['selected_engine'] or 'não definida'}")
    print(f"Config principal: {status['config_path']} ({'OK' if status['config_exists'] else 'NÃO CRIADA'})")
    print(f"Servidores configurados: {', '.join(status['configured_servers']) or 'nenhum'}")
    for eng, b in status["bridges"].items():
        state_lbl = "PRONTO" if b["ready"] else "NÃO INICIALIZADO"
        print(f"  - Bridge {eng}: {state_lbl} (inbox: {b['pending_inbox']}, outbox: {b['completed_outbox']})")
    return EXIT_OK


def _handle_mcp_serve(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    server = GameForgeMcpServer(project_root, engine=args.engine)
    return server.serve_stdio()


def _handle_blender_configure(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = configure_blender(
        project_root,
        blender_path=args.path,
        export_format=args.export_format,
        import_dir=args.import_dir,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    cfg = res["blender_config"]
    print(f"Configuração Blender salva — Pasta: {cfg.get('blender_dir') or 'auto'} | Executável: {cfg.get('executable_path') or 'não encontrado'}")
    print(f"Status: {'PRONTO (' + str(cfg.get('version')) + ')' if res['ready'] else 'PENDENTE (' + str(res['probe'].get('error') or 'não verificado') + ')'}")
    print(f"Formato padrão: {cfg['export_format']} | Destino na engine: {cfg['engine_import_dir']}")
    print(f"Orientação: {res['prompt_for_user_ptbr']}")
    return EXIT_OK


def _handle_blender_status(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    st = get_blender_status(project_root)
    if args.json:
        _print_json(st)
        return EXIT_OK

    print(f"GameForge Blender Status — Engine do jogo: {st['selected_engine'] or 'não definida'}")
    print(f"Pasta do Blender: {st['blender_dir'] or 'não configurada'}")
    print(f"Executável: {st['executable_path'] or 'não encontrado'} ({'OK — ' + str(st['version']) if st['available'] else 'NÃO DETECTADO'})")
    print(f"Formato padrão: {st['export_format']} -> Importação na engine: {st['engine_import_dir']}")
    print(f"Ponte Blender: {st['bridge_script_path']} ({'OK' if st['bridge_script_present'] else 'não instalada'})")
    print(f"Art Bible: {st['art_bible_path']} ({'OK — estilo ' + str(st['art_style'] or 'definido') if st['art_bible_present'] else 'pendente'})")
    print(
        f"Arquivos: {len(st['blend_files'])} .blend | {len(st['script_files'])} script(s) bpy | "
        f"{len(st['preview_files'])} preview(s) | {len(st['qa_report_files'])} QA report(s) | "
        f"{len(st['export_files'])} exportado(s) | {len(st['imported_files'])} importado(s) | "
        f"{st['asset_docs_count']} MD(s) em docs/assets/"
    )
    print(f"Próximo passo: {st['prompt_for_user_ptbr']}")
    return EXIT_OK


def _handle_blender_art_bible(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = init_art_bible(
        project_root,
        style=args.style,
        camera=args.camera,
        primary_color=args.primary_color,
        accent_color=args.accent_color,
        secondary_color=args.secondary_color,
        default_workflow=args.workflow,
        reference_notes=args.notes,
        overwrite=args.overwrite,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Art Bible criada em: {res['path']} (estilo: `{res['style']}`, fluxo padrão: `{res['default_workflow']}`)")
    print(f"Pastas preparadas: {res['references_dir']} | {res['previews_dir']} | {res['reports_dir']}")
    return EXIT_OK


def _handle_blender_preview(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = generate_turnaround_preview(
        project_root,
        args.slug,
        blend_path=args.blend,
        resolution=args.resolution,
        run_now=not args.no_run,
        timeout_s=args.timeout,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Turnaround 4 ângulos para `{res['slug']}` — script: {res['preview_script_path']}")
    print(f"Previews gerados ({len(res['existing_previews'])}/{len(res['expected_previews'])}): {', '.join(res['existing_previews'] or res['expected_previews'])}")
    print(f"Orientação: {res['guidance_ptbr']}")
    return EXIT_OK


def _handle_blender_qa(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = inspect_asset_qa(
        project_root,
        args.slug,
        blend_path=args.blend,
        poly_budget=args.poly_budget,
        preset=args.preset,
        run_blender=args.run_blender,
        timeout_s=args.timeout,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK if res["passed"] else EXIT_USER_ERROR

    m = res["metrics"]
    verdict = "PASS" if res["passed"] else "FAIL"
    print(
        f"QA Técnico 3D `{res['slug']}`: {verdict} (score {res['score']}/100) — "
        f"{m['triangle_count']}/{res['poly_budget']} tris | UV: {'OK' if m['has_uv_map'] else 'AUSENTE'} | Pivô Z=0: {'OK' if m['pivot_at_ground_z0'] else 'FORA'}"
    )
    for issue in res["issues"]:
        print(f"  [ERRO] {issue['code']}: {issue['message']} -> {issue['fix']}")
    for warn in res["warnings"]:
        print(f"  [AVISO] {warn['code']}: {warn['message']} -> {warn['fix']}")
    return EXIT_OK if res["passed"] else EXIT_USER_ERROR


def _handle_blender_install_bridge(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = install_blender_bridge(project_root, force=args.force)
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Ponte Blender pronta em: {res['bridge_path']}")
    print(f"Filas MCP: {res['inbox_dir']} -> {res['outbox_dir']}")
    return EXIT_OK


def _handle_blender_create_script(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = generate_blender_model_script(
        project_root,
        args.slug,
        title=args.title,
        preset=args.preset,
        style=args.style,
        workflow_mode=args.mode,
        export_format=args.export_format,
        primary_color=args.primary_color,
        accent_color=args.accent_color,
        secondary_color=args.secondary_color,
        scale=args.scale,
        target_height=args.target_height,
        poly_budget=args.poly_budget,
        source_mesh=args.source_mesh,
        reference_front=args.reference_front,
        reference_side=args.reference_side,
        with_lods=args.with_lods,
        with_collider=args.with_collider,
        render_turnaround=not args.no_turnaround,
        notes=args.notes,
        overwrite=args.overwrite,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(
        f"Script Blender gerado: {res['script_path']} "
        f"(modo: {res['workflow_mode']}, preset: {res['preset']}, formato: {res['export_format']}, budget: <= {res['poly_budget']} tris)"
    )
    print(f"Asset documentado em: {res['doc_path']}")
    print(f"Saídas previstas: {res['blend_path']} -> {res['export_path']} -> {res['target_import_dir']}/")
    print(f"QA & Turnaround: {res['qa_report_path']} | {len(res['preview_paths'])} vista(s) em assets/blender/previews/")
    print(f"Próximo passo: gameforge blender run-script {res['script_path']}")
    return EXIT_OK


def _handle_blender_run_script(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = run_blender_script(project_root, args.script_path, timeout_s=args.timeout)
    if args.json:
        _print_json(res)
        return EXIT_OK if res["success"] else EXIT_USER_ERROR

    print(f"Blender executado ({res['executable']}) em `{res['script_path']}` (código {res['returncode']})")
    if res["stdout"].strip():
        print(res["stdout"].strip())
    if res["stderr"].strip():
        print(res["stderr"].strip())
    return EXIT_OK if res["success"] else EXIT_USER_ERROR


def _handle_blender_import(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    res = import_asset_to_engine(
        project_root,
        args.slug,
        source_path=args.source,
        export_format=args.format,
        engine=args.engine,
    )
    if args.json:
        _print_json(res)
        return EXIT_OK

    print(f"Asset `{res['slug']}` importado para `{res['imported_path']}` (engine: {res['engine']})")
    print(f"Documentação atualizada em: {res['doc_path']} (e docs/GAME_INDEX.md sincronizado)")
    if res["unity_refresh_command_id"]:
        print(f"Comando `refresh_assets` enfileirado para Unity Editor: {res['unity_refresh_command_id']}")
    return EXIT_OK


def _handle_blender_next(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    plan = get_asset_orchestration_plan(project_root)
    if args.json:
        _print_json(plan)
        return EXIT_OK

    print(f"Orquestração Blender & Assets — Estágio: {plan['stage']} (engine: {plan['selected_engine']})")
    print(f"Pergunta para o criador: {plan['question_for_user_ptbr']}")
    print(f"Comando recomendado: {plan['recommended_command']}")
    for idx, step in enumerate(plan["next_steps"], start=1):
        print(f"  {idx}. {step}")
    return EXIT_OK


def _handle_wizard(args: argparse.Namespace) -> int:
    project_root = _resolve_project_dir(args.project_dir)
    return run_wizard(project_root)


class FriendlyArgumentParser(argparse.ArgumentParser):
    """Parser que evita saída abrupta sem contexto amigável em português."""

    def error(self, message: str) -> None:  # noqa: D401
        raise GameForgeError(
            f"Comando ou argumento inválido: {message}",
            suggestion="Execute `gameforge --help` para ver os comandos disponíveis.",
            exit_code=EXIT_USER_ERROR,
        )


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--project-dir",
        default=".",
        help="Diretório raiz do projeto de jogo (padrão: diretório atual).",
    )
    common.add_argument(
        "--json",
        action="store_true",
        help="Emite a saída estruturada em JSON válido.",
    )

    parser = FriendlyArgumentParser(
        prog="gameforge",
        description="GameForge — Orquestrador passo a passo de desenvolvimento de jogos.",
    )
    parser.add_argument("--version", action="version", version=f"gameforge {__version__}")

    subparsers = parser.add_subparsers(dest="command")

    p_init = subparsers.add_parser("init", parents=[common], help="Inicializa um novo projeto GameForge.")
    p_init.add_argument("name", help="Nome do projeto de jogo.")
    p_init.set_defaults(func=_handle_init)

    p_status = subparsers.add_parser("status", parents=[common], help="Exibe o progresso atual e o próximo passo.")
    p_status.set_defaults(func=_handle_status)

    p_resume = subparsers.add_parser(
        "resume", parents=[common], help="Retomada instantânea: mostra docs/GAME_INDEX.md, foco ativo e pendências."
    )
    p_resume.set_defaults(func=_handle_resume)

    p_context = subparsers.add_parser(
        "context", parents=[common], help="Lista o manifesto mínimo de arquivos .md para a sessão atual."
    )
    p_context.set_defaults(func=_handle_context)

    p_cp = subparsers.add_parser("checkpoint", parents=[common], help="Salva ou lista checkpoints do projeto.")
    cp_sub = p_cp.add_subparsers(dest="checkpoint_command")

    p_cp_save = cp_sub.add_parser("save", parents=[common], help="Grava um novo checkpoint atômico.")
    p_cp_save.add_argument("--summary", required=True, help="Resumo curto do progresso salvo.")
    p_cp_save.add_argument("--phase", choices=VALID_PHASES, default=None, help="Atualiza a fase atual.")
    p_cp_save.add_argument("--status", choices=VALID_PHASE_STATUSES, default=None, help="Atualiza o status da fase.")
    p_cp_save.add_argument("--feature", default=None, help="Define a feature ativa (ou 'none' para limpar).")
    p_cp_save.add_argument("--engine", default=None, help="Registra a engine escolhida.")
    p_cp_save.add_argument(
        "--artifact",
        action="append",
        default=[],
        help="Registra artefato no formato nome=caminho/relativo.md (pode repetir).",
    )
    p_cp_save.set_defaults(func=_handle_checkpoint_save)

    p_cp_list = cp_sub.add_parser("list", parents=[common], help="Lista checkpoints e backups disponíveis.")
    p_cp_list.set_defaults(func=_handle_checkpoint_list)

    p_rollback = subparsers.add_parser(
        "rollback", parents=[common], help="Restaura o estado do projeto para um checkpoint anterior."
    )
    p_rollback.add_argument("checkpoint_id", help="Identificador do checkpoint (ex.: cp-20261217-223000-001).")
    p_rollback.set_defaults(func=_handle_rollback)

    p_tpl = subparsers.add_parser("template", parents=[common], help="Lista ou instancia templates oficiais em .md.")
    tpl_sub = p_tpl.add_subparsers(dest="template_command")

    p_tpl_list = tpl_sub.add_parser("list", parents=[common], help="Lista todos os templates das 7 fases.")
    p_tpl_list.set_defaults(func=_handle_template_list)

    p_tpl_init = tpl_sub.add_parser("init", parents=[common], help="Instancia um template oficial no projeto.")
    p_tpl_init.add_argument("type", help="Tipo do template (ex.: game-brief, gdd, qa-report, feature-spec).")
    p_tpl_init.add_argument("--feature", default=None, help="Slug kebab-case (obrigatório para feature-spec).")
    p_tpl_init.add_argument("--overwrite", action="store_true", help="Permite sobrescrever arquivo já existente.")
    p_tpl_init.set_defaults(func=_handle_template_init)

    p_validate = subparsers.add_parser(
        "validate", parents=[common], help="Valida estrutura, completude e score de artefatos .md."
    )
    p_validate.add_argument("path", nargs="?", default=None, help="Caminho relativo do artefato .md.")
    p_validate.add_argument("--type", default=None, help="Tipo do artefato (ex.: game-brief, gdd, qa-report).")
    p_validate.add_argument("--all", action="store_true", help="Valida todos os artefatos registrados no projeto.")
    p_validate.set_defaults(func=_handle_validate)

    p_digest = subparsers.add_parser("digest", parents=[common], help="Gerencia o resumo compacto de contexto.")
    digest_sub = p_digest.add_subparsers(dest="digest_command")

    p_digest_build = digest_sub.add_parser(
        "build", parents=[common], help="Gera docs/game/context-digest.md respeitando o teto de linhas."
    )
    p_digest_build.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_MAX_LINES,
        help=f"Teto máximo de linhas (padrão: {DEFAULT_MAX_LINES}).",
    )
    p_digest_build.set_defaults(func=_handle_digest_build)

    p_agents = subparsers.add_parser("agents", parents=[common], help="Consulta os 21 agentes de estúdio (2D e 3D) em 3 Tiers.")
    agents_sub = p_agents.add_subparsers(dest="agents_command")

    p_agents_list = agents_sub.add_parser("list", parents=[common], help="Lista agentes por Tier.")
    p_agents_list.add_argument("--tier", type=int, choices=[1, 2, 3], default=None, help="Filtra por Tier (1, 2 ou 3).")
    p_agents_list.set_defaults(func=_handle_agents_list)

    p_agents_phase = agents_sub.add_parser("for-phase", parents=[common], help="Lista os agentes de uma fase específica.")
    p_agents_phase.add_argument("phase", help="Nome da fase (ideation, design, prototype, art_audio, implementation, qa, release).")
    p_agents_phase.set_defaults(func=_handle_agents_for_phase)

    p_agents_help = agents_sub.add_parser("help", parents=[common], help="Explica em português simples o papel de cada agente.")
    p_agents_help.add_argument("--phase", default=None, help="Filtra a explicação por fase.")
    p_agents_help.set_defaults(func=_handle_agents_help)

    target_hint = ", ".join([*TARGET_SKILL_DIRS.keys(), "all", "custom"])
    p_install = subparsers.add_parser(
        "install-skills", parents=[common], help="Instala os Agent Skills do GameForge na plataforma de IA escolhida."
    )
    p_install.add_argument("--target", required=True, help=f"Plataforma alvo ({target_hint}).")
    p_install.add_argument("--dest", default=None, help="Pasta destino (obrigatória quando `--target custom`).")
    p_install.add_argument("--force", action="store_true", help="Sobrescreve arquivos modificados manualmente.")
    p_install.set_defaults(func=_handle_install_skills)

    p_uninstall = subparsers.add_parser(
        "uninstall-skills", parents=[common], help="Remove apenas os Agent Skills instalados pelo GameForge."
    )
    p_uninstall.set_defaults(func=_handle_uninstall_skills)

    p_env = subparsers.add_parser("env", parents=[common], help="Inspeciona e verifica o ambiente local para engines 2D.")
    env_sub = p_env.add_subparsers(dest="env_command")

    p_env_check = env_sub.add_parser("check", parents=[common], help="Detecta SO e ferramentas instaladas no PATH.")
    p_env_check.set_defaults(func=_handle_env_check)

    p_env_verify = env_sub.add_parser("verify", parents=[common], help="Valida se o runtime da engine escolhida está pronto.")
    p_env_verify.set_defaults(func=_handle_env_verify)

    p_engine = subparsers.add_parser("engine", parents=[common], help="Gerencia escolha agnóstica de engine 2D.")
    eng_sub = p_engine.add_subparsers(dest="engine_command")

    p_eng_profiles = eng_sub.add_parser("profiles", parents=[common], help="Lista perfis 2D de referência e modo custom.")
    p_eng_profiles.set_defaults(func=_handle_engine_profiles)

    p_eng_rec = eng_sub.add_parser("recommend", parents=[common], help="Recomenda a melhor engine 2D para o seu PC.")
    p_eng_rec.add_argument("--genre", default=None, help="Gênero 2D desejado (ex.: plataforma, rpg, puzzle).")
    p_eng_rec.set_defaults(func=_handle_engine_recommend)

    p_eng_sel = eng_sub.add_parser("select", parents=[common], help="Registra a engine escolhida e gera docs/game/tech-stack.md.")
    p_eng_sel.add_argument("profile", help="ID do perfil (web-html5, pygame, godot4-2d, gamemaker, unity, unreal-5.9 ou custom).")
    p_eng_sel.add_argument("--rationale", default=None, help="Justificativa da escolha em português simples.")
    p_eng_sel.add_argument("--setup-cmd", default=None, help="Sobrescreve comando de setup.")
    p_eng_sel.add_argument("--verify-cmd", default=None, help="Sobrescreve comando de verificação.")
    p_eng_sel.add_argument("--run-cmd", default=None, help="Sobrescreve comando de execução do jogo.")
    p_eng_sel.add_argument("--test-cmd", default=None, help="Sobrescreve comando de testes.")
    p_eng_sel.add_argument("--build-cmd", default=None, help="Sobrescreve comando de build final.")
    p_eng_sel.set_defaults(func=_handle_engine_select)

    for action_name, help_msg in (
        ("run", "Executa o protótipo ou jogo usando a engine selecionada."),
        ("test", "Executa a suíte de testes do jogo usando a engine selecionada."),
        ("build", "Gera a build final do jogo usando a engine selecionada."),
    ):
        p_act = subparsers.add_parser(action_name, parents=[common], help=help_msg)
        p_act.set_defaults(func=_make_engine_wrapper_handler(action_name))

    p_pipe = subparsers.add_parser("pipeline", parents=[common], help="Visualiza o pipeline oficial das 7 fases.")
    pipe_sub = p_pipe.add_subparsers(dest="pipeline_command")
    p_pipe_show = pipe_sub.add_parser("show", parents=[common], help="Exibe as 7 fases, comandos, agentes e status.")
    p_pipe_show.set_defaults(func=_handle_pipeline_show)

    p_phase = subparsers.add_parser("phase", parents=[common], help="Controla gates, guia inicial e reabertura de fases.")
    phase_sub = p_phase.add_subparsers(dest="phase_command")

    p_can = phase_sub.add_parser("can-enter", parents=[common], help="Verifica se todos os pré-requisitos de uma fase foram cumpridos.")
    p_can.add_argument("phase", help="Nome da fase alvo (ideation, design, prototype, art_audio, implementation, qa, release).")
    p_can.set_defaults(func=_handle_phase_can_enter)

    p_sg = phase_sub.add_parser("start-guide", parents=[common], help="Retorna o roteiro de perguntas da Fase 1 conforme a clareza da ideia.")
    p_sg.add_argument("--clarity", required=True, choices=["vague", "partial", "clear"], help="Nível de clareza da ideia.")
    p_sg.set_defaults(func=_handle_phase_start_guide)

    p_reopen = phase_sub.add_parser("reopen", parents=[common], help="Reabre explicitamente uma fase anterior com registro de motivo.")
    p_reopen.add_argument("phase", help="Fase a reabrir.")
    p_reopen.add_argument("--reason", required=True, help="Motivo da reabertura.")
    p_reopen.set_defaults(func=_handle_phase_reopen)

    p_feat = subparsers.add_parser("feature", parents=[common], help="Gerencia a fila de features (uma por vez) na Fase 5.")
    feat_sub = p_feat.add_subparsers(dest="feature_command")

    p_f_add = feat_sub.add_parser("add", parents=[common], help="Cadastra uma nova feature no backlog.")
    p_f_add.add_argument("slug", help="Identificador kebab-case (ex.: movimento-jogador).")
    p_f_add.add_argument("--title", required=True, help="Título curto da feature.")
    p_f_add.add_argument("--depends-on", default=None, help="IDs dependentes separados por vírgula (ex.: F-01).")
    p_f_add.set_defaults(func=_handle_feature_add)

    p_f_list = feat_sub.add_parser("list", parents=[common], help="Lista todas as features cadastradas na fila.")
    p_f_list.set_defaults(func=_handle_feature_list)

    p_f_start = feat_sub.add_parser("start", parents=[common], help="Inicia ou retoma uma feature (máximo 1 ativa por vez).")
    p_f_start.add_argument("slug", help="Slug da feature a iniciar.")
    p_f_start.set_defaults(func=_handle_feature_start)

    p_f_pause = feat_sub.add_parser("pause", parents=[common], help="Pausa a feature ativa salvando checkpoint.")
    p_f_pause.add_argument("--summary", default="Feature pausada para próxima sessão", help="Nota do ponto de parada.")
    p_f_pause.set_defaults(func=_handle_feature_pause)

    p_f_done = feat_sub.add_parser("done", parents=[common], help="Conclui uma feature e grava checkpoint.")
    p_f_done.add_argument("slug", help="Slug da feature concluída.")
    p_f_done.add_argument("--summary", default=None, help="Resumo curto da entrega.")
    p_f_done.set_defaults(func=_handle_feature_done)

    p_next = subparsers.add_parser("next", parents=[common], help="Mostra um resumo curto e exatamente 1 próximo comando recomendado.")
    p_next.set_defaults(func=_handle_next)

    p_scaf = subparsers.add_parser(
        "scaffold",
        parents=[common],
        help=f"Gera um projeto starter jogável e testável ({', '.join(SUPPORTED_SCAFFOLD_PROFILES)}).",
    )
    p_scaf.add_argument(
        "profile",
        nargs="?",
        default=None,
        help="Perfil desejado (opcional; se omitido, usa a engine selecionada em .gameforge/state.json).",
    )
    p_scaf.add_argument("--dry-run", action="store_true", help="Mostra os arquivos planejados sem escrever em disco.")
    p_scaf.add_argument("--force", action="store_true", help="Permite sobrescrever arquivos já existentes.")
    p_scaf.set_defaults(func=_handle_scaffold)

    p_assets = subparsers.add_parser(
        "assets", parents=[common], help="Gera sprites 2D PNG e efeitos sonoros WAV procedurais sem dependências."
    )
    assets_sub = p_assets.add_subparsers(dest="assets_command")

    p_a_list = assets_sub.add_parser("list", parents=[common], help="Lista presets de sprites, paletas e efeitos sonoros.")
    p_a_list.set_defaults(func=_handle_assets_list)

    p_a_sprite = assets_sub.add_parser("sprite", parents=[common], help="Gera um sprite 2D PNG RGBA.")
    p_a_sprite.add_argument("preset", help=f"Preset de sprite ({', '.join(SPRITE_GRIDS.keys())}).")
    p_a_sprite.add_argument("--palette", default="retro", help=f"Paleta ({', '.join(PALETTES.keys())}).")
    p_a_sprite.add_argument("--scale", type=int, default=4, help="Escala pixel art 1..16 (padrão: 4 -> 64x64).")
    p_a_sprite.add_argument("--output", default=None, help="Caminho relativo de saída opcional.")
    p_a_sprite.add_argument("--force", action="store_true", help="Sobrescreve arquivo existente.")
    p_a_sprite.set_defaults(func=_handle_assets_sprite)

    p_a_sfx = assets_sub.add_parser("sfx", parents=[common], help="Gera um efeito sonoro WAV 16-bit PCM.")
    p_a_sfx.add_argument("preset", help=f"Preset de efeito ({', '.join(SFX_PRESETS.keys())}).")
    p_a_sfx.add_argument("--output", default=None, help="Caminho relativo de saída opcional.")
    p_a_sfx.add_argument("--force", action="store_true", help="Sobrescreve arquivo existente.")
    p_a_sfx.set_defaults(func=_handle_assets_sfx)

    p_a_pack = assets_sub.add_parser(
        "generate-pack", parents=[common], help="Gera todos os 6 sprites PNG + 6 efeitos WAV + manifesto."
    )
    p_a_pack.add_argument("--palette", default="retro", help=f"Paleta ({', '.join(PALETTES.keys())}).")
    p_a_pack.add_argument("--scale", type=int, default=4, help="Escala pixel art 1..16 (padrão: 4 -> 64x64).")
    p_a_pack.add_argument("--force", action="store_true", help="Sobrescreve assets existentes.")
    p_a_pack.set_defaults(func=_handle_assets_pack)

    p_hub = subparsers.add_parser(
        "hub",
        parents=[common],
        help="Gerencia o Hub Vivo de documentação (docs/GAME_INDEX.md, mecânicas, inimigos, cenários e sistemas).",
    )
    hub_sub = p_hub.add_subparsers(dest="hub_command")

    p_hub_sync = hub_sub.add_parser("sync", parents=[common], help="Reconstrói docs/GAME_INDEX.md compacto com índices.")
    p_hub_sync.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_INDEX_MAX_LINES,
        help=f"Teto máximo de linhas do índice mestre (padrão: {DEFAULT_INDEX_MAX_LINES}).",
    )
    p_hub_sync.set_defaults(func=_handle_hub_sync)

    cat_choices = list(CATEGORY_BY_ID.keys())
    p_hub_list = hub_sub.add_parser("list", parents=[common], help="Lista todos os documentos modulares e progresso real.")
    p_hub_list.add_argument("--category", choices=cat_choices, default=None, help="Filtra por categoria.")
    p_hub_list.set_defaults(func=_handle_hub_list)

    p_hub_create = hub_sub.add_parser("create", parents=[common], help="Cria um MD modular com perguntas de alinhamento.")
    p_hub_create.add_argument("category", choices=cat_choices, help="Categoria (mechanic, enemy, world, system, asset, story).")
    p_hub_create.add_argument("slug", help="Slug kebab-case (ex.: andar, inimigo-tiro, floresta-inicial, heroi-modelo).")
    p_hub_create.add_argument("--title", required=True, help="Título legível do documento.")
    p_hub_create.add_argument("--summary", default=None, help="Resumo inicial opcional.")
    p_hub_create.add_argument("--active", action="store_true", help="Define imediatamente como foco ativo de retomada.")
    p_hub_create.add_argument("--overwrite", action="store_true", help="Permite sobrescrever arquivo existente.")
    p_hub_create.set_defaults(func=_handle_hub_create)

    p_hub_upd = hub_sub.add_parser(
        "update", parents=[common], help="Atualiza o que está certo, o que foi feito e o que falta em um MD modular."
    )
    p_hub_upd.add_argument("category", choices=cat_choices, help="Categoria (mechanic, enemy, world, system, asset, story).")
    p_hub_upd.add_argument("slug", help="Slug do documento.")
    p_hub_upd.add_argument("--status", choices=VALID_DOC_STATUSES, default=None, help="Atualiza status.")
    p_hub_upd.add_argument("--approved", action="append", default=[], help="Item aprovado/certo (pode repetir).")
    p_hub_upd.add_argument("--done", action="append", default=[], help="Item concluído (pode repetir).")
    p_hub_upd.add_argument("--todo", action="append", default=[], help="Item que ainda falta fazer (pode repetir).")
    p_hub_upd.add_argument("--note", default=None, help="Nota datada para o histórico do documento.")
    p_hub_upd.add_argument("--active", action="store_true", help="Define como foco ativo de retomada.")
    p_hub_upd.set_defaults(func=_handle_hub_update)

    p_hub_q = hub_sub.add_parser("questions", parents=[common], help="Exibe perguntas de alinhamento para uma categoria.")
    p_hub_q.add_argument("category", choices=cat_choices, help="Categoria desejada.")
    p_hub_q.add_argument("--title", default=None, help="Título opcional da mecânica/inimigo/cenário.")
    p_hub_q.set_defaults(func=_handle_hub_questions)

    p_story = subparsers.add_parser("story", parents=[common], help="Atualiza a história viva em docs/story/historia.md.")
    story_sub = p_story.add_subparsers(dest="story_command")
    p_story_note = story_sub.add_parser("note", parents=[common], help="Registra decisão/ideia datada na história viva.")
    p_story_note.add_argument("text", help="Texto da decisão ou ideia para registrar.")
    p_story_note.add_argument("--summary", default=None, help="Atualiza a sinopse exibida em docs/GAME_INDEX.md.")
    p_story_note.set_defaults(func=_handle_story_note)

    p_mcp = subparsers.add_parser(
        "mcp",
        parents=[common],
        help="Configura e executa servidores MCP (Model Context Protocol) nativos para Unity, Unreal 5.9, Godot 4, GameMaker e Blender.",
    )
    mcp_sub = p_mcp.add_subparsers(dest="mcp_command")

    p_mcp_list = mcp_sub.add_parser("list", parents=[common], help="Lista os servidores MCP suportados (unity, unreal-5.9, godot4-2d, gamemaker, blender).")
    p_mcp_list.set_defaults(func=_handle_mcp_list)

    p_mcp_init = mcp_sub.add_parser("init", parents=[common], help="Gera config MCP e pastas da bridge para a engine/ferramenta escolhida.")
    p_mcp_init.add_argument("--engine", required=True, choices=list(SUPPORTED_MCP_ENGINES), help="Engine/ferramenta MCP alvo.")
    p_mcp_init.add_argument(
        "--client",
        default="all",
        choices=list(SUPPORTED_MCP_CLIENTS),
        help="Cliente de IA alvo (antigravity, gemini-cli, claude, cursor ou all).",
    )
    p_mcp_init.add_argument(
        "--install-bridge",
        action="store_true",
        help="Instala apenas o script de ponte do Editor (Unity/Unreal/Blender) sem sobrescrever arquivos da engine.",
    )
    p_mcp_init.add_argument("--force", action="store_true", help="Sobrescreve arquivo de configuração/bridge sem mesclar.")
    p_mcp_init.set_defaults(func=_handle_mcp_init)

    p_mcp_status = mcp_sub.add_parser("status", parents=[common], help="Mostra status dos servidores MCP e bridges do projeto.")
    p_mcp_status.set_defaults(func=_handle_mcp_status)

    p_mcp_serve = mcp_sub.add_parser("serve", parents=[common], help="Executa servidor MCP JSON-RPC 2.0 sobre stdin/stdout.")
    p_mcp_serve.add_argument(
        "--engine",
        default="auto",
        choices=[*SUPPORTED_MCP_ENGINES, "auto"],
        help="Engine servida pelo MCP (unity, unreal-5.9, godot4-2d, gamemaker, blender ou auto).",
    )
    p_mcp_serve.set_defaults(func=_handle_mcp_serve)

    p_bl = subparsers.add_parser(
        "blender",
        parents=[common],
        help="Orquestra criação de modelos 3D/2D no Blender, documentação em docs/assets/ e importação para a engine.",
    )
    bl_sub = p_bl.add_subparsers(dest="blender_command")

    p_bl_cfg = bl_sub.add_parser("configure", parents=[common], help="Configura a pasta/executável do Blender e o destino de importação.")
    p_bl_cfg.add_argument("--path", default="auto", help="Pasta onde o Blender está instalado ou caminho do executável (ou 'auto').")
    p_bl_cfg.add_argument("--export-format", choices=list(SUPPORTED_EXPORT_FORMATS), default=None, help="Formato padrão (glb, fbx, obj ou png_sprite).")
    p_bl_cfg.add_argument("--import-dir", default=None, help="Pasta relativa na engine onde os assets serão importados.")
    p_bl_cfg.set_defaults(func=_handle_blender_configure)

    p_bl_st = bl_sub.add_parser("status", parents=[common], help="Verifica pasta do Blender, ponte MCP, exports e MDs em docs/assets/.")
    p_bl_st.set_defaults(func=_handle_blender_status)

    p_bl_br = bl_sub.add_parser("install-bridge", parents=[common], help="Instala assets/blender/gameforge_blender_bridge.py.")
    p_bl_br.add_argument("--force", action="store_true", help="Sobrescreve ponte existente.")
    p_bl_br.set_defaults(func=_handle_blender_install_bridge)

    p_bl_ab = bl_sub.add_parser("art-bible", parents=[common], help="Cria/atualiza docs/assets/ART_BIBLE.md com direção visual, paleta, escala e poly budgets.")
    p_bl_ab.add_argument("--style", default="stylized", help=f"Estilo visual ({', '.join(ART_STYLES)}).")
    p_bl_ab.add_argument("--camera", default="3rd-person", help="Perspectiva de câmera (ex.: 3rd-person, isometric, 1st-person, side-scroller).")
    p_bl_ab.add_argument("--workflow", choices=list(WORKFLOW_MODES), default="procedural", help="Fluxo 3D padrão (procedural, hybrid ou copilot).")
    p_bl_ab.add_argument("--primary-color", default="#4dabf7", help="Cor primária em hex.")
    p_bl_ab.add_argument("--secondary-color", default="#2b3a4a", help="Cor secundária em hex.")
    p_bl_ab.add_argument("--accent-color", default="#ffd43b", help="Cor de destaque/emissão em hex.")
    p_bl_ab.add_argument("--notes", default=None, help="Notas adicionais de referência visual.")
    p_bl_ab.add_argument("--overwrite", action="store_true", help="Sobrescreve ART_BIBLE.md existente.")
    p_bl_ab.set_defaults(func=_handle_blender_art_bible)

    p_bl_cs = bl_sub.add_parser("create-script", parents=[common], help="Gera script Blender profissional (procedural/hybrid/copilot) e atualiza docs/assets/<slug>.md.")
    p_bl_cs.add_argument("slug", help="Slug do asset (ex.: heroi-2d, espada-ferro, arvore-pinheiro).")
    p_bl_cs.add_argument("--title", default=None, help="Título descritivo do modelo.")
    p_bl_cs.add_argument("--preset", choices=list(MODEL_PRESETS), default="prop", help="Preset base de geometria.")
    p_bl_cs.add_argument("--style", default="stylized", help=f"Estilo visual ({', '.join(ART_STYLES)}).")
    p_bl_cs.add_argument("--mode", choices=list(WORKFLOW_MODES), default="procedural", help="Modo de modelagem: procedural (bmesh+PBR), hybrid (base mesh Image-to-3D + acabamento), copilot (workspace + referências).")
    p_bl_cs.add_argument("--export-format", choices=list(SUPPORTED_EXPORT_FORMATS), default=None, help="Formato de exportação.")
    p_bl_cs.add_argument("--primary-color", default="#4dabf7", help="Cor primária em hex (ex.: #4dabf7).")
    p_bl_cs.add_argument("--secondary-color", default="#2b3a4a", help="Cor secundária em hex.")
    p_bl_cs.add_argument("--accent-color", default="#ffd43b", help="Cor de destaque/emissão em hex (ex.: #ffd43b).")
    p_bl_cs.add_argument("--scale", type=float, default=1.0, help="Escala multiplicadora do modelo.")
    p_bl_cs.add_argument("--target-height", type=float, default=None, help="Altura final exata em metros (ex.: 1.80).")
    p_bl_cs.add_argument("--poly-budget", type=int, default=None, help="Teto de triângulos para QA e decimate automático.")
    p_bl_cs.add_argument("--source-mesh", default=None, help="Caminho relativo da malha base (obrigatório em `--mode hybrid`).")
    p_bl_cs.add_argument("--reference-front", default=None, help="Imagem de referência frontal (para `--mode copilot`).")
    p_bl_cs.add_argument("--reference-side", default=None, help="Imagem de referência lateral (para `--mode copilot`).")
    p_bl_cs.add_argument("--with-lods", action="store_true", help="Gera malhas LOD1 (50%%) e LOD2 (25%%).")
    p_bl_cs.add_argument("--with-collider", action="store_true", help="Gera colisor simplificado (UCX_/COL_).")
    p_bl_cs.add_argument("--no-turnaround", action="store_true", help="Não renderiza automaticamente o turnaround de 4 ângulos.")
    p_bl_cs.add_argument("--notes", default=None, help="Notas adicionais de modelagem.")
    p_bl_cs.add_argument("--overwrite", action="store_true", help="Sobrescreve script existente.")
    p_bl_cs.set_defaults(func=_handle_blender_create_script)

    p_bl_prev = bl_sub.add_parser("preview", parents=[common], help="Renderiza turnaround de 4 ângulos (front/side/back/3/4) para revisão visual.")
    p_bl_prev.add_argument("slug", help="Slug do asset no Blender.")
    p_bl_prev.add_argument("--blend", default=None, help="Caminho relativo opcional de um arquivo .blend.")
    p_bl_prev.add_argument("--resolution", type=int, default=768, help="Resolução quadrada em pixels (padrão: 768).")
    p_bl_prev.add_argument("--no-run", action="store_true", help="Gera apenas o script de preview sem executar o Blender.")
    p_bl_prev.add_argument("--timeout", type=float, default=120.0, help="Timeout em segundos.")
    p_bl_prev.set_defaults(func=_handle_blender_preview)

    p_bl_qa = bl_sub.add_parser("qa", parents=[common], help="Avalia QA técnico 3D (poly budget, UV, escala aplicada, pivô Z=0, N-gons) e atualiza o MD do asset.")
    p_bl_qa.add_argument("slug", help="Slug do asset a auditar.")
    p_bl_qa.add_argument("--blend", default=None, help="Caminho relativo opcional do .blend.")
    p_bl_qa.add_argument("--preset", choices=list(MODEL_PRESETS), default="prop", help="Preset usado para orçamento padrão de triângulos.")
    p_bl_qa.add_argument("--poly-budget", type=int, default=None, help="Teto de triângulos personalizado.")
    p_bl_qa.add_argument("--run-blender", action="store_true", help="Executa inspeção ao vivo no Blender antes de avaliar.")
    p_bl_qa.add_argument("--timeout", type=float, default=120.0, help="Timeout em segundos.")
    p_bl_qa.set_defaults(func=_handle_blender_qa)

    p_bl_run = bl_sub.add_parser("run-script", parents=[common], help="Executa um script .py no Blender configurado em modo headless.")
    p_bl_run.add_argument("script_path", help="Caminho relativo do script .py (ex.: assets/blender/scripts/heroi.py).")
    p_bl_run.add_argument("--timeout", type=float, default=120.0, help="Timeout em segundos (padrão: 120).")
    p_bl_run.set_defaults(func=_handle_blender_run_script)

    p_bl_imp = bl_sub.add_parser("import", parents=[common], help="Importa asset exportado do Blender para a engine ativa e atualiza docs/assets/.")
    p_bl_imp.add_argument("slug", help="Slug do asset exportado.")
    p_bl_imp.add_argument("--source", default=None, help="Caminho relativo explícito do arquivo exportado.")
    p_bl_imp.add_argument("--format", choices=list(SUPPORTED_EXPORT_FORMATS), default=None, help="Formato do arquivo exportado.")
    p_bl_imp.add_argument("--engine", default=None, help="Sobrescreve engine alvo para importação.")
    p_bl_imp.set_defaults(func=_handle_blender_import)

    p_bl_next = bl_sub.add_parser("next", parents=[common], help="Mostra a próxima pergunta/etapa guiada da orquestração de modelos no Blender.")
    p_bl_next.set_defaults(func=_handle_blender_next)

    p_wiz = subparsers.add_parser(
        "wizard",
        parents=[common],
        help="Abre o assistente interativo guiado com menus numerados para iniciantes.",
    )
    p_wiz.set_defaults(func=_handle_wizard)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        if not getattr(args, "func", None):
            parser.print_help()
            return EXIT_OK
        return int(args.func(args))
    except GameForgeError as exc:
        if argv and "--json" in argv:
            _print_json(
                {
                    "error": exc.message,
                    "suggestion": exc.suggestion,
                    "exit_code": exc.exit_code,
                }
            )
        else:
            sys.stderr.write(exc.format_human() + "\n")
        return exc.exit_code
    except KeyboardInterrupt:
        sys.stderr.write("Operação cancelada pelo usuário.\n")
        return EXIT_USER_ERROR
