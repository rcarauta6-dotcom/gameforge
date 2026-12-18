"""Hub Vivo de Documentação de Jogos (anti-amnésia) e Retomada Instantânea (Feature 009)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gameforge.errors import ArtifactAlreadyExistsError, InvalidPhaseError
from gameforge.io_utils import atomic_write_text, normalize_relative_posix, safe_resolve_relative
from gameforge.state import (
    PHASE_LABELS_PTBR,
    ProjectState,
    load_state,
    recommended_next_command,
    save_state,
    utc_local_now_iso,
)

GAME_INDEX_REL_PATH = "docs/GAME_INDEX.md"
STORY_REL_PATH = "docs/story/historia.md"
DEFAULT_INDEX_MAX_LINES = 120
MIN_INDEX_MAX_LINES = 40

VALID_DOC_STATUSES: tuple[str, ...] = ("planned", "in_progress", "done", "blocked")


@dataclass(frozen=True)
class CategorySpec:
    id: str
    folder: str
    label_ptbr: str
    plural_ptbr: str
    discovery_questions: tuple[str, ...]


DOC_CATEGORIES: tuple[CategorySpec, ...] = (
    CategorySpec(
        id="mechanic",
        folder="docs/mechanics",
        label_ptbr="Mecânica",
        plural_ptbr="Mecânicas",
        discovery_questions=(
            "Qual é a ação principal do jogador nesta mecânica e como ela é acionada (teclas, botões, mouse ou gatilho)?",
            "Como essa mecânica deve se sentir na prática (velocidade, peso, tempo de resposta, feedback visual e sonoro)?",
            "Quais limites, regras ou custos existem (ex.: cooldown, stamina, colisão, munição)?",
            "Em qual engine/cena/script isso será conectado (Unity C#, Unreal 5.9 Blueprint/C++, Godot 4, GameMaker GML, Pygame, Web)?",
            "Como saberemos objetivamente que esta mecânica está certa e pronta para aprovar?",
        ),
    ),
    CategorySpec(
        id="enemy",
        folder="docs/enemies",
        label_ptbr="Inimigo / IA",
        plural_ptbr="Inimigos & IA",
        discovery_questions=(
            "Como este inimigo se comporta em patrulha, detecção e perseguição do jogador?",
            "Qual é o ataque principal dele (ex.: tiro, investida, projétil, área) e qual a cadência/dano?",
            "Quanta vida ele tem, qual ponto fraco possui e como reage ao levar dano ou morrer?",
            "Qual feedback visual/sonoro avisa o jogador antes do ataque (telegraph) para o combate ser justo?",
            "Em qual cena/nível ele aparece e quais assets/prefabs/blueprints precisa?",
        ),
    ),
    CategorySpec(
        id="world",
        folder="docs/world",
        label_ptbr="Cenário / Mundo",
        plural_ptbr="Cenários & Mundo",
        discovery_questions=(
            "Qual é o tema, clima, iluminação e atmosfera deste cenário/nível?",
            "Qual é o caminho principal do jogador, áreas secretas, obstáculos e pontos de perigo?",
            "Quais inimigos, NPCs, itens coletáveis ou gatilhos de evento existem neste cenário?",
            "Quais colisões, limites de câmera/mapa e pontos de entrada/saída (transições) são necessários?",
            "Qual é a estrutura de cena/level na engine escolhida (Scene Unity, Level Unreal 5.9, TileMap/Scene)?",
        ),
    ),
    CategorySpec(
        id="system",
        folder="docs/systems",
        label_ptbr="Sistema",
        plural_ptbr="Sistemas",
        discovery_questions=(
            "Qual responsabilidade exata este sistema resolve (ex.: HUD, inventário, save/load, áudio, física)?",
            "Quais dados ele lê, transforma ou persiste entre cenas ou sessões?",
            "Com quais mecânicas ou inimigos ele precisa trocar eventos?",
            "Quais casos de erro ou borda precisam ser tratados (ex.: save corrompido, inventário cheio)?",
            "Qual teste automatizado ou manual comprova que o sistema está funcionando?",
        ),
    ),
    CategorySpec(
        id="asset",
        folder="docs/assets",
        label_ptbr="Asset / Modelo",
        plural_ptbr="Assets & Modelos (Blender / 2D / 3D)",
        discovery_questions=(
            "Qual modelo ou asset visual vamos criar (personagem, inimigo, cenário, prop, arma, sprite) e qual estilo na Art Bible (`low-poly`, `stylized`, `hand-painted`, `realistic-pbr`, `ps1-retro`, `cel-shading`)?",
            "Qual modo de produção faz mais sentido para este asset: `procedural` (bmesh + modificadores + PBR no Blender — ótimo para armas, props, cenários e estilizado), `hybrid` (Concept Art -> Image-to-3D/base mesh -> limpeza, LOD, UV e rig no Blender — ideal para personagens orgânicos) ou `copilot` (blockout + planos de referência no Blender para o usuário esculpir/editar com guia da IA)?",
            "Quais referências visuais (frente/lado), proporções reais em metros (ex.: herói 1.80m), silhueta, paleta de cores e acabamento PBR (metálico, rugoso, emissivo, desgaste) definem exatamente o resultado que o usuário quer?",
            "Qual orçamento de triângulos (poly budget), necessidade de LODs (`LOD0/LOD1/LOD2`), colisor simplificado e rigging/animações (`idle`, `walk`, `attack`, compatível com Unity Humanoid / Unreal Mannequin / Mixamo)?",
            "Em qual formato vamos exportar do Blender (`.glb`, `.fbx`, `.obj` ou sprite 2D `.png`) e em qual pasta da engine será importado?",
            "Como vamos validar antes de aprovar: revisão visual pelo turnaround de 4 ângulos (`front/side/back/3/4`) + relatório de QA técnico (`gameforge blender qa`) + checagem de escala e iluminação dentro da engine?",
        ),
    ),
    CategorySpec(
        id="story",
        folder="docs/story",
        label_ptbr="História / Lore",
        plural_ptbr="História & Lore",
        discovery_questions=(
            "Qual é a premissa central, conflito principal e tom da história?",
            "Quem é o protagonista e quais personagens/facções conduzem a narrativa?",
            "Quais eventos-chave ou capítulos conectam os cenários do jogo?",
            "Como a história é contada ao jogador (diálogos, cutscenes, ambiente, itens)?",
        ),
    ),
)

CATEGORY_BY_ID: dict[str, CategorySpec] = {c.id: c for c in DOC_CATEGORIES}

CHECKBOX_DONE_RE = re.compile(r"^\s*[-*]\s*\[[xX]\]\s+(.+?)\s*$")
CHECKBOX_TODO_RE = re.compile(r"^\s*[-*]\s*\[\s\]\s+(.+?)\s*$")
SECTION_HEADER_RE = re.compile(r"^##\s+(.+?)\s*$")


def _sanitize_slug(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    if not slug:
        raise InvalidPhaseError(
            f"Slug inválido: `{raw}`.",
            suggestion="Use letras minúsculas, números e hífens (ex.: `andar`, `inimigo-tiro`, `floresta-inicial`).",
        )
    return slug


def _get_category(category: str) -> CategorySpec:
    cleaned = category.strip().lower()
    spec = CATEGORY_BY_ID.get(cleaned)
    if spec is None:
        valid = ", ".join(CATEGORY_BY_ID.keys())
        raise InvalidPhaseError(
            f"Categoria de documento desconhecida: `{category}`.",
            suggestion=f"Use uma categoria válida: {valid}.",
        )
    return spec


def get_discovery_questions(category: str, *, title: str | None = None) -> dict[str, Any]:
    """Retorna perguntas guiadas para alinhar com o usuário antes de implementar um módulo do jogo."""
    spec = _get_category(category)
    label = f"{spec.label_ptbr}: {title}" if title else spec.label_ptbr
    return {
        "category": spec.id,
        "label_ptbr": label,
        "folder": spec.folder,
        "questions": list(spec.discovery_questions),
    }


def _render_initial_story_md(project_name: str, timestamp: str, summary: str | None = None) -> str:
    synopsis = (
        summary.strip()
        if summary and summary.strip()
        else "Espaço vivo para registrar a história do jogo, ideias discutidas com a IA e decisões criativas."
    )
    return f"""# História & Visão Viva: {project_name}

