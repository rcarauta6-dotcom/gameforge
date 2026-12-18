"""Gerador, auditor, instalador transacional SHA-256 e desinstalador de Agent Skills (T005)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gameforge import __version__
from gameforge.agents import AGENTS_CATALOG, agents_for_phase, render_agent_markdown
from gameforge.errors import (
    GameForgeIOError,
    SkillInstallConflictError,
    UnknownTargetEngineError,
)
from gameforge.io_utils import atomic_write_json, atomic_write_text, safe_resolve_relative
from gameforge.state import GAMEFORGE_DIR_NAME, utc_local_now_iso

MAX_SKILL_LINES = 250
MANIFEST_FILE_NAME = "skills-manifest.json"

TARGET_SKILL_DIRS: dict[str, str] = {
    "antigravity": ".agents/skills",
    "gemini-cli": ".gemini/skills",
    "claude-code": ".claude/skills",
    "codex": ".codex/skills",
    "opencode": ".opencode/skills",
}


@dataclass(frozen=True)
class PhaseSkillSpec:
    skill_name: str
    command: str
    phase: str
    title: str
    artifact_type: str
    artifact_path: str
    next_command: str
    description: str
    steps: tuple[str, ...]


PHASE_SKILL_SPECS: tuple[PhaseSkillSpec, ...] = (
    PhaseSkillSpec(
        skill_name="gameforge-start",
        command="/start",
        phase="ideation",
        title="Fase 1 — Ideação & Conceito",
        artifact_type="game-brief",
        artifact_path="docs/game/game-brief.md",
        next_command="/design-gdd",
        description="Conduz a Fase 1 do GameForge (Ideação & Conceito), avaliando a clareza da ideia e gerando docs/game/game-brief.md.",
        steps=(
            "Verifique o estado do projeto com `gameforge status --json` (se ainda não inicializado, oriente `gameforge init <nome>`).",
            "Pergunte o nível de clareza da ideia do usuário (vaga, parcial ou estruturada) em linguagem simples.",
            "Instancie o template oficial com `gameforge template init game-brief` e preencha junto com o usuário.",
            "Valide com `gameforge validate docs/game/game-brief.md --type game-brief` até atingir `PASS` (score >= 80).",
            "Salve o checkpoint com `gameforge checkpoint save --phase ideation --status completed --summary \"Game Brief aprovado\"`.",
        ),
    ),
    PhaseSkillSpec(
        skill_name="gameforge-design-gdd",
        command="/design-gdd",
        phase="design",
        title="Fase 2 — Design (GDD)",
        artifact_type="gdd",
        artifact_path="docs/game/gdd.md",
        next_command="/prototype",
        description="Conduz a Fase 2 do GameForge (Design), gerando e validando docs/game/gdd.md com mecânicas, sistemas, narrativa, arte e áudio.",
        steps=(
            "Carregue o contexto mínimo com `gameforge context --json` e confirme que `docs/game/game-brief.md` está aprovado.",
            "Instancie o template com `gameforge template init gdd` e construa o GDD seção por seção com o usuário.",
            "Aceite `N/A — Justificativa:` na seção de narrativa caso o usuário prefira um jogo arcade minimalista.",
            "Valide com `gameforge validate docs/game/gdd.md --type gdd` até atingir `PASS` (score >= 80) e rode `gameforge digest build`.",
            "Salve checkpoint de conclusão da Fase 2 e aguarde confirmação explícita antes de `/prototype`.",
        ),
    ),
    PhaseSkillSpec(
        skill_name="gameforge-prototype",
        command="/prototype",
        phase="prototype",
        title="Fase 3 — Prototipagem",
        artifact_type="prototype-report",
        artifact_path="docs/game/prototype-report.md",
        next_command="/art-pipeline",
        description="Conduz a Fase 3 do GameForge (Prototipagem), escolhendo a engine 2D sob demanda, verificando o ambiente e criando protótipo jogável mínimo.",
        steps=(
            "Carregue `gameforge context --json` e inspecione o ambiente local antes de recomendar a engine 2D de menor atrito.",
            "Apresente a escolha de engine ao usuário em português simples e registre a decisão com `gameforge engine select <perfil>`.",
            "Gere o projeto inicial jogável com `gameforge scaffold` (para web-html5, pygame, godot4-2d, gamemaker, unity ou unreal-5.9) e adapte o loop mínimo ao GDD.",
            "Instancie e preencha `docs/game/prototype-report.md`, valide com `gameforge validate` e confirme a diversão com o usuário.",
            "Salve checkpoint da Fase 3 e pause aguardando confirmação para `/art-pipeline`.",
        ),
    ),
    PhaseSkillSpec(
        skill_name="gameforge-art-pipeline",
        command="/art-pipeline",
        phase="art_audio",
        title="Fase 4 — Produção de Arte & Áudio",
        artifact_type="art-audio-plan",
        artifact_path="docs/game/art-audio-plan.md",
        next_command="/implement-feature",
        description="Conduz a Fase 4 do GameForge (Arte & Áudio 2D/3D), definindo Art Bible, produzindo/validando assets no Blender (turnaround 4 ângulos + QA técnico) e integrando sons.",
        steps=(
            "Carregue `gameforge context --json` e `docs/GAME_INDEX.md` para manter a direção de arte e áudio do GDD sem reler histórico longo.",
            "Instancie `gameforge template init art-audio-plan`, crie a Art Bible (`gameforge blender art-bible`) e documente cada asset em `docs/assets/<slug>.md`.",
            "Para modelos 3D ou sprites 2D renderizados de nível profissional, ative `/blender-asset`: alinhe o modo (`procedural`, `hybrid` Image-to-3D + acabamento Blender ou `copilot`), revise o turnaround de 4 ângulos com o usuário e valide `gameforge blender qa <slug>` antes de `gameforge blender import <slug>`.",
            "Se preferir placeholders rápidos 2D locais, use `gameforge assets generate-pack --palette <retro|neon|forest|dungeon>` e importe sem quebrar o protótipo.",
            "Valide `docs/game/art-audio-plan.md` com `gameforge validate`, atualize `docs/GAME_INDEX.md` e salve checkpoint antes de `/implement-feature`.",
        ),
    ),
    PhaseSkillSpec(
        skill_name="gameforge-implement-feature",
        command="/implement-feature",
        phase="implementation",
        title="Fase 5 — Implementação (Uma Feature por Vez)",
        artifact_type="feature-spec",
        artifact_path="docs/features/<slug>.md",
        next_command="/qa-run",
        description="Conduz a Fase 5 do GameForge implementando exatamente uma feature isolada por vez com checkpoints para economizar tokens.",
        steps=(
            "Consulte `gameforge context --json` (garantindo leitura de no máximo 4 arquivos `.md` essenciais).",
            "Se `docs/features/backlog.md` ainda não existir, crie com `gameforge template init backlog` e priorize features pequenas.",
            "Para a feature escolhida, crie `gameforge template init feature-spec --feature <slug>` e valide a spec antes de codar.",
            "Implemente apenas essa feature, execute os testes do jogo e valide o resultado com o usuário.",
            "Salve checkpoint com `gameforge checkpoint save --phase implementation --feature <slug> --summary \"...\"` e pause para respeitar o limite diário de tokens.",
        ),
    ),
    PhaseSkillSpec(
        skill_name="gameforge-qa-run",
        command="/qa-run",
        phase="qa",
        title="Fase 6 — QA & Testes",
        artifact_type="qa-report",
        artifact_path="docs/qa/qa-report.md",
        next_command="/polish-release",
        description="Conduz a Fase 6 do GameForge (QA & Testes), gerando plano de testes, registrando bugs e bloqueando lançamento se houver blockers abertos.",
        steps=(
            "Carregue `gameforge context --json` e crie `docs/qa/qa-report.md` com `gameforge template init qa-report` se ausente.",
            "Execute testes automatizados e percorra os critérios de aceitação, menus, save/load e casos extremos.",
            "Classifique cada bug encontrado como `blocker`, `major` ou `minor` com status `open` ou `closed`.",
            "Valide com `gameforge validate docs/qa/qa-report.md --type qa-report --json`; se `open_blockers > 0`, corrija e reteste antes de avançar.",
            "Salve checkpoint de conclusão da Fase 6 quando `release_ready == true` e pause antes de `/polish-release`.",
        ),
    ),
    PhaseSkillSpec(
        skill_name="gameforge-polish-release",
        command="/polish-release",
        phase="release",
        title="Fase 7 — Polimento & Lançamento",
        artifact_type="release-checklist",
        artifact_path="docs/game/release-checklist.md",
        next_command="Projeto Concluído",
        description="Conduz a Fase 7 do GameForge (Polimento & Lançamento), validando build final, telas essenciais, pacote de loja e pós-lançamento.",
        steps=(
            "Confirme que `docs/qa/qa-report.md` está aprovado com zero bugs `blocker` em aberto.",
            "Crie `docs/game/release-checklist.md` com `gameforge template init release-checklist` e revise build, menus, game feel e pacote de loja (capa, screenshots, descrição).",
            "Marque cada item `[x]` somente após verificação real com o usuário.",
            "Valide com `gameforge validate docs/game/release-checklist.md --type release-checklist` até `unchecked_items == 0`.",
            "Salve o checkpoint final com `gameforge checkpoint save --phase release --status completed --summary \"Build final e lançamento prontos\"`.",
        ),
    ),
)


def _render_orchestrator_skill() -> str:
    return f"""---
