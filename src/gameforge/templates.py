"""Catálogo dos 8 templates Markdown oficiais das 7 fases do GameForge (T005)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gameforge.errors import ArtifactAlreadyExistsError, ProjectNotFoundError, TemplateNotFoundError
from gameforge.io_utils import atomic_write_text, normalize_relative_posix, safe_resolve_relative
from gameforge.state import load_state, save_state, utc_local_now_iso


@dataclass(frozen=True)
class SectionSpec:
    display_name: str
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class TemplateSpec:
    artifact_type: str
    phase: str
    default_path: str
    description: str
    required_sections: tuple[SectionSpec, ...]
    body_template: str
    scored: bool = False


TEMPLATE_SPECS: tuple[TemplateSpec, ...] = (
    TemplateSpec(
        artifact_type="game-brief",
        phase="ideation",
        default_path="docs/game/game-brief.md",
        description="Documento de uma página com visão, gênero, plataforma, pilares e escopo da v1.",
        scored=True,
        required_sections=(
            SectionSpec("Visão e Conceito", ("visao e conceito", "visao", "conceito", "resumo")),
            SectionSpec("Gênero e Plataforma", ("genero e plataforma", "genero", "plataforma")),
            SectionSpec("Pilares do Jogo", ("pilares do jogo", "pilares", "mecanicas e pilares")),
            SectionSpec("Público e Referências", ("publico e referencias", "publico", "publico-alvo", "referencias")),
            SectionSpec("Escopo da v1", ("escopo da v1", "escopo", "escopo inicial", "mvp")),
        ),
        body_template="""# Game Brief: {project_name}

> Fase 1 — Ideação & Conceito | Criado em {timestamp}

## 1. Visão e Conceito

TODO: Descreva em 2 a 4 frases a ideia central do jogo e o que o torna especial.

## 2. Gênero e Plataforma

TODO: Informe o gênero 2D (ex.: plataforma, RPG, puzzle, arcade) e plataformas alvo (PC/Web).

## 3. Pilares do Jogo

- TODO: Pilar 1 (experiência principal que o jogador sente).
- TODO: Pilar 2.
- TODO: Pilar 3.

## 4. Público e Referências

TODO: Quem vai jogar e quais 2 ou 3 jogos conhecidos servem de inspiração.

## 5. Escopo da v1

TODO: Liste quantidade de fases, modos e telas essenciais para concluir o primeiro jogo publicável.

---
Gerado por GameForge (Fase 1 — Creative Director + Game Designer) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="gdd",
        phase="design",
        default_path="docs/game/gdd.md",
        description="Game Design Document cobrindo loop principal, mecânicas, sistemas, narrativa, arte e áudio.",
        scored=True,
        required_sections=(
            SectionSpec("Loop Principal", ("loop principal", "core loop", "ciclo principal")),
            SectionSpec("Mecânicas e Controles", ("mecanicas e controles", "mecanicas", "controles")),
            SectionSpec("Sistemas e Progressão", ("sistemas e progressao", "sistemas", "progressao")),
            SectionSpec("Narrativa e Mundo", ("narrativa e mundo", "narrativa", "historia", "worldbuilding")),
            SectionSpec("Direção de Arte", ("direcao de arte", "arte", "estilo visual")),
            SectionSpec("Direção de Áudio", ("direcao de audio", "audio", "som e musica", "trilha e efeitos")),
        ),
        body_template="""# GDD (Game Design Document): {project_name}

> Fase 2 — Design | Criado em {timestamp}

## 1. Loop Principal

TODO: Explique o ciclo repetitivo de ações do jogador (objetivo → desafio → recompensa → avanço).

## 2. Mecânicas e Controles

TODO: Liste controles (teclado/mouse/controle), movimentação, interações e condições de vitória/derrota.

## 3. Sistemas e Progressão

TODO: Descreva pontuação, fases, inventário, dificuldade e salvamento de progresso.

## 4. Narrativa e Mundo

TODO: Descreva ambientação, personagens e história (ou use `N/A — Justificativa: <motivo>` para jogos arcade sem história).

## 5. Direção de Arte

TODO: Defina estilo visual 2D, paleta de cores, resolução base e legibilidade dos elementos.

## 6. Direção de Áudio

TODO: Defina estilo de trilha sonora e lista de efeitos sonoros principais (pulo, impacto, menu, vitória).

---
Gerado por GameForge (Fase 2 — Game Designer, Narrative Director, Art Director) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="prototype-report",
        phase="prototype",
        default_path="docs/game/prototype-report.md",
        description="Relatório do protótipo jogável mínimo, engine escolhida e validação inicial de diversão.",
        required_sections=(
            SectionSpec("Objetivo do Protótipo", ("objetivo do prototipo", "objetivo")),
            SectionSpec("Engine e Execução", ("engine e execucao", "engine", "como executar")),
            SectionSpec("O que foi Testado", ("o que foi testado", "escopo testado", "mecanicas testadas")),
            SectionSpec("Validação de Diversão", ("validacao de diversao", "avaliacao", "feedback")),
            SectionSpec("Próximos Ajustes", ("proximos ajustes", "ajustes", "proximos passos")),
        ),
        body_template="""# Relatório de Protótipo: {project_name}