> Documento vivo mantido pela IA sob orquestração do GameForge | Criado em {timestamp}

## 1. Sinopse & Ideia Central

{synopsis}

## 2. Mundo, Personagens e Tom

- **Protagonista:** *(a definir junto com o criador)*
- **Ambientação / Mundo:** *(a definir junto com o criador)*
- **Conflito / Objetivo Principal:** *(a definir junto com o criador)*

## 3. Decisões Criativas & O que Foi Pensado

- [{timestamp}] Projeto `{project_name}` inicializado no GameForge com Hub Vivo de Documentação.
"""


def _render_modular_doc_md(
    *,
    spec: CategorySpec,
    slug: str,
    title: str,
    project_name: str,
    engine: str | None,
    status: str,
    summary: str | None,
    timestamp: str,
) -> str:
    vision = (
        summary.strip()
        if summary and summary.strip()
        else f"Descreva com o criador o objetivo e funcionamento de `{title}` antes de implementar."
    )
    questions_lines = "\n".join(f"- [ ] {q}" for q in spec.discovery_questions)
    engine_label = engine or "ainda não definida (independente de engine)"

    return f"""# {spec.label_ptbr}: {title}

> Projeto: `{project_name}` | Slug: `{slug}` | Categoria: `{spec.id}` | Engine: `{engine_label}` | Status: `{status}` | Atualizado em {timestamp}