name: gameforge
description: "Orquestrador principal do GameForge: detecta o estado do projeto em .gameforge/state.json e docs/GAME_INDEX.md e guia o usuário passo a passo sem perder contexto."
metadata:
  framework: gameforge
  version: "{__version__}"
  role: orchestrator
---

# GameForge — Orquestrador de Desenvolvimento de Jogos

Você é o orquestrador do **GameForge**, projetado para guiar criadores do conceito até um jogo publicável (2D ou 3D — Web/HTML5, Pygame, Godot 4, GameMaker, Unity, Unreal Engine 5.9 ou Custom), economizando tokens e preservando toda a memória do projeto em arquivos `.md` vivos.

## Retomada instantânea (sempre ao abrir nova sessão)
1. Execute `gameforge resume --json` e leia **primeiro** `docs/GAME_INDEX.md` (índice mestre compacto `<= 120` linhas) e **apenas** o `.md` modular ativo apontado nele.
2. Execute `gameforge context --json` quando precisar dos artefatos da fase atual do pipeline.
3. Consulte os agentes da fase ativa com `gameforge agents for-phase <fase> --json` e leia apenas `agents/<id>.md` correspondentes.

## Hub Vivo de Documentação Anti-Amnésia (`/game-doc`) & Blender (`/blender-asset`)
- **Índice Mestre:** `docs/GAME_INDEX.md` — sempre pequeno (`<= 120` linhas), atualizado via `gameforge hub sync`.
- **História & Ideias:** `docs/story/historia.md` — atualize com `gameforge story note "<decisão>"` sempre que novas ideias surgirem.
- **MDs Modulares:** crie documentos separados para cada mecânica (`docs/mechanics/`), inimigo (`docs/enemies/`), cenário (`docs/world/`), sistema (`docs/systems/`) e **asset/modelo** (`docs/assets/`) com `gameforge hub create`.
- **Pipeline Profissional Blender -> Engine (`/blender-asset`):** pergunte a pasta do Blender (`gameforge blender configure --path "<pasta>"`), crie a Art Bible (`docs/assets/ART_BIBLE.md`), escolha o modo certo (`procedural` bmesh+PBR, `hybrid` Image-to-3D + acabamento Blender ou `copilot`), revise visualmente o turnaround de 4 ângulos, passe no QA técnico (`gameforge blender qa <slug>`) e só então importe na engine (`Unity`, `Unreal 5.9`, `Godot 4`, `GameMaker`).
- **Pergunte antes de codar ou modelar:** faça as perguntas de alinhamento (`gameforge hub questions <categoria>`) sobre o que o usuário quer e como prefere fazer.
- **Documente o que está certo, feito e pendente:** atualize com `gameforge hub update <cat> <slug> --approved "..." --done "..." --todo "..."` para que o usuário possa fechar e reabrir o prompt a qualquer momento continuando exatamente de onde parou.