> Fase 3 — Prototipagem | Criado em {timestamp}

## 1. Objetivo do Protótipo

TODO: Qual hipótese central de diversão este protótipo mínimo precisa provar?

## 2. Engine e Execução

TODO: Engine 2D escolhida e comando para rodar (`gameforge run`).

## 3. O que foi Testado

TODO: Liste as mecânicas mínimas implementadas com placeholder art.

## 4. Validação de Diversão

TODO: O núcleo do jogo está divertido? O que funcionou bem e o que pareceu travado?

## 5. Próximos Ajustes

TODO: Ajustes a aplicar antes de avançar para arte/áudio e produção.

---
Gerado por GameForge (Fase 3 — Lead Programmer + Gameplay Programmer) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="art-audio-plan",
        phase="art_audio",
        default_path="docs/game/art-audio-plan.md",
        description="Plano de assets 2D/3D (incluindo Art Bible, PBR, poly budget e Blender), efeitos sonoros, trilha e pipeline de importação.",
        required_sections=(
            SectionSpec("Estilo Visual", ("estilo visual", "direcao visual", "paleta", "art bible")),
            SectionSpec("Lista de Assets 2D", ("lista de assets 2d", "lista de assets 2d/3d", "lista de assets", "assets 2d", "sprites e cenarios")),
            SectionSpec("Lista de Áudio e Trilha", ("lista de audio e trilha", "audio e trilha", "assets de audio")),
            SectionSpec("Pipeline de Importação", ("pipeline de importacao", "importacao", "organizacao de pastas")),
        ),
        body_template="""# Plano de Arte e Áudio: {project_name}

> Fase 4 — Produção de Arte & Áudio | Criado em {timestamp}

## 1. Estilo Visual

TODO: Resuma estilo (2D ou 3D: low-poly, stylized, hand-painted, realistic-pbr, pixel art), paleta, escala real (`1m`), poly budget e link para `docs/assets/ART_BIBLE.md`.

## 2. Lista de Assets 2D/3D

| Asset | Tipo | Dimensão / Poly Budget | Fluxo (`procedural`/`hybrid`/`copilot`/2D) | Status |
|-------|------|------------------------|--------------------------------------------|--------|
| TODO: personagem-principal | character | 1.8m / <= 15k tris (ou 32x32) | hybrid (Image-to-3D + Blender) ou procedural | pendente |

## 3. Lista de Áudio e Trilha

| Som | Tipo | Formato | Origem | Status |
|-----|------|---------|--------|--------|
| TODO: sfx-pulo | efeito | wav/ogg | sintetizado | pendente |

## 4. Pipeline de Importação

TODO: Pastas onde os assets são salvos, formato (`.glb`/`.fbx`/`.png`), revisão de turnaround 4 ângulos e QA técnico (`gameforge blender qa`) antes de importar na engine.

---
Gerado por GameForge (Fase 4 — Art Director, 3D Modeler, 2D Artist, Sound Designer) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="backlog",
        phase="implementation",
        default_path="docs/features/backlog.md",
        description="Fila ordenada de features pequenas a implementar uma por vez na Fase 5.",
        required_sections=(
            SectionSpec("Ordem de Implementação", ("ordem de implementacao", "estrategia", "priorizacao")),
            SectionSpec("Lista de Features", ("lista de features", "features", "backlog")),
        ),
        body_template="""# Backlog de Features: {project_name}