## 1. Visão e Objetivo

{vision}

## 2. Perguntas de Alinhamento (Descoberta Guiada)

{questions_lines}

## 3. O que Está Certo (Aprovado e Funcionando)

- *(nenhum item aprovado ainda — registre aqui tudo que foi testado e validado com o usuário)*

## 4. O que Já Foi Feito

- *(nenhuma tarefa concluída ainda — marque com `- [x]` conforme for implementando)*

## 5. O que Ainda Falta Fazer

- [ ] Alinhar requisitos e comportamento desejado com o criador
- [ ] Implementar a versão inicial na engine escolhida
- [ ] Testar e confirmar com o criador o que ficou certo

## 6. Decisões Técnicas e Notas da Engine

- **Engine atual:** {engine_label}
- **Scripts / Cenas / Blueprints relacionados:** *(registrar caminhos reais ao implementar)*

## 7. Histórico de Atualizações

- [{timestamp}] Documento `{spec.id}:{slug}` criado no Hub Vivo do GameForge.
"""


def parse_doc_progress(markdown_text: str) -> dict[str, Any]:
    """Lê de forma determinística o status e listas (aprovado, feito, falta) de um MD modular."""
    status_match = re.search(r"Status:\s*`([a-z_]+)`", markdown_text)
    status = status_match.group(1) if status_match else "planned"

    current_section = ""
    approved_items: list[str] = []
    done_items: list[str] = []
    todo_items: list[str] = []
    open_questions: list[str] = []

    for raw_line in markdown_text.splitlines():
        h_match = SECTION_HEADER_RE.match(raw_line.strip())
        if h_match:
            current_section = h_match.group(1).strip().lower()
            continue

        done_m = CHECKBOX_DONE_RE.match(raw_line)
        todo_m = CHECKBOX_TODO_RE.match(raw_line)

        if "perguntas de alinhamento" in current_section:
            if todo_m:
                open_questions.append(todo_m.group(1).strip())
            continue

        if "o que está certo" in current_section or "o que esta certo" in current_section:
            if done_m:
                approved_items.append(done_m.group(1).strip())
            elif raw_line.strip().startswith("- ") and not raw_line.strip().startswith("- *("):
                approved_items.append(raw_line.strip()[2:].strip())
            continue

        if "o que já foi feito" in current_section or "o que ja foi feito" in current_section:
            if done_m:
                done_items.append(done_m.group(1).strip())
            elif raw_line.strip().startswith("- ") and not raw_line.strip().startswith("- *("):
                done_items.append(raw_line.strip()[2:].strip())
            continue

        if "o que ainda falta" in current_section:
            if todo_m:
                todo_items.append(todo_m.group(1).strip())
            elif done_m:
                done_items.append(done_m.group(1).strip())
            continue

        # Fallback para checklists em seções customizadas
        if done_m:
            done_items.append(done_m.group(1).strip())
        elif todo_m:
            todo_items.append(todo_m.group(1).strip())

    return {
        "status": status,
        "approved_items": approved_items,
        "done_items": done_items,
        "todo_items": todo_items,
        "open_questions": open_questions,
        "approved_count": len(approved_items),
        "done_count": len(done_items),
        "todo_count": len(todo_items),
    }


def _insert_items_in_section(text: str, section_marker: str, new_lines: list[str]) -> str:
    """Insere linhas em uma seção `## ...`, substituindo placeholder `- *(...)*` se presente."""
    if not new_lines:
        return text

    lines = text.splitlines()
    start_idx: int | None = None
    end_idx = len(lines)

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("## "):
            if start_idx is not None:
                end_idx = idx
                break
            if section_marker.lower() in stripped.lower():
                start_idx = idx

    if start_idx is None:
        # Se a seção não existe, acrescenta ao final
        block = ["", f"## {section_marker}", "", *new_lines]
        return "\n".join([*lines, *block]).rstrip() + "\n"

    section_body = lines[start_idx + 1 : end_idx]
    cleaned_body = [
        ln for ln in section_body if not ln.strip().startswith("- *(")
    ]
    # Remove linhas vazias extras no fim da seção antes de anexar
    while cleaned_body and not cleaned_body[-1].strip():
        cleaned_body.pop()

    existing_stripped = {ln.strip() for ln in cleaned_body}
    to_add = [ln for ln in new_lines if ln.strip() not in existing_stripped]
    updated_section = ["", *[ln for ln in cleaned_body if ln.strip()], *to_add, ""]
    rebuilt = [*lines[: start_idx + 1], *updated_section, *lines[end_idx:]]
    return "\n".join(rebuilt).rstrip() + "\n"


def _find_hub_entry(state: ProjectState, category: str, slug: str) -> dict[str, Any] | None:
    for item in state.doc_hub:
        if item.get("category") == category and item.get("slug") == slug:
            return item
    return None


def _ensure_hub_entry_from_disk(
    project_root: Path,
    state: ProjectState,
    category: str,
    slug: str,
) -> dict[str, Any] | None:
    existing = _find_hub_entry(state, category, slug)
    if existing is not None:
        return existing

    spec = _get_category(category)
    rel_path = f"{spec.folder}/{slug}.md"
    resolved = safe_resolve_relative(project_root, rel_path)
    if not resolved.is_file():
        return None

    content = resolved.read_text(encoding="utf-8")
    first_heading = next((ln[2:].strip() for ln in content.splitlines() if ln.startswith("# ")), slug)
    title = first_heading.split(":", 1)[1].strip() if ":" in first_heading else first_heading
    progress = parse_doc_progress(content)
    entry = {
        "category": spec.id,
        "slug": slug,
        "title": title,
        "path": rel_path,
        "status": progress["status"],
        "updated_at": utc_local_now_iso(),
    }
    state.doc_hub.append(entry)
    return entry


def init_docs_hub(project_root: Path, *, summary: str | None = None) -> dict[str, Any]:
    """Cria `docs/story/historia.md` e `docs/GAME_INDEX.md` se ausentes e registra no `state.json`."""
    state = load_state(project_root)
    now = utc_local_now_iso()

    for spec in DOC_CATEGORIES:
        safe_resolve_relative(project_root, spec.folder).mkdir(parents=True, exist_ok=True)

    story_abs = safe_resolve_relative(project_root, STORY_REL_PATH)
    if not story_abs.is_file():
        atomic_write_text(story_abs, _render_initial_story_md(state.project_name, now, summary=summary))

    if summary and summary.strip():
        state.story_summary = summary.strip()

    state.artifacts["story"] = STORY_REL_PATH
    state.artifacts["game-index"] = GAME_INDEX_REL_PATH
    state.updated_at = now
    save_state(project_root, state)

    sync_res = sync_game_index(project_root)
    return {
        "index_path": GAME_INDEX_REL_PATH,
        "story_path": STORY_REL_PATH,
        "index_lines": sync_res["lines"],
    }


def create_hub_doc(
    project_root: Path,
    category: str,
    slug: str,
    title: str,
    *,
    summary: str | None = None,
    set_active: bool = False,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Cria um MD modular (mecânica, inimigo, cenário, sistema ou história) e sincroniza `docs/GAME_INDEX.md`."""
    spec = _get_category(category)
    clean_slug = _sanitize_slug(slug)
    clean_title = title.strip()
    if not clean_title:
        raise InvalidPhaseError(
            "O título do documento (`--title`) não pode ser vazio.",
            suggestion='Informe um título claro, ex.: `--title "Mecânica de Andar e Pular"`.',
        )

    state = load_state(project_root)
    rel_path = f"{spec.folder}/{clean_slug}.md"
    abs_path = safe_resolve_relative(project_root, rel_path)
    if abs_path.exists() and not overwrite:
        raise ArtifactAlreadyExistsError(
            f"O documento `{rel_path}` já existe e não foi sobrescrito.",
            suggestion=f"Atualize com `gameforge hub update {spec.id} {clean_slug} ...` ou use `--overwrite`.",
        )

    now = utc_local_now_iso()
    initial_status = "in_progress" if set_active else "planned"
    content = _render_modular_doc_md(
        spec=spec,
        slug=clean_slug,
        title=clean_title,
        project_name=state.project_name,
        engine=state.selected_engine,
        status=initial_status,
        summary=summary,
        timestamp=now,
    )
    atomic_write_text(abs_path, content)

    doc_key = f"{spec.id}:{clean_slug}"
    normalized = normalize_relative_posix(project_root, rel_path)
    existing = _find_hub_entry(state, spec.id, clean_slug)
    entry_payload = {
        "category": spec.id,
        "slug": clean_slug,
        "title": clean_title,
        "path": normalized,
        "status": initial_status,
        "updated_at": now,
    }
    if existing is not None:
        existing.update(entry_payload)
    else:
        state.doc_hub.append(entry_payload)

    state.artifacts[f"hub:{doc_key}"] = normalized
    if set_active or state.active_doc is None:
        state.active_doc = doc_key
    state.updated_at = now
    save_state(project_root, state)

    sync_res = sync_game_index(project_root)
    return {
        "key": doc_key,
        "category": spec.id,
        "slug": clean_slug,
        "title": clean_title,
        "path": normalized,
        "status": initial_status,
        "active_doc": state.active_doc,
        "discovery_questions": list(spec.discovery_questions),
        "index_path": sync_res["path"],
        "index_lines": sync_res["lines"],
    }