## Pipeline oficial das 7 fases
1. `/start` (`gameforge-start`) → `docs/game/game-brief.md`
2. `/design-gdd` (`gameforge-design-gdd`) → `docs/game/gdd.md`
3. `/prototype` (`gameforge-prototype`) → escolha de engine (incl. Unity/Unreal 5.9) + protótipo jogável
4. `/art-pipeline` (`gameforge-art-pipeline`) → assets/áudio + `docs/game/art-audio-plan.md`
5. `/implement-feature <nome>` (`gameforge-implement-feature`) → uma feature por vez
6. `/qa-run` (`gameforge-qa-run`) → `docs/qa/qa-report.md` (zero `blocker` abertos)
7. `/polish-release` (`gameforge-polish-release`) → build final + `docs/game/release-checklist.md`

## Regras inegociáveis
- **Uma etapa ou mecânica por vez:** nunca avance sem confirmação explícita do usuário.
- **Checkpoints frequentes:** salve com `gameforge checkpoint save` e mantenha `docs/GAME_INDEX.md` sempre sincronizado.
- **Linguagem acessível:** explique decisões em português claro, sem jargão desnecessário.
- **Escalonamento hierárquico:** conflitos entre especialistas/líderes sobem ao Diretor de Tier 1 correspondente (`creative-director`, `technical-director` ou `producer`).
"""


def _render_docs_hub_skill() -> str:
    return f"""---