> Fase 5 — Implementação (uma feature por vez) | Criado em {timestamp}

## 1. Ordem de Implementação

TODO: Explique a ordem incremental (núcleo jogável → fases → UI/menus → áudio → save/load).

## 2. Lista de Features

| ID | Slug | Título | Dependências | Status |
|----|------|--------|--------------|--------|
| F-01 | TODO: exemplo-feature | TODO: Descrição curta | - | pending |

---
Gerado por GameForge (Fase 5 — Lead Programmer + Producer) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="feature-spec",
        phase="implementation",
        default_path="docs/features/<slug>.md",
        description="Especificação curta de uma feature isolada para execução via `/implement-feature <nome>`.",
        required_sections=(
            SectionSpec("Objetivo da Feature", ("objetivo da feature", "objetivo", "resumo")),
            SectionSpec("Comportamento Esperado", ("comportamento esperado", "comportamento", "regras")),
            SectionSpec("Critérios de Aceite", ("criterios de aceite", "criterios de aceitacao", "validacao")),
            SectionSpec("Dependências e Assets", ("dependencias e assets", "dependencias", "assets")),
        ),
        body_template="""# Feature Spec: {feature_slug}

> Projeto: {project_name} | Fase 5 — Implementação | Criado em {timestamp}

## 1. Objetivo da Feature

TODO: O que esta feature isolada entrega para o jogador?

## 2. Comportamento Esperado

TODO: Descreva entradas, regras e feedbacks visuais/sonoros esperados.

## 3. Critérios de Aceite

- TODO: Dado <estado>, quando <ação do jogador>, então <resultado verificável>.

## 4. Dependências e Assets

TODO: Quais módulos, cenas ou assets já existentes são utilizados (ou `N/A — Justificativa: sem dependências externas`).

---
Gerado por GameForge (Fase 5 — Lead Programmer) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="qa-report",
        phase="qa",
        default_path="docs/qa/qa-report.md",
        description="Plano de testes, critérios de aceitação verificados e tabela de bugs por severidade.",
        required_sections=(
            SectionSpec("Plano de Testes", ("plano de testes", "estrategia de testes")),
            SectionSpec("Critérios de Aceitação Verificados", ("criterios de aceitacao verificados", "criterios verificados", "checklist de testes")),
            SectionSpec("Relatório de Bugs", ("relatorio de bugs", "bugs", "defeitos")),
        ),
        body_template="""# Relatório de QA: {project_name}

> Fase 6 — QA & Testes | Criado em {timestamp}

## 1. Plano de Testes

TODO: Descreva os fluxos jogados, comandos automatizados (`gameforge test`) e plataformas testadas.

## 2. Critérios de Aceitação Verificados

- TODO: Critério 1 verificado e aprovado.

## 3. Relatório de Bugs

| ID | Descrição | Severidade | Status |
|----|-----------|------------|--------|
| TODO: BUG-01 | Descreva o defeito (ou remova esta linha se zero bugs encontrados) | minor | closed |

---
Gerado por GameForge (Fase 6 — QA Lead + QA Tester) em {timestamp}
""",
    ),
    TemplateSpec(
        artifact_type="release-checklist",
        phase="release",
        default_path="docs/game/release-checklist.md",
        description="Checklist final de build executável, telas essenciais/game feel, pacote de loja e pós-lançamento.",
        required_sections=(
            SectionSpec("Build Executável", ("build executavel", "build", "empacotamento")),
            SectionSpec("Telas Essenciais e Game Feel", ("telas essenciais e game feel", "telas essenciais", "game feel", "polimento")),
            SectionSpec("Pacote de Publicação em Loja", ("pacote de publicacao em loja", "publicacao em loja", "loja", "store")),
            SectionSpec("Pós-Lançamento", ("pos-lancamento", "pos lancamento", "documentacao pos-lancamento")),
        ),
        body_template="""# Checklist de Lançamento: {project_name}

