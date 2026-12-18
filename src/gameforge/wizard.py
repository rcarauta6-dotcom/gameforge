"""Assistente interativo guiado no terminal (`gameforge wizard`) para iniciantes (T002)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from gameforge.agents import render_agents_help
from gameforge.assets_gen import PALETTES, generate_asset_pack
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
    run_blender_script,
)
from gameforge.checkpoints import save_checkpoint
from gameforge.context import build_context_manifest
from gameforge.digest import build_context_digest
from gameforge.docs_hub import (
    append_story_note,
    build_resume_brief,
    create_hub_doc,
    list_hub_docs,
    sync_game_index,
)
from gameforge.engine_advisor import (
    check_environment,
    recommend_engines,
    run_engine_command,
    select_engine,
    verify_environment,
)
from gameforge.errors import EXIT_OK, GameForgeError, ProjectNotFoundError
from gameforge.mcp_server import get_mcp_status, init_mcp_config
from gameforge.pipeline import (
    add_feature,
    complete_feature,
    list_features,
    pause_feature,
    recommend_next_action,
    start_feature,
)
from gameforge.scaffolder import scaffold_project
from gameforge.skills_installer import install_skills
from gameforge.state import PHASE_LABELS_PTBR, PIPELINE_PHASES, init_project, load_state
from gameforge.templates import TEMPLATE_SPECS, init_template
from gameforge.validator import validate_all_artifacts

InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]

SKILL_TARGET_MENU: tuple[tuple[str, str], ...] = (
    ("antigravity", "Antigravity (.agents/skills)"),
    ("gemini-cli", "Gemini CLI (.gemini/skills)"),
    ("claude-code", "Claude Code (.claude/skills)"),
    ("codex", "Codex (.codex/skills)"),
    ("opencode", "OpenCode (.opencode/skills)"),
    ("all", "Todas as plataformas acima"),
)

ENGINE_CHOICE_MENU: tuple[tuple[str, str], ...] = (
    ("web-html5", "Web 2D (HTML5/Phaser + Desktop Electron/Tauri)"),
    ("pygame", "Python 2D (Pygame)"),
    ("godot4-2d", "Godot 4 (2D Nativo — GDScript + MCP)"),
    ("gamemaker", "GameMaker (2D — GML + MCP)"),
    ("unity", "Unity (2D / 3D — C# + MCP Bridge)"),
    ("unreal-5.9", "Unreal Engine 5.9 (2D / 3D — C++/Blueprints + MCP Bridge)"),
)


def _prompt_install_skills(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    output_fn("\nQual assistente de IA você usa? (para instalar os Agent Skills do GameForge)")
    for idx, (_, label) in enumerate(SKILL_TARGET_MENU, start=1):
        output_fn(f"  [{idx}] {label}")
    output_fn("  [0] Pular por enquanto")
    choice = input_fn("Escolha (0 a 6): ").strip()
    if choice == "0" or not choice:
        return
    if choice.isdigit() and 1 <= int(choice) <= len(SKILL_TARGET_MENU):
        target_id = SKILL_TARGET_MENU[int(choice) - 1][0]
        res = install_skills(project_root, target=target_id)
        output_fn(f"Agent Skills instalados ({res['installed_count']} arquivos) para: {', '.join(res['targets'])}.")
    else:
        output_fn("Opção inválida — instalação de skills pulada (você pode rodar na opção 7 depois).")


def _onboarding_flow(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> bool:
    output_fn("\nBem-vindo ao GameForge Wizard!")
    output_fn("Nenhum projeto encontrado nesta pasta. Vamos criar o seu primeiro jogo passo a passo.")
    name = input_fn("Digite o nome do seu jogo (ou deixe vazio para cancelar): ").strip()
    if not name:
        output_fn("Criação cancelada. Nenhum arquivo foi criado.")
        return False

    state = init_project(project_root, name)
    output_fn(f"Projeto '{state.project_name}' criado com sucesso!")
    _prompt_install_skills(project_root, input_fn, output_fn)
    return True


def _menu_next_and_context(project_root: Path, output_fn: OutputFn) -> None:
    rec = recommend_next_action(project_root)
    output_fn("\n--- Próximo Passo Recomendado ---")
    for ln in rec["summary_lines"]:
        output_fn(f"  {ln}")
    output_fn(f"  Comando sugerido: {rec['recommended_command']}")
    output_fn(f"  Motivo: {rec['reason']}")

    manifest = build_context_manifest(project_root)
    output_fn(
        f"  Contexto mínimo atual: {manifest['total_files']} arquivo(s) .md "
        f"(~{manifest['total_estimated_tokens']} tokens)"
    )


def _menu_documents(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    output_fn("\n--- Documentos, Hub Vivo e Validação ---")
    output_fn("  [1] Criar um template de documento (.md)")
    output_fn("  [2] Validar todos os documentos do projeto")
    output_fn("  [3] Gerar/atualizar resumo compacto (context-digest.md)")
    output_fn("  [4] Criar MD modular (mecânica, inimigo, cenário ou sistema)")
    output_fn("  [5] Registrar nota/ideia na história viva (docs/story/historia.md)")
    output_fn("  [6] Listar Hub Vivo e sincronizar índice mestre (docs/GAME_INDEX.md)")
    output_fn("  [7] Ver retomada instantânea (onde paramos)")
    output_fn("  [0] Voltar")
    sub = input_fn("Escolha (0 a 7): ").strip()
    if sub == "1":
        for idx, spec in enumerate(TEMPLATE_SPECS, start=1):
            output_fn(f"  [{idx}] {spec.artifact_type} ({spec.default_path})")
        pick = input_fn(f"Qual template criar (1 a {len(TEMPLATE_SPECS)})? ").strip()
        if not (pick.isdigit() and 1 <= int(pick) <= len(TEMPLATE_SPECS)):
            output_fn("Opção inválida.")
            return
        spec = TEMPLATE_SPECS[int(pick) - 1]
        slug = None
        if spec.artifact_type == "feature-spec":
            slug = input_fn("Informe o slug da feature (ex.: movimento-jogador): ").strip()
        res = init_template(project_root, spec.artifact_type, feature_slug=slug)
        output_fn(f"Template criado em: {res['path']}")
    elif sub == "2":
        summary = validate_all_artifacts(project_root)
        output_fn(
            f"Validação concluída: {summary['total_validated']} documento(s), "
            f"{summary['failed_count']} falha(s)."
        )
        for rep in summary["reports"]:
            score_part = f" | score {rep['score']}/100" if rep["score"] is not None else ""
            output_fn(f"  - [{rep['status']}] {rep['file_path']}{score_part}")
    elif sub == "3":
        res = build_context_digest(project_root)
        output_fn(f"Resumo compacto gerado em {res['path']} ({res['lines']} linhas, ~{res['estimated_tokens']} tokens).")
    elif sub == "4":
        cat = input_fn("Categoria (mechanic, enemy, world, system, asset): ").strip().lower() or "mechanic"
        slug = input_fn("Slug curto (ex.: andar, inimigo-tiro, floresta): ").strip()
        title = input_fn("Título descritivo: ").strip()
        res = create_hub_doc(project_root, cat, slug, title, set_active=True)
        output_fn(f"MD modular criado em `{res['path']}` e indexado em `{res['index_path']}`!")
        output_fn("Perguntas de alinhamento sugeridas:")
        for idx, q in enumerate(res["discovery_questions"], start=1):
            output_fn(f"  {idx}. {q}")
    elif sub == "5":
        note = input_fn("Ideia ou decisão para anotar na história: ").strip()
        res = append_story_note(project_root, note)
        output_fn(f"História atualizada em `{res['story_path']}` e índice `{res['index_path']}` sincronizado.")
    elif sub == "6":
        sync = sync_game_index(project_root)
        docs = list_hub_docs(project_root)
        output_fn(f"Índice `{sync['path']}` sincronizado ({sync['lines']} linhas, {len(docs)} doc(s) modular(es)).")
        for d in docs:
            output_fn(f"  - [{d['status'].upper()}] {d['key']}: {d['title']} ({d['path']})")
    elif sub == "7":
        brief = build_resume_brief(project_root)
        output_fn(f"Índice Mestre: {brief['index_path']}")
        output_fn(f"Orientação: {brief['guidance_ptbr']}")


def _menu_engine_and_scaffold(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    output_fn("\n--- Engine (Web / Pygame / Godot 4 / GameMaker / Unity / Unreal 5.9), Starter e MCP ---")
    output_fn("  [1] Diagnosticar PC e recomendar melhor engine")
    output_fn("  [2] Selecionar engine (Web, Pygame, Godot 4, GameMaker, Unity ou Unreal 5.9)")
    output_fn("  [3] Verificar se o ambiente está pronto (env verify)")
    output_fn("  [4] Gerar projeto starter jogável/estruturado (scaffold)")
    output_fn("  [5] Configurar servidor MCP (Unity, Unreal 5.9, Godot 4 ou GameMaker)")
    output_fn("  [6] Ver status dos servidores MCP e bridges")
    output_fn("  [0] Voltar")
    sub = input_fn("Escolha (0 a 6): ").strip()
    if sub == "1":
        env = check_environment()
        recs = recommend_engines(env)
        output_fn(f"SO detectado: {env['os_name']} | Python: {env['python_version']}")
        for idx, item in enumerate(recs, start=1):
            output_fn(f"  {idx}. {item['id']} ({item['fit_score']} pts) — {item['reason_ptbr']}")
    elif sub == "2":
        for idx, (pid, label) in enumerate(ENGINE_CHOICE_MENU, start=1):
            output_fn(f"  [{idx}] {pid} — {label}")
        pick = input_fn(f"Escolha a engine (1 a {len(ENGINE_CHOICE_MENU)}): ").strip()
        if not (pick.isdigit() and 1 <= int(pick) <= len(ENGINE_CHOICE_MENU)):
            output_fn("Opção inválida.")
            return
        profile_id = ENGINE_CHOICE_MENU[int(pick) - 1][0]
        rationale = input_fn("Justificativa curta (Enter para usar padrão): ").strip() or None
        res = select_engine(project_root, profile_id, rationale=rationale)
        output_fn(f"Engine `{res['selected_engine']}` registrada! Guia salvo em `{res['tech_stack_path']}`.")
    elif sub == "3":
        res = verify_environment(project_root)
        output_fn(f"Status do ambiente ({res['selected_engine']}): {res['status']}")
        if res["install_guide"]:
            output_fn(f"Como instalar: {res['install_guide']}")
    elif sub == "4":
        res = scaffold_project(project_root)
        output_fn(f"Starter `{res['profile']}` criado com {len(res['created_files'])} arquivo(s)!")
        for path in res["created_files"]:
            output_fn(f"  - {path}")
    elif sub == "5":
        output_fn("  [1] Unity MCP (`unity`)")
        output_fn("  [2] Unreal Engine 5.9 MCP (`unreal-5.9`)")
        output_fn("  [3] Godot 4 MCP (`godot4-2d`)")
        output_fn("  [4] GameMaker MCP (`gamemaker`)")
        output_fn("  [5] Blender MCP (`blender`)")
        mcp_pick = input_fn("Qual servidor MCP inicializar (1 a 5)? ").strip()
        eng = {"1": "unity", "2": "unreal-5.9", "3": "godot4-2d", "4": "gamemaker", "5": "blender"}.get(mcp_pick)
        if not eng:
            output_fn("Opção inválida.")
            return
        res = init_mcp_config(project_root, engine=eng, client="all", install_bridge=eng in ("unity", "unreal-5.9", "blender"))
        output_fn(f"MCP `{res['server_name']}` configurado em `{res['config_path']}` (bridge: `{res['bridge_inbox']}`).")
    elif sub == "6":
        st = get_mcp_status(project_root)
        output_fn(f"Config MCP: {st['config_path']} ({'OK' if st['config_exists'] else 'não criada'})")
        output_fn(f"Servidores configurados: {', '.join(st['configured_servers']) or 'nenhum'}")


def _menu_assets(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    palettes = list(PALETTES.keys())
    output_fn("\n--- Gerar Pacote de Arte 2D (PNG) e Áudio (WAV) ---")
    for idx, pal in enumerate(palettes, start=1):
        output_fn(f"  [{idx}] Paleta {pal}")
    output_fn("  [0] Voltar")
    pick = input_fn(f"Escolha a paleta (0 a {len(palettes)}): ").strip()
    if pick == "0" or not pick:
        return
    if not (pick.isdigit() and 1 <= int(pick) <= len(palettes)):
        output_fn("Opção inválida.")
        return
    chosen = palettes[int(pick) - 1]
    res = generate_asset_pack(project_root, palette=chosen, scale=4)
    output_fn(
        f"Pacote gerado (paleta `{chosen}`): {len(res['sprites'])} sprites PNG + "
        f"{len(res['sfx'])} efeitos WAV em `assets/`."
    )


def _menu_features_and_checkpoints(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    output_fn("\n--- Features (Fase 5) e Checkpoints ---")
    output_fn("  [1] Adicionar nova feature ao backlog")
    output_fn("  [2] Iniciar ou retomar uma feature")
    output_fn("  [3] Pausar a feature ativa (salvar para amanhã)")
    output_fn("  [4] Concluir uma feature")
    output_fn("  [5] Listar fila de features")
    output_fn("  [6] Salvar checkpoint rápido agora")
    output_fn("  [0] Voltar")
    sub = input_fn("Escolha (0 a 6): ").strip()
    if sub == "1":
        slug = input_fn("Slug da feature (ex.: pulo-duplo): ").strip()
        title = input_fn("Título curto da feature: ").strip()
        entry = add_feature(project_root, slug, title)
        output_fn(f"Feature {entry['feature_id']} `{entry['slug']}` adicionada ao backlog.")
    elif sub == "2":
        slug = input_fn("Slug da feature para iniciar: ").strip()
        entry = start_feature(project_root, slug)
        output_fn(f"Feature `{entry['slug']}` ativa! Spec em `{entry['spec_path']}`.")
    elif sub == "3":
        note = input_fn("Resumo curto de onde parou: ").strip() or "Pausado pelo wizard"
        res = pause_feature(project_root, summary=note)
        output_fn(f"Feature `{res['slug']}` pausada (checkpoint: {res['checkpoint_id']}).")
    elif sub == "4":
        slug = input_fn("Slug da feature concluída: ").strip()
        res = complete_feature(project_root, slug)
        output_fn(f"Feature `{res['slug']}` concluída (checkpoint: {res['checkpoint_id']}).")
    elif sub == "5":
        items = list_features(project_root)
        if not items:
            output_fn("Nenhuma feature cadastrada ainda.")
        for item in items:
            output_fn(f"  - [{item['status'].upper()}] {item['feature_id']} {item['slug']} — {item['title']}")
    elif sub == "6":
        summary = input_fn("Resumo do checkpoint: ").strip() or "Checkpoint salvo pelo wizard"
        cp = save_checkpoint(project_root, summary=summary)
        output_fn(f"Checkpoint salvo: {cp.checkpoint_id}")


def _menu_run_test_build(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    output_fn("\n--- Executar, Testar ou Gerar Build ---")
    output_fn("  [1] Rodar o jogo (gameforge run)")
    output_fn("  [2] Rodar testes do jogo (gameforge test)")
    output_fn("  [3] Gerar build final (gameforge build)")
    output_fn("  [0] Voltar")
    sub = input_fn("Escolha (0 a 3): ").strip()
    mapping = {"1": "run", "2": "test", "3": "build"}
    action = mapping.get(sub)
    if not action:
        return
    res = run_engine_command(project_root, action, capture=True)
    output_fn(f"Comando executado: {res['command']} (código {res['returncode']})")
    if res["stdout"].strip():
        output_fn(res["stdout"].strip())
    if res["stderr"].strip():
        output_fn(res["stderr"].strip())


def _menu_agents_and_skills(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    output_fn("\n--- Estúdio de Agentes e Agent Skills ---")
    output_fn("  [1] Conhecer os 21 agentes do estúdio 2D/3D (português simples)")
    output_fn("  [2] Instalar ou atualizar Agent Skills para sua IA")
    output_fn("  [0] Voltar")
    sub = input_fn("Escolha (0 a 2): ").strip()
    if sub == "1":
        output_fn(render_agents_help())
    elif sub == "2":
        _prompt_install_skills(project_root, input_fn, output_fn)


def _menu_blender_and_models(project_root: Path, input_fn: InputFn, output_fn: OutputFn) -> None:
    st = get_blender_status(project_root)
    output_fn("\n--- Blender MCP — Modelagem Profissional 3D/2D, Art Bible, Turnaround & QA ---")
    output_fn(
        f"  Blender: {st['executable_path'] or 'não configurado'} | Art Bible: {'OK' if st['art_bible_present'] else 'pendente'} | "
        f"Destino: {st['engine_import_dir']}"
    )
    output_fn("  [1] Informar pasta onde o Blender está instalado + ativar MCP do Blender")
    output_fn("  [2] Criar/atualizar Art Bible (estilo, paleta, escala real e poly budget)")
    output_fn("  [3] Ver próximo passo guiado da orquestração de modelos")
    output_fn("  [4] Criar novo modelo (procedural bmesh/PBR, hybrid Image-to-3D ou copilot)")
    output_fn("  [5] Executar script no Blender (gera .blend, turnaround 4 ângulos, QA e export)")
    output_fn("  [6] Renderizar turnaround 4 ângulos / Rodar QA técnico de malha")
    output_fn("  [7] Importar modelo aprovado para a engine ativa")
    output_fn("  [0] Voltar")
    sub = input_fn("Escolha (0 a 7): ").strip()
    if sub == "1":
        path_in = input_fn("Em qual pasta o Blender está instalado? (Enter para detectar no PATH): ").strip() or "auto"
        fmt_in = input_fn(f"Formato padrão ({'/'.join(SUPPORTED_EXPORT_FORMATS)}, Enter=glb): ").strip().lower() or "glb"
        res = configure_blender(project_root, blender_path=path_in, export_format=fmt_in)
        mcp_res = init_mcp_config(project_root, engine="blender", client="all", install_bridge=True)
        output_fn(res["prompt_for_user_ptbr"])
        output_fn(f"MCP Blender pronto em `{mcp_res['config_path']}` | Ponte: `{mcp_res['installed_bridge_path']}`.")
    elif sub == "2":
        style_in = input_fn(f"Estilo visual ({'/'.join(ART_STYLES)}, Enter=stylized): ").strip().lower() or "stylized"
        wf_in = input_fn(f"Fluxo padrão ({'/'.join(WORKFLOW_MODES)}, Enter=procedural): ").strip().lower() or "procedural"
        res = init_art_bible(project_root, style=style_in, default_workflow=wf_in, overwrite=True)
        output_fn(f"Art Bible salva em `{res['path']}` (estilo `{res['style']}`, fluxo `{res['default_workflow']}`).")
    elif sub == "3":
        plan = get_asset_orchestration_plan(project_root)
        output_fn(f"Estágio: {plan['stage']}")
        output_fn(f"Pergunta: {plan['question_for_user_ptbr']}")
        output_fn(f"Comando sugerido: {plan['recommended_command']}")
    elif sub == "4":
        slug = input_fn("Slug do modelo (ex.: heroi-3d, inimigo-slime, espada-ferro): ").strip()
        title = input_fn("Título descritivo do modelo: ").strip()
        preset = input_fn(f"Tipo ({'/'.join(MODEL_PRESETS)}, Enter=prop): ").strip().lower() or "prop"
        mode = input_fn(f"Modo ({'/'.join(WORKFLOW_MODES)}, Enter=procedural): ").strip().lower() or "procedural"
        src_mesh = input_fn("Caminho da base mesh (obrigatório só para hybrid, Enter para pular): ").strip() or None
        fmt = input_fn(f"Formato ({'/'.join(SUPPORTED_EXPORT_FORMATS)}, Enter=padrão): ").strip().lower() or None
        res = generate_blender_model_script(
            project_root,
            slug,
            title=title or None,
            preset=preset,
            workflow_mode=mode,
            source_mesh=src_mesh,
            export_format=fmt,
        )
        output_fn(f"MD criado em `{res['doc_path']}` e script `{res['workflow_mode']}` em `{res['script_path']}`!")
    elif sub == "5":
        script_rel = input_fn("Caminho do script (ex.: assets/blender/scripts/heroi-3d.py): ").strip()
        res = run_blender_script(project_root, script_rel)
        output_fn(f"Blender finalizado (código {res['returncode']}).")
    elif sub == "6":
        slug = input_fn("Slug do modelo para turnaround/QA: ").strip()
        prev = generate_turnaround_preview(project_root, slug, run_now=False)
        output_fn(f"Script de turnaround pronto em `{prev['preview_script_path']}`.")
        qa = inspect_asset_qa(project_root, slug, run_blender=False)
        output_fn(f"QA Técnico: {'PASS' if qa['passed'] else 'FAIL'} (score {qa['score']}/100).")
    elif sub == "7":
        slug = input_fn("Slug do modelo exportado para importar na engine: ").strip()
        res = import_asset_to_engine(project_root, slug)
        output_fn(f"Modelo importado em `{res['imported_path']}` e documentado em `{res['doc_path']}`!")


def run_wizard(
    project_root: Path,
    *,
    input_fn: InputFn = input,
    output_fn: OutputFn = print,
) -> int:
    """Executa o assistente interativo guiado no terminal de forma resiliente e testável (RF-01..RF-05)."""
    try:
        try:
            load_state(project_root)
        except ProjectNotFoundError:
            created = _onboarding_flow(project_root, input_fn, output_fn)
            if not created:
                return EXIT_OK

        while True:
            state = load_state(project_root)
            rec = recommend_next_action(project_root)
            done_count = len([p for p in state.completed_phases if p in PIPELINE_PHASES])
            phase_label = PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase)

            output_fn("\n============================================================")
            output_fn(f"  GameForge Wizard — {state.project_name} ({done_count}/{len(PIPELINE_PHASES)} fases)")
            output_fn(f"  Fase atual: {phase_label} | Engine: {state.selected_engine or 'não definida'}")
            output_fn(f"  Próximo passo sugerido: {rec['recommended_command']}")
            output_fn("============================================================")
            output_fn("  [1] Ver próximo passo e contexto mínimo (economizar tokens)")
            output_fn("  [2] Documentos do jogo (templates, validação e resumo)")
            output_fn("  [3] Engine 2D, diagnóstico do PC e protótipo starter")
            output_fn("  [4] Arte & Áudio procedural (gerar sprites PNG + sons WAV)")
            output_fn("  [5] Features (Fase 5) e Checkpoints")
            output_fn("  [6] Rodar, testar ou gerar build do jogo")
            output_fn("  [7] Conhecer os 21 agentes (2D/3D) e instalar Agent Skills")
            output_fn("  [8] Blender MCP — Configurar pasta, criar modelos e importar na engine")
            output_fn("  [0] Sair")

            choice = input_fn("Escolha uma opção (0 a 8): ").strip()
            if choice == "0":
                output_fn("Até a próxima sessão! Todo o seu progresso está salvo em `.gameforge/`.")
                return EXIT_OK

            try:
                if choice == "1":
                    _menu_next_and_context(project_root, output_fn)
                elif choice == "2":
                    _menu_documents(project_root, input_fn, output_fn)
                elif choice == "3":
                    _menu_engine_and_scaffold(project_root, input_fn, output_fn)
                elif choice == "4":
                    _menu_assets(project_root, input_fn, output_fn)
                elif choice == "5":
                    _menu_features_and_checkpoints(project_root, input_fn, output_fn)
                elif choice == "6":
                    _menu_run_test_build(project_root, input_fn, output_fn)
                elif choice == "7":
                    _menu_agents_and_skills(project_root, input_fn, output_fn)
                elif choice == "8":
                    _menu_blender_and_models(project_root, input_fn, output_fn)
                else:
                    output_fn(f"Opção inválida: `{choice}`. Digite um número de 0 a 8.")
            except GameForgeError as exc:
                output_fn(exc.format_human())
    except (EOFError, KeyboardInterrupt):
        output_fn("\nGameForge Wizard encerrado com segurança.")
        return EXIT_OK