def update_hub_doc(
    project_root: Path,
    category: str,
    slug: str,
    *,
    status: str | None = None,
    approved_items: list[str] | None = None,
    done_items: list[str] | None = None,
    todo_items: list[str] | None = None,
    note: str | None = None,
    set_active: bool = False,
) -> dict[str, Any]:
    """Atualiza status, checklists (certo/feito/falta) e notas em um MD modular e sincroniza `docs/GAME_INDEX.md`."""
    spec = _get_category(category)
    clean_slug = _sanitize_slug(slug)

    if status is not None and status not in VALID_DOC_STATUSES:
        raise InvalidPhaseError(
            f"Status inválido: `{status}`.",
            suggestion=f"Use um status válido: {', '.join(VALID_DOC_STATUSES)}.",
        )

    state = load_state(project_root)
    entry = _ensure_hub_entry_from_disk(project_root, state, spec.id, clean_slug)
    if entry is None:
        raise InvalidPhaseError(
            f"Documento `{spec.id}:{clean_slug}` não encontrado em `{spec.folder}/{clean_slug}.md`.",
            suggestion=f'Crie antes com `gameforge hub create {spec.id} {clean_slug} --title "<título>"`.',
        )

    abs_path = safe_resolve_relative(project_root, entry["path"])
    if not abs_path.is_file():
        raise InvalidPhaseError(
            f"Arquivo registrado `{entry['path']}` não encontrado no disco.",
            suggestion=f'Recrie com `gameforge hub create {spec.id} {clean_slug} --title "{entry["title"]}" --overwrite`.',
        )

    content = abs_path.read_text(encoding="utf-8")
    now = utc_local_now_iso()

    if status is not None:
        if re.search(r"Status:\s*`[a-z_]+`", content):
            content = re.sub(r"Status:\s*`[a-z_]+`", f"Status: `{status}`", content, count=1)
        entry["status"] = status

    if re.search(r"Atualizado em [^\n]+", content):
        content = re.sub(r"Atualizado em [^\n]+", f"Atualizado em {now}", content, count=1)

    if approved_items:
        formatted = [f"- [x] {item.strip()}" for item in approved_items if item.strip()]
        content = _insert_items_in_section(content, "3. O que Está Certo (Aprovado e Funcionando)", formatted)

    if done_items:
        formatted_done = [f"- [x] {item.strip()}" for item in done_items if item.strip()]
        content = _insert_items_in_section(content, "4. O que Já Foi Feito", formatted_done)
        # Se o item estava marcado como pendente `[ ]` na seção 5, remove duplicidade pendente
        done_lower = {item.strip().lower() for item in done_items if item.strip()}
        filtered_lines = []
        for ln in content.splitlines():
            m = CHECKBOX_TODO_RE.match(ln)
            if m and m.group(1).strip().lower() in done_lower:
                continue
            filtered_lines.append(ln)
        content = "\n".join(filtered_lines).rstrip() + "\n"

    if todo_items:
        formatted_todo = [f"- [ ] {item.strip()}" for item in todo_items if item.strip()]
        content = _insert_items_in_section(content, "5. O que Ainda Falta Fazer", formatted_todo)

    if note and note.strip():
        content = _insert_items_in_section(content, "7. Histórico de Atualizações", [f"- [{now}] {note.strip()}"])

    atomic_write_text(abs_path, content)

    progress = parse_doc_progress(content)
    doc_key = f"{spec.id}:{clean_slug}"
    entry["status"] = status or progress["status"]
    entry["updated_at"] = now

    if set_active:
        state.active_doc = doc_key
    elif status == "done" and state.active_doc == doc_key:
        state.active_doc = None

    state.updated_at = now
    save_state(project_root, state)

    sync_res = sync_game_index(project_root)
    return {
        "key": doc_key,
        "category": spec.id,
        "slug": clean_slug,
        "title": entry["title"],
        "path": entry["path"],
        "status": entry["status"],
        "active_doc": state.active_doc,
        "progress": progress,
        "index_path": sync_res["path"],
        "index_lines": sync_res["lines"],
    }