name: gameforge-docs-hub
description: "Conduz a criação guiada e documentação viva de mecânicas, inimigos, cenários, sistemas e história mantendo docs/GAME_INDEX.md compacto para retomada instantânea."
metadata:
  framework: gameforge
  version: "{__version__}"
  command: "/game-doc"
  role: living-docs-guide
---

# Hub Vivo de Documentação & Mecânicas (`/game-doc`)

> Guia o criador passo a passo na definição e documentação de cada mecânica, inimigo, cenário ou sistema, mantendo a IA sempre alinhada mesmo após fechar e reabrir o prompt (em Unity, Unreal Engine 5.9, Godot 4, GameMaker, Pygame, Web ou qualquer engine).

## Passo a Passo Obrigatório
1. Execute `gameforge resume --json` e leia `docs/GAME_INDEX.md` para saber exatamente onde o projeto parou.
2. Pergunte ao usuário qual parte do jogo quer trabalhar agora (ex.: mecânica de andar, inimigo atirador, cenário inicial, asset/modelo no Blender, sistema de inventário ou história).
3. Se o MD ainda não existir, crie com `gameforge hub create <mechanic|enemy|world|system|asset|story> <slug> --title "<título>" --active`.
4. Faça ao usuário as **perguntas de alinhamento** retornadas (`gameforge hub questions <categoria>`) para definir o que ele precisa, como quer que funcione e qual comportamento espera na engine escolhida.
5. Registre decisões de história/visão em `docs/story/historia.md` via `gameforge story note "<texto>"`.
6. Durante e após a implementação, atualize o MD modular com `gameforge hub update <categoria> <slug> --status <in_progress|done|blocked> --approved "<o que está certo>" --done "<o que foi feito>" --todo "<o que falta>" --note "<resumo>"`.
7. Confirme que `docs/GAME_INDEX.md` permanece compacto (`<= 120` linhas) e sincronizado com `gameforge hub sync`.

## Regra de Continuidade
- Nunca escreva detalhes longos dentro de `docs/GAME_INDEX.md`: ele deve continuar sendo um mapa rápido de índices e ponto de retomada.
- Ao encerrar a sessão, deixe claro em 3 linhas o que ficou certo, o que falta e confirme que basta abrir novo chat e rodar `gameforge resume`.
"""


def _render_phase_skill(spec: PhaseSkillSpec) -> str:
    phase_agents = agents_for_phase(spec.phase)
    agents_md = "\n".join(
        f"- **{a['display_name']}** (Tier {a['tier']}): leia `../gameforge/agents/{a['id']}.md`"
        for a in phase_agents
    )
    steps_md = "\n".join(f"{idx}. {step}" for idx, step in enumerate(spec.steps, start=1))

    return f"""---
name: {spec.skill_name}
description: "{spec.description}"
metadata:
  framework: gameforge
  version: "{__version__}"
  phase: {spec.phase}
  command: "{spec.command}"
---

# {spec.title} (`{spec.command}`)

> {spec.description}

## Agentes Ativos nesta Fase
{agents_md}

## Artefato Principal
- **Tipo:** `{spec.artifact_type}`
- **Caminho padrão:** `{spec.artifact_path}`

## Passo a Passo Obrigatório
{steps_md}

## Regra de Pausa Humana
- Ao concluir e validar esta etapa, apresente um resumo curto em português simples e o caminho do artefato gerado.
- **Nunca avance automaticamente:** peça confirmação explícita do usuário antes de seguir para `{spec.next_command}`.
"""


def _render_mcp_engines_skill() -> str:
    return f"""---
