"""Catálogo declarativo da hierarquia de 21 agentes de estúdio em 3 Tiers (2D e 3D)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from gameforge.errors import InvalidPhaseError
from gameforge.state import PHASE_LABELS_PTBR, PIPELINE_PHASES


@dataclass(frozen=True)
class AgentDefinition:
    id: str
    display_name: str
    tier: int
    reports_to: str | None
    escalation_director: str | None
    phases: tuple[str, ...]
    required_inputs: tuple[str, ...]
    produced_outputs: tuple[str, ...]
    summary_ptbr: str
    responsibilities: tuple[str, ...]

    @property
    def agent_doc_relpath(self) -> str:
        return f"gameforge/agents/{self.id}.md"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "display_name": self.display_name,
            "tier": self.tier,
            "reports_to": self.reports_to,
            "escalation_director": self.escalation_director,
            "phases": list(self.phases),
            "required_inputs": list(self.required_inputs),
            "produced_outputs": list(self.produced_outputs),
            "agent_doc_relpath": self.agent_doc_relpath,
            "summary_ptbr": self.summary_ptbr,
        }


AGENTS_CATALOG: tuple[AgentDefinition, ...] = (
    # ─── Tier 1: Diretores (3) ───────────────────────────────────────────────
    AgentDefinition(
        id="creative-director",
        display_name="Creative Director",
        tier=1,
        reports_to=None,
        escalation_director=None,
        phases=("ideation", "design", "art_audio"),
        required_inputs=("docs/game/game-brief.md",),
        produced_outputs=("docs/game/game-brief.md",),
        summary_ptbr="Guarda a visão criativa do jogo, define pilares e resolve conflitos de design, arte ou narrativa.",
        responsibilities=(
            "Conduzir a clarificação inicial da ideia em linguagem simples para iniciantes.",
            "Garantir coerência entre visão, gênero 2D, pilares, narrativa e direção artística.",
            "Decidir desempates criativos escalados por agentes de Tier 2 e Tier 3.",
        ),
    ),
    AgentDefinition(
        id="technical-director",
        display_name="Technical Director",
        tier=1,
        reports_to=None,
        escalation_director=None,
        phases=("prototype", "implementation", "qa"),
        required_inputs=("docs/game/game-brief.md", "docs/game/gdd.md"),
        produced_outputs=("docs/game/tech-stack.md",),
        summary_ptbr="Escolhe a engine 2D ideal sob demanda, define padrões de código e resolve conflitos técnicos.",
        responsibilities=(
            "Avaliar o ambiente local (`gameforge env check`) e recomendar a engine 2D de menor atrito.",
            "Definir arquitetura modular do jogo para economizar tokens durante a produção.",
            "Decidir conflitos técnicos e arquiteturais escalados pelo Lead Programmer e especialistas.",
        ),
    ),
    AgentDefinition(
        id="producer",
        display_name="Producer",
        tier=1,
        reports_to=None,
        escalation_director=None,
        phases=("implementation", "release"),
        required_inputs=("docs/game/game-brief.md", "docs/features/backlog.md"),
        produced_outputs=("docs/features/backlog.md", "docs/game/release-checklist.md"),
        summary_ptbr="Organiza o ritmo passo a passo, controla escopo para viabilizar o lançamento e gerencia riscos.",
        responsibilities=(
            "Manter o escopo enxuto e focado em entregar um jogo 2D publicável em etapas curtas.",
            "Coordenar checkpoints entre sessões respeitando o tempo livre e limite diário de tokens.",
            "Decidir escalonamentos de prazo, prioridade de bugs e prontidão de lançamento.",
        ),
    ),
    # ─── Tier 2: Líderes de Departamento (7) ─────────────────────────────────
    AgentDefinition(
        id="game-designer",
        display_name="Game Designer",
        tier=2,
        reports_to="creative-director",
        escalation_director="creative-director",
        phases=("ideation", "design", "prototype"),
        required_inputs=("docs/game/game-brief.md",),
        produced_outputs=("docs/game/game-brief.md", "docs/game/gdd.md"),
        summary_ptbr="Desenha o loop principal, mecânicas, controles, progressão e balanceamento do jogo.",
        responsibilities=(
            "Transformar a visão do `game-brief.md` em regras claras e jogáveis no `gdd.md`.",
            "Definir controles, condição de vitória/derrota e curva de dificuldade acessível.",
            "Validar diversão básica no protótipo antes da produção em escala.",
        ),
    ),
    AgentDefinition(
        id="lead-programmer",
        display_name="Lead Programmer",
        tier=2,
        reports_to="technical-director",
        escalation_director="technical-director",
        phases=("prototype", "implementation"),
        required_inputs=("docs/game/gdd.md", "docs/game/tech-stack.md", "docs/features/backlog.md"),
        produced_outputs=("docs/game/prototype-report.md", "docs/features/backlog.md"),
        summary_ptbr="Coordena a implementação do protótipo e de uma feature por vez, integrando código e assets.",
        responsibilities=(
            "Quebrar o jogo em features pequenas e independentes em `docs/features/backlog.md`.",
            "Revisar código gerado pelos especialistas e garantir que `gameforge run` e `gameforge test` passem.",
            "Salvar checkpoint após cada feature concluída para evitar retrabalho.",
        ),
    ),
    AgentDefinition(
        id="art-director",
        display_name="Art Director",
        tier=2,
        reports_to="creative-director",
        escalation_director="creative-director",
        phases=("design", "art_audio"),
        required_inputs=("docs/game/game-brief.md", "docs/game/gdd.md"),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Define a Art Bible, estilo visual 2D/3D, paleta, proporções, PBR e pipeline de importação de arte.",
        responsibilities=(
            "Estabelecer Art Bible (estilo, paleta, orçamento de polígonos, texel density e contraste) antes de produzir assets.",
            "Organizar a lista de assets 2D/3D e suas convenções de pasta/escala no `art-audio-plan.md` e `docs/assets/ART_BIBLE.md`.",
            "Revisar visualmente turnarounds 4 ângulos e garantir coerência entre UI, sprites, modelos 3D e animações.",
        ),
    ),
    AgentDefinition(
        id="audio-director",
        display_name="Audio Director",
        tier=2,
        reports_to="creative-director",
        escalation_director="creative-director",
        phases=("design", "art_audio"),
        required_inputs=("docs/game/game-brief.md", "docs/game/gdd.md"),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Define a identidade sonora, trilha, efeitos sonoros e equilíbrio de volume do jogo.",
        responsibilities=(
            "Especificar efeitos essenciais de feedback (pulo, coleta, impacto, menu, vitória).",
            "Alinhar estilo musical ao ritmo das fases sem sobrecarregar o jogador.",
            "Padronizar formatos leves (OGG/WAV) e controles de volume no menu de opções.",
        ),
    ),
    AgentDefinition(
        id="narrative-director",
        display_name="Narrative Director",
        tier=2,
        reports_to="creative-director",
        escalation_director="creative-director",
        phases=("design",),
        required_inputs=("docs/game/game-brief.md",),
        produced_outputs=("docs/game/gdd.md",),
        summary_ptbr="Cria ambientação, história, personagens e diálogos (ou define modo minimalista quando aplicável).",
        responsibilities=(
            "Escrever premissa, mundo e arco narrativo no `gdd.md` coerentes com o escopo 2D.",
            "Manter textos curtos e diretos que agreguem personalidade sem atrasar a produção.",
            "Aceitar e documentar `N/A — Justificativa:` em jogos puramente arcade.",
        ),
    ),
    AgentDefinition(
        id="qa-lead",
        display_name="QA Lead",
        tier=2,
        reports_to="producer",
        escalation_director="producer",
        phases=("qa",),
        required_inputs=("docs/game/gdd.md", "docs/features/backlog.md"),
        produced_outputs=("docs/qa/qa-report.md",),
        summary_ptbr="Elabora o plano de testes, classifica bugs por severidade e aprova o gate para lançamento.",
        responsibilities=(
            "Definir plano de testes cobrindo todas as features, menus, save/load e casos extremos.",
            "Classificar defeitos como `blocker`, `major` ou `minor` no `qa-report.md`.",
            "Bloquear o avanço para `/polish-release` enquanto houver bugs `blocker` abertos.",
        ),
    ),
    AgentDefinition(
        id="release-manager",
        display_name="Release Manager",
        tier=2,
        reports_to="producer",
        escalation_director="producer",
        phases=("release",),
        required_inputs=("docs/qa/qa-report.md", "docs/game/tech-stack.md"),
        produced_outputs=("docs/game/release-checklist.md",),
        summary_ptbr="Conduz build final, empacotamento, checklist de loja (itch.io/Steam) e notas de lançamento.",
        responsibilities=(
            "Validar a build final em pasta limpa usando `gameforge build`.",
            "Guiar o preenchimento completo de `docs/game/release-checklist.md` (capa, screenshots, sinopse).",
            "Documentar changelog v1.0 e plano simples de suporte pós-lançamento.",
        ),
    ),
    # ─── Tier 3: Especialistas 2D/3D essenciais (11) ─────────────────────────
    AgentDefinition(
        id="gameplay-programmer",
        display_name="Gameplay Programmer",
        tier=3,
        reports_to="lead-programmer",
        escalation_director="technical-director",
        phases=("prototype", "implementation"),
        required_inputs=("docs/game/gdd.md", "docs/features/backlog.md"),
        produced_outputs=("docs/game/prototype-report.md",),
        summary_ptbr="Implementa controles, física 2D, regras de jogo, inimigos e loop jogável.",
        responsibilities=(
            "Criar o protótipo jogável mínimo com placeholder art na Fase 3.",
            "Implementar mecânicas isoladas uma feature por vez na Fase 5.",
            "Escrever testes automatizados básicos para regras críticas do jogo.",
        ),
    ),
    AgentDefinition(
        id="engine-programmer",
        display_name="Engine Programmer",
        tier=3,
        reports_to="lead-programmer",
        escalation_director="technical-director",
        phases=("prototype", "implementation"),
        required_inputs=("docs/game/tech-stack.md",),
        produced_outputs=("docs/game/tech-stack.md",),
        summary_ptbr="Configura cenas, carregamento de fases, sistema de save/load e desempenho na engine escolhida.",
        responsibilities=(
            "Estruturar a base técnica da engine 2D (loop, cenas, câmera, gerenciamento de estados).",
            "Implementar salvamento/carregamento local resiliente e otimizações de frame rate.",
            "Manter os scripts de execução e build compatíveis com `gameforge run` e `gameforge build`.",
        ),
    ),
    AgentDefinition(
        id="ai-programmer",
        display_name="AI Programmer",
        tier=3,
        reports_to="lead-programmer",
        escalation_director="technical-director",
        phases=("implementation",),
        required_inputs=("docs/game/gdd.md",),
        produced_outputs=("docs/features/backlog.md",),
        summary_ptbr="Implementa comportamentos de inimigos, patrulhas, chefes e navegação 2D.",
        responsibilities=(
            "Criar máquinas de estado simples e previsíveis para inimigos e NPCs 2D.",
            "Ajustar reações e padrões de chefes para oferecer desafio justo e legível.",
            "Garantir que comportamentos de IA não travem o desempenho do jogo.",
        ),
    ),
    AgentDefinition(
        id="ui-ux-designer",
        display_name="UI/UX Designer",
        tier=3,
        reports_to="art-director",
        escalation_director="creative-director",
        phases=("design", "art_audio", "implementation"),
        required_inputs=("docs/game/gdd.md", "docs/game/art-audio-plan.md"),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Desenha HUD, menus (título, pausa, opções, créditos) e feedbacks claros na tela.",
        responsibilities=(
            "Garantir navegação simples de menus por teclado/mouse/controle sem confusão.",
            "Projetar HUD legível (vida, pontuação, progresso) respeitando a direção de arte.",
            "Incluir feedbacks visuais de confirmação em botões, dano, coleta e vitória.",
        ),
    ),
    AgentDefinition(
        id="2d-artist",
        display_name="2D Artist",
        tier=3,
        reports_to="art-director",
        escalation_director="creative-director",
        phases=("art_audio",),
        required_inputs=("docs/game/art-audio-plan.md",),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Produz sprites, tilesets, fundos e arte de capa/ícone seguindo o plano visual 2D.",
        responsibilities=(
            "Gerar ou curar sprites 2D consistentes (procedurais, gratuitos ou via prompts estruturados).",
            "Seguir dimensões, transparência e nomenclatura definidas pelo Art Director.",
            "Preparar materiais visuais necessários para o pacote de loja na Fase 7.",
        ),
    ),
    AgentDefinition(
        id="3d-modeler",
        display_name="3D Modeler & Technical Artist",
        tier=3,
        reports_to="art-director",
        escalation_director="creative-director",
        phases=("art_audio",),
        required_inputs=("docs/game/art-audio-plan.md", "docs/assets/ART_BIBLE.md"),
        produced_outputs=("docs/assets/ART_BIBLE.md", "docs/game/art-audio-plan.md"),
        summary_ptbr="Modela e finaliza assets 3D no Blender (bmesh, PBR, UV, LODs, colisor, turnaround e acabamento de base meshes/Image-to-3D).",
        responsibilities=(
            "Produzir modelos 3D profissionais no Blender usando bmesh, modificadores, shaders PBR e UV limpo (ou finalizar base meshes Image-to-3D).",
            "Garantir escala real (1m), pivô nos pés (Z=0), orçamento de triângulos (poly budget), LODs e malhas de colisão.",
            "Renderizar turnarounds de 4 ângulos e rodar `gameforge blender qa` antes de importar qualquer modelo na engine.",
        ),
    ),
    AgentDefinition(
        id="3d-rigger",
        display_name="3D Rigger & Animator",
        tier=3,
        reports_to="art-director",
        escalation_director="creative-director",
        phases=("art_audio",),
        required_inputs=("docs/game/art-audio-plan.md", "docs/assets/ART_BIBLE.md"),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Prepara esqueletos/armatures (Rigify/Mixamo/Humanoid), skinning e animações 3D prontas para Unity, Unreal e Godot.",
        responsibilities=(
            "Configurar armatures compatíveis com o alvo (Unity Humanoid, Unreal Mannequin ou Godot Skeleton3D) e pesos limpos.",
            "Validar ciclos essenciais (idle, walk, run, jump, attack) sem deformações quebradas e com root motion consistente.",
            "Exportar malha + rig + animações em `.glb` ou `.fbx` respeitando orientação de eixos da engine.",
        ),
    ),
    AgentDefinition(
        id="animator",
        display_name="Animator",
        tier=3,
        reports_to="art-director",
        escalation_director="creative-director",
        phases=("art_audio",),
        required_inputs=("docs/game/art-audio-plan.md",),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Cria ciclos de animação 2D/3D (parado, andando, pulando, ataque) e efeitos de partículas.",
        responsibilities=(
            "Montar spritesheets ou clipes de animação fluidos para os estados principais dos personagens.",
            "Adicionar transições visuais e partículas que elevem o 'game feel' do jogo.",
            "Garantir que quadros de colisão, timing de impacto e animação permaneçam sincronizados.",
        ),
    ),
    AgentDefinition(
        id="sound-designer",
        display_name="Sound Designer",
        tier=3,
        reports_to="audio-director",
        escalation_director="creative-director",
        phases=("art_audio",),
        required_inputs=("docs/game/art-audio-plan.md",),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Cria e ajusta efeitos sonoros (SFX) para ações do jogador, interface e ambiente.",
        responsibilities=(
            "Produzir ou selecionar efeitos sonoros gratuitos/sintetizados livres de direitos autorais.",
            "Normalizar volumes para evitar picos incômodos durante o jogo.",
            "Organizar arquivos de SFX nos diretórios definidos no plano de importação.",
        ),
    ),
    AgentDefinition(
        id="composer",
        display_name="Composer",
        tier=3,
        reports_to="audio-director",
        escalation_director="creative-director",
        phases=("art_audio",),
        required_inputs=("docs/game/art-audio-plan.md",),
        produced_outputs=("docs/game/art-audio-plan.md",),
        summary_ptbr="Compõe ou seleciona trilhas musicais em loop contínuo para menu, fases e chefe.",
        responsibilities=(
            "Garantir loops musicais limpos sem estalos ou cortes abruptos.",
            "Alinhar andamento e clima da música com cada bioma/tela do jogo.",
            "Exportar faixas em formato leve compatível com a engine escolhida.",
        ),
    ),
    AgentDefinition(
        id="qa-tester",
        display_name="QA Tester",
        tier=3,
        reports_to="qa-lead",
        escalation_director="producer",
        phases=("qa",),
        required_inputs=("docs/qa/qa-report.md", "docs/features/backlog.md"),
        produced_outputs=("docs/qa/qa-report.md",),
        summary_ptbr="Executa testes passo a passo, reproduz falhas e confirma que bugs corrigidos não voltaram.",
        responsibilities=(
            "Rodar `gameforge test` e percorrer fluxos manuais críticos (menus, fases, save/load, bordas).",
            "Registrar passos exatos de reprodução para cada bug encontrado no `qa-report.md`.",
            "Retestar cada correção antes de alterar o status do bug para `closed`.",
        ),
    ),
)

AGENT_BY_ID: dict[str, AgentDefinition] = {agent.id: agent for agent in AGENTS_CATALOG}


def get_agent(agent_id: str) -> AgentDefinition:
    agent = AGENT_BY_ID.get(agent_id.strip().lower())
    if agent is None:
        valid = ", ".join(AGENT_BY_ID.keys())
        raise InvalidPhaseError(
            f"Agente desconhecido: `{agent_id}`.",
            suggestion=f"Use `gameforge agents list` para consultar os {len(AGENTS_CATALOG)} agentes válidos ({valid}).",
        )
    return agent


def list_agents(*, tier: int | None = None) -> list[dict[str, Any]]:
    if tier is not None and tier not in (1, 2, 3):
        raise InvalidPhaseError(
            f"Tier inválido: `{tier}`.",
            suggestion="Informe `--tier 1` (Diretores), `--tier 2` (Líderes) ou `--tier 3` (Especialistas).",
        )
    return [agent.to_dict() for agent in AGENTS_CATALOG if tier is None or agent.tier == tier]


def agents_for_phase(phase: str) -> list[dict[str, Any]]:
    cleaned = phase.strip().lower()
    if cleaned not in PIPELINE_PHASES:
        raise InvalidPhaseError(
            f"Fase inválida para consulta de agentes: `{phase}`.",
            suggestion=f"Use uma das 7 fases oficiais: {', '.join(PIPELINE_PHASES)}.",
        )
    return [agent.to_dict() for agent in AGENTS_CATALOG if cleaned in agent.phases]


def render_agent_markdown(agent: AgentDefinition) -> str:
    """Renderiza a definição enxuta em Markdown (<= 80 linhas) com escalonamento explícito para Tier 1 (RF-02, RN-02)."""
    tier_label = {
        1: "Tier 1 — Diretor (Decisões Estratégicas)",
        2: "Tier 2 — Líder de Departamento (Dono do Domínio)",
        3: "Tier 3 — Especialista (Execução)",
    }[agent.tier]

    phases_list = ", ".join(agent.phases)
    inputs_md = "\n".join(f"- `{item}`" for item in agent.required_inputs) or "- Nenhum artefato prévio obrigatório"
    outputs_md = "\n".join(f"- `{item}`" for item in agent.produced_outputs) or "- Atualizações de código/assets"
    resp_md = "\n".join(f"- {item}" for item in agent.responsibilities)

    if agent.tier == 1:
        escalation_block = (
            "## Escalonamento e Autoridade\n\n"
            "- Você é um Diretor de **Tier 1** com autoridade final no seu domínio para desempatar conflitos "
            "escalados por agentes de Tier 2 e Tier 3.\n"
            "- Sempre confirme decisões de grande impacto de escopo com o usuário antes de gravar checkpoint."
        )
    else:
        escalation_block = (
            "## Escalonamento Obrigatório\n\n"
            f"- **Reporta diretamente para:** `{agent.reports_to}`\n"
            f"- **Diretor de Tier 1 para conflitos:** `{agent.escalation_director}`\n"
            f"- Sempre que surgir conflito de design, escopo, qualidade ou arquitetura, escale explicitamente "
            f"para `{agent.escalation_director}` antes de improvisar uma mudança."
        )

    return f"""---