def append_story_note(
    project_root: Path,
    note: str,
    *,
    summary: str | None = None,
) -> dict[str, Any]:
    """Adiciona uma ideia/decisão datada à história viva (`docs/story/historia.md`) e atualiza `docs/GAME_INDEX.md`."""
    clean_note = note.strip()
    if not clean_note and not (summary and summary.strip()):
        raise InvalidPhaseError(
            "Informe um texto de nota ou `--summary` para atualizar a história do jogo.",
            suggestion='Exemplo: `gameforge story note "O protagonista explora ruínas antigas"`.',
        )

    state = load_state(project_root)
    now = utc_local_now_iso()
    story_abs = safe_resolve_relative(project_root, STORY_REL_PATH)
    if not story_abs.is_file():
        atomic_write_text(story_abs, _render_initial_story_md(state.project_name, now, summary=summary))

    content = story_abs.read_text(encoding="utf-8")

    if summary and summary.strip():
        clean_summary = summary.strip()
        state.story_summary = clean_summary
        # Atualiza seção 1. Sinopse & Ideia Central
        lines = content.splitlines()
        s_idx = next((i for i, ln in enumerate(lines) if ln.strip().startswith("## 1.")), None)
        if s_idx is not None:
            next_h = next((i for i in range(s_idx + 1, len(lines)) if lines[i].strip().startswith("## ")), len(lines))
            lines = [*lines[: s_idx + 1], "", clean_summary, "", *lines[next_h:]]
            content = "\n".join(lines).rstrip() + "\n"

    if clean_note:
        content = _insert_items_in_section(
            content,
            "3. Decisões Criativas & O que Foi Pensado",
            [f"- [{now}] {clean_note}"],
        )

    atomic_write_text(story_abs, content)
    state.artifacts["story"] = STORY_REL_PATH
    state.updated_at = now
    save_state(project_root, state)

    sync_res = sync_game_index(project_root)
    return {
        "story_path": STORY_REL_PATH,
        "story_summary": state.story_summary,
        "note_added": clean_note or None,
        "index_path": sync_res["path"],
        "index_lines": sync_res["lines"],
    }