name: gameforge-mcp-engines
description: "Conduz integração MCP nativa do GameForge para Unity (C#), Unreal Engine 5.9 (C++/Python), Godot 4 (GDScript), GameMaker (GML) e Blender (modelos 3D/2D), conectando tudo ao Hub Vivo docs/GAME_INDEX.md."
metadata:
  framework: gameforge
  version: "{__version__}"
  command: "/mcp-engine"
  role: mcp-engine-bridge
---

# Integração MCP para Unity, Unreal 5.9, Godot 4, GameMaker & Blender (`/mcp-engine`)

> Conecta o assistente de IA aos servidores MCP nativos do GameForge para **Unity**, **Unreal Engine 5.9**, **Godot 4**, **GameMaker** e **Blender**, mantendo scripts, modelos, objetos e comandos do editor sincronizados com `docs/GAME_INDEX.md` e os MDs modulares (`docs/assets/`, `docs/mechanics/`, etc.).

## Passo a Passo Obrigatório
1. Confirme a engine escolhida (`gameforge engine select <unity|unreal-5.9|godot4-2d|gamemaker>`).
2. Para projetos já criados no Unity Hub (ou Unreal), use `gameforge mcp init --engine <engine> --client all --install-bridge` para instalar apenas a ponte sem sobrescrever `manifest.json`/`ProjectSettings/`.
3. Para produção de modelos/gráficos no Blender, inicialize também `gameforge mcp init --engine blender --client all --install-bridge`.
4. Confira o status das bridges e do servidor com `gameforge mcp status --json`.
5. Sempre antes de gerar código ou modelos, leia `docs/GAME_INDEX.md` (via Resource `gameforge://index`), alinhe as perguntas com o criador e atualize o MD correspondente.

## Regras de Segurança
- Nunca escreva fora da raiz do projeto de jogo.
- Ao enfileirar comandos para o editor (`unity_queue_editor_command`, `unreal_queue_editor_command`, `blender_queue_editor_command`), informe o `command_id` ao usuário e atualize o MD modular com o que ficou certo e o que falta testar.
"""


def _render_blender_assets_skill() -> str:
    return f"""---
name: gameforge-blender-assets
description: "Orquestra o pipeline profissional de modelagem 3D/2D no Blender: Art Bible, modos procedural (bmesh+PBR), hybrid (Image-to-3D/base mesh -> acabamento) e copilot, revisão visual por turnaround 4 ângulos, QA técnico de malha e importação na engine."
metadata:
  framework: gameforge
  version: "{__version__}"
  command: "/blender-asset"
  role: blender-asset-orchestrator
---

# Pipeline Profissional Blender -> Turnaround & QA -> Engine (`/blender-asset`)

> Conduz a produção iterativa de modelos 3D/2D com padrão de estúdio no **Blender** e importação limpa para **Unity**, **Unreal Engine 5.9**, **Godot 4** ou **GameMaker**, respeitando exatamente o estilo que o usuário quer.

## Passo a Passo Obrigatório (Um Modelo por Vez)
1. **Contexto & Blender:** rode `gameforge resume --json` e `gameforge blender status --json` (ou `blender_inspect_workspace`). Se `needs_blender_path == true`, pergunte a pasta do Blender e rode `gameforge blender configure --path "<pasta>" --export-format <glb|fbx|png_sprite>` + `gameforge mcp init --engine blender --client all --install-bridge`.
2. **Art Bible Primeiro:** se `art_bible_present == false`, alinhe com o usuário o estilo visual (`stylized`, `low-poly`, `hand-painted`, `realistic-pbr`, `ps1-retro`, `cel-shading`), paleta, câmera e poly budget, e crie `docs/assets/ART_BIBLE.md` com `gameforge blender art-bible` (ou `blender_init_art_bible`).
3. **Escolha o Fluxo Certo com o Usuário (nunca fique em primitivas cruas):**
   - `procedural` (`--mode procedural`): ideal para **armas, props, arquitetura, cenários modulares, veículos e personagens estilizados/low-poly** — sempre escreva geometria detalhada com `bmesh` + modificadores (`Bevel`, `Mirror`, `Subdivision`, `Solidify`) + shaders PBR procedurais (`Principled BSDF`, ruído, roughness, metallic, bump, emissão) + `Smart UV Project`.
   - `hybrid` (`--mode hybrid --source-mesh <arquivo>`): ideal para **personagens orgânicos, rostos, criaturas e roupas complexas** — primeiro alinhe/aprove a referência visual (Concept Art frente/lado) com o usuário, obtenha a base mesh (Image-to-3D como Hunyuan3D/Tripo/Meshy/Trellis ou kitbash/Mixamo) e use o Blender do GameForge para acabamento profissional (escala real `1.80m`, pivô `Z=0`, limpeza de vértices, decimate no poly budget, UV, LODs, colisor e rig).
   - `copilot` (`--mode copilot --reference-front <img1> --reference-side <img2>`): ideal quando o usuário quer esculpir/ajustar na mão dentro do Blender com gaiola de proporção real, planos de referência alinhados e inspeção ao vivo via ponte MCP (`inspect_mesh_qa`, `render_turnaround`).
