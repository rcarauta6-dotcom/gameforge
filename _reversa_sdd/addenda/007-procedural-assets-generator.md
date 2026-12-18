# Adendo de Entrega: `007-procedural-assets-generator`

> Identificador da feature: `007-procedural-assets-generator`
> Data: `2026-12-17T23:32:51-03:00`
> Cenário: `greenfield`

## Vigência

Vigente desde 2026-12-17.

## Resumo da entrega

Foi implementado o Módulo 7 (v1.2) do GameForge (`procedural-assets-generator`), entregando em `src/gameforge/assets_gen.py` e `gameforge assets list/sprite/sfx/generate-pack` a geração local 100% Python stdlib (zero dependências) de sprites pixel art PNG RGBA (6 presets x 4 paletas: `retro`, `neon`, `forest`, `dungeon`, escala `1..16`) e efeitos sonoros WAV 16-bit PCM mono 22050 Hz (6 presets: `jump`, `coin`, `hit`, `victory`, `click`, `laser`), com escrita binária atômica (`atomic_write_bytes`), proteção contra sobrescrita sem `--force`, manifesto `assets/assets-manifest.json`, checkpoint automático e atualização do skill `gameforge-art-pipeline`.

- **Ações concluídas:** 8 de 8 (`T001`–`T008`) em `_reversa_forward/007-procedural-assets-generator/actions.md` e `progress.jsonl`.
- **Verificação:** 75 de 75 testes automatizados (`unittest`, todos os 7 módulos do GameForge) aprovados.

## Impacto por artefato da extração

| Artefato | Seção | Tipo de impacto | Delta |
|----------|-------|-----------------|-------|
| `_reversa_sdd/prd.md` | `#4-escopo-in` | `componente-novo` | A Fase 4 (`/art-pipeline`) conta agora com geração procedural local zero-dependências de sprites PNG RGBA e efeitos WAV (`gameforge assets generate-pack`), ver `legacy-impact.md` da feature. |
| `_reversa_sdd/sdd/cli-state-engine.md` | `#61-requisitos-principais` | `componente-novo` | `src/gameforge/io_utils.py` agora expõe também `atomic_write_bytes` mantendo a garantia atômica para arquivos binários. |
| `_reversa_sdd/sdd/studio-agents-registry.md` | `#61-requisitos-principais` | `componente-novo` | O skill `gameforge-art-pipeline/SKILL.md` foi atualizado para orientar a geração procedural via `gameforge assets generate-pack`. |

## Regras sob vigilância

- Watch principal (regras 🟢): nenhum item (cenário greenfield).
- Observações registradas (sem peso de regressão até futura extração `/reversa`): `W001`, `W002`, `W003`.
- Detalhes completos em: `_reversa_forward/007-procedural-assets-generator/regression-watch.md`.

## Fontes

- `_reversa_forward/007-procedural-assets-generator/requirements.md`
- `_reversa_forward/007-procedural-assets-generator/roadmap.md`
- `_reversa_forward/007-procedural-assets-generator/actions.md`
- `_reversa_forward/007-procedural-assets-generator/progress.jsonl`
- `_reversa_forward/007-procedural-assets-generator/legacy-impact.md`
- `_reversa_forward/007-procedural-assets-generator/regression-watch.md`