def list_hub_docs(project_root: Path, *, category: str | None = None) -> list[dict[str, Any]]:
    """Lista todos os MDs modulares do Hub Vivo lendo progresso real do disco."""
    state = load_state(project_root)
    filter_cat = _get_category(category).id if category else None

    by_key: dict[str, dict[str, Any]] = {}
    for item in state.doc_hub:
        cat = str(item.get("category", ""))
        slug = str(item.get("slug", ""))
        if not cat or not slug:
            continue
        by_key[f"{cat}:{slug}"] = dict(item)

    # Também descobre arquivos .md criados manualmente pela IA nas pastas oficiais do hub
    for spec in DOC_CATEGORIES:
        folder_abs = safe_resolve_relative(project_root, spec.folder)
        if not folder_abs.is_dir():
            continue
        for md_file in sorted(folder_abs.glob("*.md")):
            if spec.id == "story" and md_file.name == "historia.md":
                continue
            if spec.id == "asset" and md_file.name.upper() == "ART_BIBLE.MD":
                continue
            slug = md_file.stem
            key = f"{spec.id}:{slug}"
            if key not in by_key:
                rel = normalize_relative_posix(project_root, f"{spec.folder}/{md_file.name}")
                by_key[key] = {
                    "category": spec.id,
                    "slug": slug,
                    "title": slug.replace("-", " ").title(),
                    "path": rel,
                    "status": "planned",
                    "updated_at": state.updated_at,
                }

    results: list[dict[str, Any]] = []
    for key in sorted(by_key.keys()):
        entry = by_key[key]
        if filter_cat and entry["category"] != filter_cat:
            continue

        rel_path = str(entry["path"])
        abs_path = safe_resolve_relative(project_root, rel_path)
        exists = abs_path.is_file()
        progress = parse_doc_progress(abs_path.read_text(encoding="utf-8")) if exists else {
            "status": entry.get("status", "planned"),
            "approved_items": [],
            "done_items": [],
            "todo_items": [],
            "open_questions": [],
            "approved_count": 0,
            "done_count": 0,
            "todo_count": 0,
        }

        results.append(
            {
                "key": key,
                "category": entry["category"],
                "slug": entry["slug"],
                "title": entry["title"],
                "path": rel_path,
                "exists": exists,
                "is_active": state.active_doc == key,
                "status": progress["status"] if exists else entry.get("status", "planned"),
                "approved_count": progress["approved_count"],
                "done_count": progress["done_count"],
                "todo_count": progress["todo_count"],
                "approved_items": progress["approved_items"],
                "done_items": progress["done_items"],
                "todo_items": progress["todo_items"],
                "open_questions": progress["open_questions"],
            }
        )

    return results