4. **Documente & Gere:** faça as perguntas de `gameforge hub questions asset`, crie o script com `gameforge blender create-script <slug> --preset <...> --mode <procedural|hybrid|copilot> --with-lods --with-collider` e personalize o código `bmesh`/PBR para bater exatamente com a descrição do usuário.
5. **Execute & Faça o Loop Visual (Turnaround 4 Ângulos):** rode `gameforge blender run-script assets/blender/scripts/<slug>.py` (ou `gameforge blender preview <slug>`). **Inspecione visualmente** `assets/blender/previews/<slug>_front.png`, `_side.png`, `_back.png` e `_three_quarter.png` junto com o usuário e refine o script quantas rodadas forem necessárias até a silhueta, proporção e materiais ficarem exatamente como o usuário quer.
6. **Gate de QA Técnico Obrigatório:** rode `gameforge blender qa <slug>` (ou `blender_inspect_asset_qa`). Corrija qualquer erro (`OVER_POLY_BUDGET`, `MISSING_UV`, `UNAPPLIED_SCALE`, `PIVOT_NOT_AT_Z0`) até `passed == true`.
7. **Importe & Aprovado:** só após aprovação visual + QA `PASS`, rode `gameforge blender import <slug>`, valide na engine e registre em `docs/assets/<slug>.md` com `gameforge hub update asset <slug> --status done --approved "..."`.