> Fase 7 — Polimento & Lançamento | Criado em {timestamp}

## 1. Build Executável

- [ ] Build final gerada via `gameforge build` sem erros.
- [ ] Executável/pacote testado em pasta limpa fora do ambiente de desenvolvimento.

## 2. Telas Essenciais e Game Feel

- [ ] Tela de título, menu de pausa, opções de áudio/controles e créditos presentes.
- [ ] Salvamento/carregamento de progresso testado após fechar e reabrir o jogo.
- [ ] Feedback visual e sonoro (game feel) revisado nos principais eventos do jogo.

## 3. Pacote de Publicação em Loja

- [ ] Título final, sinopse curta e descrição completa revisadas.
- [ ] Capa principal, ícone e pelo menos 4 screenshots do jogo gerados.
- [ ] Instruções de instalação/controles e licença revisadas para itch.io / Steam.

## 4. Pós-Lançamento

- [ ] Notas da versão v1.0 (changelog) criadas.
- [ ] Plano simples de coleta de feedback e correção de hotfixes documentado.

---
Gerado por GameForge (Fase 7 — Producer + Release Manager) em {timestamp}
""",
    ),
)

TEMPLATE_BY_TYPE: dict[str, TemplateSpec] = {spec.artifact_type: spec for spec in TEMPLATE_SPECS}


def get_template_spec(artifact_type: str) -> TemplateSpec:
    spec = TEMPLATE_BY_TYPE.get(artifact_type.strip().lower())
    if spec is None:
        valid = ", ".join(TEMPLATE_BY_TYPE.keys())
        raise TemplateNotFoundError(
            f"Tipo de template desconhecido: `{artifact_type}`.",
            suggestion=f"Use um dos tipos válidos: {valid}.",
        )
    return spec


def list_templates() -> list[dict[str, Any]]:
    return [
        {
            "type": spec.artifact_type,
            "phase": spec.phase,
            "default_path": spec.default_path,
            "description": spec.description,
            "scored": spec.scored,
        }
        for spec in TEMPLATE_SPECS
    ]


def init_template(
    project_root: Path,
    artifact_type: str,
    *,
    feature_slug: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Instancia um template oficial no caminho padronizado sem sobrescrever por padrão (RF-02, RN-02)."""
    spec = get_template_spec(artifact_type)

    if spec.artifact_type == "feature-spec":
        if not feature_slug or not feature_slug.strip():
            raise TemplateNotFoundError(
                "O template `feature-spec` exige informar o identificador da feature (`--feature <slug>`).",
                suggestion="Execute `gameforge template init feature-spec --feature movimento-jogador`.",
            )
        slug = feature_slug.strip().lower().replace(" ", "-")
        rel_path = f"docs/features/{slug}.md"
        state_key = f"feature:{slug}"
    else:
        slug = feature_slug.strip() if feature_slug else ""
        rel_path = spec.default_path
        state_key = spec.artifact_type

    resolved = safe_resolve_relative(project_root, rel_path)
    if resolved.exists() and not overwrite:
        raise ArtifactAlreadyExistsError(
            f"O arquivo `{rel_path}` já existe e não foi sobrescrito.",
            suggestion=f"Edite o arquivo existente ou repita o comando com `--overwrite` se quiser recriá-lo do zero.",
        )

    project_name = project_root.resolve().name
    state = None
    try:
        state = load_state(project_root)
        project_name = state.project_name
    except ProjectNotFoundError:
        state = None

    timestamp = utc_local_now_iso()
    rendered = spec.body_template.format(
        project_name=project_name,
        timestamp=timestamp,
        feature_slug=slug or "nova-feature",
    )

    atomic_write_text(resolved, rendered)
    normalized_path = normalize_relative_posix(project_root, rel_path)

    if state is not None:
        state.artifacts[state_key] = normalized_path
        state.updated_at = timestamp
        save_state(project_root, state)

    return {
        "type": spec.artifact_type,
        "phase": spec.phase,
        "path": normalized_path,
        "state_key": state_key,
        "registered_in_state": state is not None,
    }
