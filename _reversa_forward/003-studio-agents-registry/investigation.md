# Investigation: `studio-agents-registry`

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`

## 1. Mapeamento completo dos 19 agentes nos 3 Tiers

### Tier 1 — Diretores (3)
1. `creative-director` — Creative Director (visão criativa, pilares, resolução de conflitos de design; atua em `ideation`, `design`, `prototype`, `art_audio`)
2. `technical-director` — Technical Director (arquitetura técnica, escolha agnóstica de engine 2D, padrões de código; atua em `prototype`, `implementation`, `qa`)
3. `producer` — Producer (ritmo passo a passo, escopo enxuto, gestão de riscos e lançamento; atua em `ideation`, `implementation`, `release`)

### Tier 2 — Líderes de Departamento (7)
4. `game-designer` (`reports_to: creative-director`) — fases: `ideation`, `design`, `prototype`
5. `lead-programmer` (`reports_to: technical-director`) — fases: `prototype`, `implementation`
6. `art-director` (`reports_to: creative-director`) — fases: `design`, `art_audio`
7. `audio-director` (`reports_to: creative-director`) — fases: `design`, `art_audio`
8. `narrative-director` (`reports_to: creative-director`) — fases: `design`
9. `qa-lead` (`reports_to: producer`) — fases: `qa`
10. `release-manager` (`reports_to: producer`) — fases: `release`

### Tier 3 — Especialistas 2D essenciais (9)
11. `gameplay-programmer` (`reports_to: lead-programmer`, escalação Tier 1: `technical-director`) — fases: `prototype`, `implementation`
12. `engine-programmer` (`reports_to: lead-programmer`, escalação Tier 1: `technical-director`) — fases: `prototype`, `implementation`
13. `ai-programmer` (`reports_to: lead-programmer`, escalação Tier 1: `technical-director`) — fases: `implementation`
14. `ui-ux-designer` (`reports_to: art-director`, escalação Tier 1: `creative-director`) — fases: `design`, `art_audio`, `implementation`
15. `2d-artist` (`reports_to: art-director`, escalação Tier 1: `creative-director`) — fases: `art_audio`
16. `animator` (`reports_to: art-director`, escalação Tier 1: `creative-director`) — fases: `art_audio`
17. `sound-designer` (`reports_to: audio-director`, escalação Tier 1: `creative-director`) — fases: `art_audio`
18. `composer` (`reports_to: audio-director`, escalação Tier 1: `creative-director`) — fases: `art_audio`
19. `qa-tester` (`reports_to: qa-lead`, escalação Tier 1: `producer`) — fases: `qa`

## 2. Layout instalado em cada engine alvo (8 skills raiz + 19 agentes em subpasta)

```text
<skills_root>/
  gameforge/
    SKILL.md                         # Orquestrador principal
    agents/
      creative-director.md           # ... 19 definições enxutas (<= 80 linhas cada)
      ...
  gameforge-start/SKILL.md           # Fase 1 (/start)
  gameforge-design-gdd/SKILL.md      # Fase 2 (/design-gdd)
  gameforge-prototype/SKILL.md       # Fase 3 (/prototype)
  gameforge-art-pipeline/SKILL.md    # Fase 4 (/art-pipeline)
  gameforge-implement-feature/SKILL.md # Fase 5 (/implement-feature)
  gameforge-qa-run/SKILL.md          # Fase 6 (/qa-run)
  gameforge-polish-release/SKILL.md  # Fase 7 (/polish-release)
```