## Regras Inegociáveis de Qualidade
- **Nunca entregue blockout de cubo/cilindro como modelo final.** Se o usuário pedir nível profissional, use `bmesh` + modificadores + PBR no `procedural` ou recomende explicitamente o fluxo `hybrid` (Referência -> Image-to-3D -> Acabamento no Blender) para orgânicos complexos.
- **Sempre valide visualmente os 4 ângulos e rode `gameforge blender qa`** antes de importar na engine.
- Todo asset criado ou refinado precisa constar em `docs/assets/<slug>.md` e aparecer em `docs/GAME_INDEX.md` (`gameforge hub sync`).
"""


def build_skill_bundle() -> dict[str, str]:
    """Constrói em memória os 11 skills raiz (`gameforge`, `gameforge-docs-hub`, `gameforge-mcp-engines`, `gameforge-blender-assets` + 7 fases) e os 21 papéis em `gameforge/agents/*.md`."""
    bundle: dict[str, str] = {
        "gameforge/SKILL.md": _render_orchestrator_skill(),
        "gameforge-docs-hub/SKILL.md": _render_docs_hub_skill(),
        "gameforge-mcp-engines/SKILL.md": _render_mcp_engines_skill(),
        "gameforge-blender-assets/SKILL.md": _render_blender_assets_skill(),
    }
    for agent in AGENTS_CATALOG:
        bundle[agent.agent_doc_relpath] = render_agent_markdown(agent)
    for spec in PHASE_SKILL_SPECS:
        bundle[f"{spec.skill_name}/SKILL.md"] = _render_phase_skill(spec)
    return bundle


def _sha256_text(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def audit_skill_bundle(bundle: dict[str, str] | None = None) -> dict[str, Any]:
    """Valida frontmatter YAML, prefixo `gameforge`, limite <= 250 linhas e escalonamento Tier 2/3 (RF-02)."""
    files = bundle if bundle is not None else build_skill_bundle()
    issues: list[str] = []

    for rel_path, content in sorted(files.items()):
        lines = content.splitlines()
        if len(lines) > MAX_SKILL_LINES:
            issues.append(f"{rel_path}: excede {MAX_SKILL_LINES} linhas ({len(lines)}).")
        if not content.startswith("---\n") or "\n---\n" not in content[4:]:
            issues.append(f"{rel_path}: frontmatter YAML ausente ou malformado.")
            continue
        frontmatter = content.split("---\n", 2)[1]
        if not re.search(r"^name:\s*gameforge(?:-[a-z0-9-]+)?\s*$", frontmatter, re.MULTILINE):
            issues.append(f"{rel_path}: campo `name` sem prefixo `gameforge`.")
        if not re.search(r"^description:\s*.+$", frontmatter, re.MULTILINE):
            issues.append(f"{rel_path}: campo `description` ausente.")
        if not re.search(r"^metadata:\s*$", frontmatter, re.MULTILINE):
            issues.append(f"{rel_path}: bloco `metadata` ausente.")

        if rel_path.startswith("gameforge/agents/"):
            agent_id = Path(rel_path).stem
            agent = next((a for a in AGENTS_CATALOG if a.id == agent_id), None)
            if agent and agent.tier in (2, 3):
                if "Escalonamento" not in content or (agent.escalation_director or "") not in content:
                    issues.append(f"{rel_path}: regra de escalonamento para `{agent.escalation_director}` ausente.")

    return {
        "passed": len(issues) == 0,
        "total_files": len(files),
        "issues": issues,
    }


def _manifest_path(project_root: Path) -> Path:
    return project_root / GAMEFORGE_DIR_NAME / MANIFEST_FILE_NAME


def _load_manifest(project_root: Path) -> dict[str, Any] | None:
    path = _manifest_path(project_root)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _resolve_target_roots(project_root: Path, target: str, dest: str | None) -> tuple[list[str], list[Path]]:
    cleaned = target.strip().lower()
    if cleaned == "all":
        targets = list(TARGET_SKILL_DIRS.keys())
        roots = [safe_resolve_relative(project_root, TARGET_SKILL_DIRS[t]) for t in targets]
        return targets, roots
    if cleaned == "custom":
        if not dest or not dest.strip():
            raise UnknownTargetEngineError(
                "O alvo `custom` exige informar `--dest <diretório>`.",
                suggestion="Execute `gameforge install-skills --target custom --dest ./minha-pasta-skills`.",
            )
        dest_path = Path(dest)
        resolved = dest_path.resolve() if dest_path.is_absolute() else (project_root.resolve() / dest_path).resolve()
        return ["custom"], [resolved]
    if cleaned in TARGET_SKILL_DIRS:
        return [cleaned], [safe_resolve_relative(project_root, TARGET_SKILL_DIRS[cleaned])]

    valid = ", ".join([*TARGET_SKILL_DIRS.keys(), "all", "custom"])
    raise UnknownTargetEngineError(
        f"Plataforma alvo desconhecida: `{target}`.",
        suggestion=f"Use uma das plataformas suportadas: {valid}.",
    )


def install_skills(
    project_root: Path,
    *,
    target: str,
    dest: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Instala os 8 skills raiz + 19 agentes de forma transacional com detecção de conflitos SHA-256 (RF-04, EC-01..04)."""
    targets, target_roots = _resolve_target_roots(project_root, target, dest)
    bundle = build_skill_bundle()
    audit = audit_skill_bundle(bundle)
    if not audit["passed"]:
        raise GameForgeIOError(
            f"Falha na pré-validação interna do pacote de skills: {'; '.join(audit['issues'])}",
            suggestion="Reinstale o pacote GameForge ou reporte a inconsistência antes de instalar skills.",
        )

    existing_manifest = _load_manifest(project_root)
    known_hashes: dict[str, str] = {}
    if existing_manifest and isinstance(existing_manifest.get("files"), list):
        for entry in existing_manifest["files"]:
            if isinstance(entry, dict) and "path" in entry and "sha256" in entry:
                known_hashes[str(entry["path"])] = str(entry["sha256"])

    project_resolved = project_root.resolve()
    planned_writes: list[tuple[Path, str, str, str]] = []  # (abs_path, manifest_key, content, sha256)
    conflicts: list[str] = []

    for root_dir in target_roots:
        for rel_file, content in sorted(bundle.items()):
            abs_target = root_dir / rel_file
            try:
                manifest_key = abs_target.resolve().relative_to(project_resolved).as_posix()
            except ValueError:
                manifest_key = str(abs_target.resolve())

            new_hash = _sha256_text(content)
            if abs_target.exists() and not force:
                try:
                    current_content = abs_target.read_text(encoding="utf-8")
                    current_hash = _sha256_text(current_content)
                except OSError:
                    current_hash = ""
                recorded_hash = known_hashes.get(manifest_key)
                if current_hash != new_hash and (recorded_hash is None or current_hash != recorded_hash):
                    conflicts.append(manifest_key)

            planned_writes.append((abs_target, manifest_key, content, new_hash))

    if conflicts:
        listed = ", ".join(conflicts[:5])
        extra = f" (+{len(conflicts) - 5} outro(s))" if len(conflicts) > 5 else ""
        raise SkillInstallConflictError(
            f"Conflito detectado: {len(conflicts)} arquivo(s) já existe(m) com modificações locais ({listed}{extra}).",
            suggestion="Revise suas alterações ou repita o comando com `--force` para sobrescrever explicitamente.",
        )

    created_new_paths: list[Path] = []
    manifest_entries: list[dict[str, str]] = []

    try:
        for abs_target, manifest_key, content, new_hash in planned_writes:
            existed_before = abs_target.exists()
            atomic_write_text(abs_target, content)
            if not existed_before:
                created_new_paths.append(abs_target)
            manifest_entries.append({"path": manifest_key, "sha256": new_hash})
    except BaseException:
        # Rollback limpo dos arquivos recém-criados nesta transação (EC-04)
        for path in reversed(created_new_paths):
            try:
                if path.exists():
                    path.unlink()
            except OSError:
                pass
        raise

    # Mescla com entradas prévias de outros targets já instalados no manifesto
    merged_by_path: dict[str, dict[str, str]] = {}
    prev_targets: list[str] = []
    if existing_manifest:
        prev_targets = [str(t) for t in existing_manifest.get("targets", [])]
        for entry in existing_manifest.get("files", []):
            if isinstance(entry, dict) and "path" in entry:
                merged_by_path[str(entry["path"])] = {"path": str(entry["path"]), "sha256": str(entry.get("sha256", ""))}
    for entry in manifest_entries:
        merged_by_path[entry["path"]] = entry

    all_targets = sorted(set([*prev_targets, *targets]))
    now = utc_local_now_iso()
    manifest_payload = {
        "schema_version": "1.0",
        "gameforge_version": __version__,
        "installed_at": now,
        "targets": all_targets,
        "files": [merged_by_path[k] for k in sorted(merged_by_path.keys())],
    }
    atomic_write_json(_manifest_path(project_root), manifest_payload)

    return {
        "targets": targets,
        "installed_count": len(manifest_entries),
        "root_skills_count": 4 + len(PHASE_SKILL_SPECS),
        "agents_count": len(AGENTS_CATALOG),
        "manifest_path": f"{GAMEFORGE_DIR_NAME}/{MANIFEST_FILE_NAME}",
    }