def _detect_mcp_summary(project_root: Path, state: ProjectState) -> str:
    mcp_cfg = project_root / ".gameforge" / "mcp" / "mcp-config.json"
    if mcp_cfg.is_file():
        return f"Ativo (`{state.selected_engine or 'auto'}` — `.gameforge/mcp/mcp-config.json`)"
    if state.selected_engine in ("unity", "unreal-5.9", "godot4-2d", "gamemaker"):
        return f"Disponível para `{state.selected_engine}` (ative com `gameforge mcp init --engine {state.selected_engine}`)"
    return "Opcional (suporte nativo a Unity, Unreal 5.9, Godot 4, GameMaker e Blender via `gameforge mcp init`)"


def _detect_blender_summary(project_root: Path, state: ProjectState) -> str:
    cfg = state.blender_config or {}
    exe = cfg.get("executable_path") or cfg.get("blender_dir")
    art_bible_present = (project_root / "docs" / "assets" / "ART_BIBLE.md").is_file()
    bible_tag = " | Art Bible: OK (`docs/assets/ART_BIBLE.md`)" if art_bible_present else " | Art Bible: pendente (`gameforge blender art-bible`)"
    if exe:
        fmt = cfg.get("export_format", "glb")
        imp = cfg.get("engine_import_dir", "assets/models")
        return f"Configurado (`{exe}` | formato: `{fmt}` -> `{imp}`{bible_tag})"
    return f"Não configurado (informe a pasta com `gameforge blender configure --path \"<pasta>\"`{bible_tag})"


def sync_game_index(project_root: Path, *, max_lines: int = DEFAULT_INDEX_MAX_LINES) -> dict[str, Any]:
    """Reconstrói `docs/GAME_INDEX.md` compacto (`<= max_lines` linhas) apontando para todos os MDs do jogo."""
    if max_lines < MIN_INDEX_MAX_LINES:
        raise InvalidPhaseError(
            f"`--max-lines` muito pequeno ({max_lines}); mínimo permitido é {MIN_INDEX_MAX_LINES}.",
            suggestion=f"Use `--max-lines {DEFAULT_INDEX_MAX_LINES}` ou um valor >= {MIN_INDEX_MAX_LINES}.",
        )

    state = load_state(project_root)
    docs = list_hub_docs(project_root)
    now = utc_local_now_iso()
    phase_label = PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase)
    next_cmd = recommended_next_command(state)

    active_entry = next((d for d in docs if d["is_active"]), None)
    if active_entry:
        resume_focus = f"`{active_entry['path']}` ({active_entry['title']} — `{active_entry['status']}`, {active_entry['done_count']} feito(s), {active_entry['todo_count']} pendente(s))"
    elif state.active_feature:
        resume_focus = f"Feature `{state.active_feature}` (`docs/features/{state.active_feature}.md`)"
    else:
        resume_focus = f"{phase_label} → execute `{next_cmd}` ou crie a próxima mecânica com `gameforge hub create`"

    story_synopsis = state.story_summary or "Registre a sinopse e decisões criativas em `docs/story/historia.md` (`gameforge story note`)."

    lines: list[str] = [
        f"# Índice Mestre do Jogo: {state.project_name}",
        "",
        f"> Base anti-amnésia do GameForge | Atualizado em {now} | Teto: <= {max_lines} linhas",
        "",
        "## 1. Resumo & Ponto de Retomada (Leia Primeiro)",
        f"- **Engine:** `{state.selected_engine or 'não definida'}` | **MCP:** {_detect_mcp_summary(project_root, state)}",
        f"- **Blender:** {_detect_blender_summary(project_root, state)}",
        f"- **Fase atual:** {phase_label} (`{state.phase_status}`) | **Último checkpoint:** `{state.last_checkpoint_id or 'nenhum'}`",
        f"- **Onde paramos:** {resume_focus}",
        f"- **História & Ideias:** [`docs/story/historia.md`](story/historia.md) — {story_synopsis}",
        "",
    ]

    # Índices por categoria (Mecânicas, Inimigos, Cenários, Sistemas)
    for spec in DOC_CATEGORIES:
        if spec.id == "story":
            continue
        cat_docs = [d for d in docs if d["category"] == spec.id]
        lines.append(f"## Índice de {spec.plural_ptbr} (`{spec.folder}/`)")
        if not cat_docs:
            lines.append(f"- *(nenhum documento ainda — crie com `gameforge hub create {spec.id} <slug> --title \"...\"`)*")
        else:
            for d in cat_docs:
                mark = " **[ATIVO]**" if d["is_active"] else ""
                lines.append(
                    f"- [`{d['slug']}`]({d['path'].removeprefix('docs/')}) — {d['title']} "
                    f"| `{d['status']}` | certo: {d['approved_count']} | feito: {d['done_count']} | falta: {d['todo_count']}{mark}"
                )
        lines.append("")

    # Outros documentos oficiais do pipeline GameForge
    core_docs = [
        (k, v)
        for k, v in sorted(state.artifacts.items())
        if k not in ("game-index", "story") and not k.startswith("hub:")
    ]
    if core_docs:
        lines.append("## Documentos do Pipeline GameForge")
        for key, rel in core_docs[:10]:
            link_target = rel.removeprefix("docs/") if rel.startswith("docs/") else rel
            lines.append(f"- `{key}`: [`{rel}`]({link_target})")
        lines.append("")

    lines.extend(
        [
            "## Protocolo da IA (Regra de Continuidade)",
            "1. Ao abrir nova sessão, rode `gameforge resume --json` e leia apenas este índice + o MD ativo.",
            "2. Antes de codar nova mecânica/inimigo/cenário, faça as perguntas de alinhamento ao criador.",
            "3. Sempre registre no MD específico o que está certo, o que foi feito e o que falta, e rode `gameforge hub sync`.",
        ]
    )

    if len(lines) > max_lines:
        lines = lines[: max_lines - 1]
        lines.append("*(Índice compactado no limite de linhas; rode `gameforge hub list` para ver todos os documentos.)*")

    content = "\n".join(lines).rstrip() + "\n"
    final_lines = len(content.splitlines())
    target = safe_resolve_relative(project_root, GAME_INDEX_REL_PATH)
    atomic_write_text(target, content)

    state.artifacts["game-index"] = GAME_INDEX_REL_PATH
    state.updated_at = now
    save_state(project_root, state)

    return {
        "path": GAME_INDEX_REL_PATH,
        "lines": final_lines,
        "max_lines": max_lines,
        "total_hub_docs": len(docs),
        "active_doc": state.active_doc,
    }