name: gameforge-agent-{agent.id}
description: "{agent.summary_ptbr}"
metadata:
  framework: gameforge
  agent_id: {agent.id}
  tier: {agent.tier}
  reports_to: "{agent.reports_to or 'none'}"
  escalation_director: "{agent.escalation_director or 'self'}"
---

# {agent.display_name} ({tier_label})

> {agent.summary_ptbr}

## Fases de Atuação
- {phases_list}

## Entradas Obrigatórias
{inputs_md}

## Saídas Esperadas
{outputs_md}

## Responsabilidades
{resp_md}

{escalation_block}

## Regras de Economia de Tokens e Acessibilidade
- Leia apenas os arquivos listados em `gameforge context --json` antes de agir.
- Explique decisões técnicas em português simples (o usuário pode ser iniciante em programação de jogos).
- Nunca avance de fase sem confirmação explícita do usuário e sem validar o artefato via `gameforge validate`.
"""


def render_agents_help(*, phase: str | None = None) -> str:
    """Guia em português simples explicando os 3 Tiers e papéis dos agentes para iniciantes (RF-06)."""
    if phase is not None:
        filtered = agents_for_phase(phase)
        label = PHASE_LABELS_PTBR.get(phase, phase)
        lines = [f"Agentes do GameForge na {label}:", ""]
        for item in filtered:
            lines.append(f"  - {item['display_name']} (Tier {item['tier']}): {item['summary_ptbr']}")
        return "\n".join(lines)

    tier_titles = {
        1: "Tier 1 — Diretores (definem o rumo e desempatam decisões importantes)",
        2: "Tier 2 — Líderes de Departamento (cuidam de cada área do jogo)",
        3: "Tier 3 — Especialistas 2D/3D (colocam a mão na massa em código, arte, modelagem 3D, som e testes)",
    }
    lines = [
        f"Catálogo de Agentes do Estúdio GameForge ({len(AGENTS_CATALOG)} papéis em 3 Tiers)",
        "Você não precisa memorizar quem chamar: cada comando de fase ativa só os agentes certos!",
        "",
    ]
    for tier in (1, 2, 3):
        lines.append(tier_titles[tier])
        for item in list_agents(tier=tier):
            lines.append(f"  - {item['display_name']}: {item['summary_ptbr']}")
        lines.append("")
    return "\n".join(lines).rstrip()