def _cleanup_empty_parents(file_path: Path, stop_at: Path) -> None:
    current = file_path.parent
    stop_resolved = stop_at.resolve()
    while current.resolve() != stop_resolved and current.resolve().is_relative_to(stop_resolved):
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent


def uninstall_skills(project_root: Path) -> dict[str, Any]:
    """Remove estritamente os arquivos listados em `.gameforge/skills-manifest.json`, preservando skills de terceiros (RF-05)."""
    manifest = _load_manifest(project_root)
    if not manifest or not isinstance(manifest.get("files"), list):
        return {"removed_count": 0, "manifest_removed": False, "message": "Nenhum manifesto de skills encontrado."}

    project_resolved = project_root.resolve()
    removed_count = 0

    for entry in manifest["files"]:
        raw_path = str(entry.get("path", "")) if isinstance(entry, dict) else ""
        if not raw_path:
            continue
        candidate = Path(raw_path)
        abs_path = candidate if candidate.is_absolute() else (project_resolved / candidate)
        if abs_path.is_file():
            try:
                abs_path.unlink()
                removed_count += 1
                _cleanup_empty_parents(abs_path, project_resolved)
            except OSError as exc:
                raise GameForgeIOError(
                    f"Não foi possível remover `{raw_path}`: {exc}",
                    suggestion="Verifique permissões de escrita e execute `gameforge uninstall-skills` novamente.",
                ) from exc

    m_path = _manifest_path(project_root)
    manifest_removed = False
    if m_path.exists():
        m_path.unlink()
        manifest_removed = True

    return {
        "removed_count": removed_count,
        "manifest_removed": manifest_removed,
    }