def refresh_game_index_if_present(project_root: Path) -> None:
    """Atualiza `docs/GAME_INDEX.md` silenciosamente quando já existir no projeto (RN-05)."""
    try:
        index_abs = safe_resolve_relative(project_root, GAME_INDEX_REL_PATH)
        if index_abs.is_file():
            sync_game_index(project_root)
    except Exception:
        # Nunca interrompe comando principal por falha secundária de refresh
        return


def build_resume_brief(project_root: Path) -> dict[str, Any]:
    """Monta briefing instantâneo de retomada ao reabrir o prompt em uma nova sessão (RF-05)."""
    state = load_state(project_root)
    index_abs = safe_resolve_relative(project_root, GAME_INDEX_REL_PATH)
    if not index_abs.is_file():
        sync_game_index(project_root)

    docs = list_hub_docs(project_root)
    active_doc = next((d for d in docs if d["is_active"]), None)
    if active_doc is None:
        active_doc = next((d for d in docs if d["status"] == "in_progress"), None)

    read_order: list[str] = [GAME_INDEX_REL_PATH]
    if active_doc:
        read_order.append(active_doc["path"])
    elif state.active_feature:
        feat_path = state.artifacts.get(f"feature:{state.active_feature}", f"docs/features/{state.active_feature}.md")
        read_order.append(feat_path)
    elif safe_resolve_relative(project_root, STORY_REL_PATH).is_file():
        read_order.append(STORY_REL_PATH)

    next_cmd = recommended_next_command(state)
    if active_doc:
        if active_doc["todo_items"]:
            next_todo = active_doc["todo_items"][0]
            guidance = (
                f"Retome `{active_doc['title']}` ({active_doc['path']}). "
                f"Próxima pendência: {next_todo}."
            )
        else:
            guidance = (
                f"Revise `{active_doc['title']}` ({active_doc['path']}) com o criador "
                f"e finalize marcando status `done` ou adicione novos itens."
            )
    else:
        guidance = (
            f"Leia `{GAME_INDEX_REL_PATH}` e pergunte ao criador qual mecânica, inimigo ou cenário construir agora "
            f"(ou siga com `{next_cmd}`)."
        )

    return {
        "project_name": state.project_name,
        "index_path": GAME_INDEX_REL_PATH,
        "story_path": STORY_REL_PATH,
        "story_summary": state.story_summary,
        "selected_engine": state.selected_engine,
        "current_phase": state.current_phase,
        "phase_label": PHASE_LABELS_PTBR.get(state.current_phase, state.current_phase),
        "phase_status": state.phase_status,
        "active_feature": state.active_feature,
        "last_checkpoint_id": state.last_checkpoint_id,
        "active_doc": active_doc,
        "hub_docs_summary": [
            {
                "key": d["key"],
                "title": d["title"],
                "path": d["path"],
                "status": d["status"],
                "approved_count": d["approved_count"],
                "done_count": d["done_count"],
                "todo_count": d["todo_count"],
            }
            for d in docs
        ],
        "recommended_read_order": read_order,
        "next_command": next_cmd,
        "guidance_ptbr": guidance,
    }
