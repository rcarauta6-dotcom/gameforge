# GameForge — Orquestrador de Desenvolvimento de Jogos

Orquestrador modular (CLI em Python 3.10+ com biblioteca padrão pura + Agent Skills em Markdown + Servidores MCP JSON-RPC 2.0) que guia criadores passo a passo na construção de jogos 2D e 3D profissionais (Web/HTML5, Pygame, Godot 4, GameMaker, Unity, Unreal Engine 5.9 ou Custom) — do conceito ao lançamento — com checkpoints atômicos, Hub Vivo de documentação anti-amnésia em `.md` e economia de tokens.

## Arquitetura Modular (v1)

- **Módulo 1 — `cli-state-engine` (Implementado):** Motor CLI, estado persistente (`.gameforge/state.json`), checkpoints atômicos com rotação automática (últimos 50 regulares + preservação de backups de rollback) e manifesto mínimo de contexto (`≤ 4` arquivos `.md` na Fase 5).
- **Módulo 2 — `artifact-templates-validator` (Implementado):** Templates `.md` oficiais das 7 fases (8 templates), validador determinístico com score `0–100` (`>= 80`) para `game-brief` e `gdd`, regras de QA/Release e gerador compacto de `context-digest.md` (`≤ 120` linhas).
- **Módulo 3 — `studio-agents-registry` (Implementado):** Catálogo declarativo de 21 agentes (2D e 3D, incluindo `3D Modeler & Technical Artist` e `3D Rigger & Animator`) em 3 Tiers + gerador/instalador transacional SHA-256 de 11 Agent Skills raiz (`gameforge`, `gameforge-docs-hub`, `gameforge-mcp-engines`, `gameforge-blender-assets` + 7 fases) e 21 papéis em `gameforge/agents/*.md` compatível com Antigravity, Gemini CLI, Claude Code, Codex e OpenCode.
- **Módulo 4 — `engine-adapter-advisor` (Implementado):** Diagnóstico local somente leitura (`env check`), perfis oficiais (`web-html5` com empacotamento desktop Electron/Tauri, `pygame`, `godot4-2d`, `gamemaker`, `unity`, `unreal-5.9`) + modo agnóstico `custom`, `docs/game/tech-stack.md`, `env verify` e wrappers uniformes (`run`, `test`, `build`).
- **Módulo 5 — `pipeline-orchestrator` (Implementado):** Máquina de estados das 7 fases (`/start` até `/polish-release`), gates determinísticos de entrada/saída, fila estrita de 1 feature por vez na Fase 5, bloqueio por bugs `blocker` em QA, reabertura auditada e comando único `gameforge next`.
- **Módulo 6 (v1.1) — `starter-scaffolding` (Implementado):** Gerador de projetos starter jogáveis/estruturados e testáveis (`web-html5`, `pygame`, `godot4-2d` com visual/colisão, `gamemaker` com `.yyp`/GML/room/testes, `unity` com cena/build CLI/`.asmdef`/bridge C# e `unreal-5.9` com `.uproject` 5.9 + `Target.cs` + módulo C++ + bridge Python live) via `gameforge scaffold`, com proteção contra sobrescrita e `--dry-run`.
- **Módulo 7 (v1.2) — `procedural-assets-generator` (Implementado):** Gerador local zero-dependências de sprites 2D PNG RGBA (6 presets x 4 paletas) e efeitos sonoros WAV 16-bit PCM (6 presets) + manifesto `assets/assets-manifest.json` via `gameforge assets`.
- **Módulo 8 (v1.3) — `interactive-wizard` (Implementado):** Assistente interativo guiado (`gameforge wizard`) com menus numerados em português simples para iniciantes operarem todos os fluxos sem decorar comandos nem flags.
- **Módulo 9 (v1.4) — `living-game-docs-hub` (Implementado):** Hub Vivo anti-amnésia criado automaticamente no `gameforge init`: índice mestre compacto `docs/GAME_INDEX.md` (`≤ 120` linhas), história viva `docs/story/historia.md`, MDs modulares guiados (`docs/mechanics/`, `docs/enemies/`, `docs/world/`, `docs/systems/`, `docs/assets/`) com perguntas de alinhamento e listas vivas (*o que está certo*, *o que foi feito*, *o que falta*), além de retomada instantânea via `gameforge resume`.
- **Módulo 10 (v1.5) — `multi-engine-mcp-support` (Implementado):** Suporte completo a **Unity**, **Unreal Engine 5.9**, **Godot 4**, **GameMaker** e **Blender** com servidores **MCP (Model Context Protocol — JSON-RPC 2.0 sobre stdio)** nativos em Python stdlib (`gameforge mcp init|status|list|serve`, com `--install-bridge` seguro), configuração automática de `PYTHONPATH` para uso direto do repositório, bridges de Editor (`GameForgeMcpBridge.cs`, `gameforge_mcp_bridge.py` e `gameforge_blender_bridge.py`) e ferramentas MCP integradas ao Hub Vivo.
- **Módulo 11 (v1.6+) — `blender-asset-orchestrator` (Implementado):** Pipeline profissional de modelagem 3D/2D no **Blender** (`gameforge blender configure|art-bible|status|install-bridge|create-script|run-script|preview|qa|import|next` + skill `/blender-asset`): cria `docs/assets/ART_BIBLE.md` (estilo, paleta, escala `1m` e poly budgets), gera scripts `bpy` profissionais em 3 modos (`procedural` com `bmesh` + modificadores + shaders PBR + UV + LODs/colisor, `hybrid` para acabamento game-ready de base meshes/Image-to-3D, e `copilot` com gaiola de proporção e imagens de referência Front/Side), renderiza turnaround de 4 ângulos para revisão visual, executa QA técnico automático de malha (`gameforge blender qa`) e importa diretamente na engine ativa (disparando `refresh_assets` na Unity).

## Uso Rápido (GameForge v1)

Requisitos: **Python 3.10+** (zero dependências externas obrigatórias).

```bash
# Modo mais simples para iniciantes (menu numerado guiado passo a passo)
PYTHONPATH=src python3 -m gameforge wizard

# Executar sem instalar (direto do repositório)
PYTHONPATH=src python3 -m gameforge --help

# Inicializar um novo projeto de jogo
PYTHONPATH=src python3 -m gameforge init meu-jogo

# Ver progresso atual e próximo passo recomendado
PYTHONPATH=src python3 -m gameforge status

# Salvar checkpoint atômico
PYTHONPATH=src python3 -m gameforge checkpoint save \
  --phase ideation --status completed --summary "Brief inicial aprovado"

# Consultar manifesto mínimo de contexto (com estimativa de tokens)
PYTHONPATH=src python3 -m gameforge context --json

# Listar checkpoints e restaurar versão anterior com backup automático
PYTHONPATH=src python3 -m gameforge checkpoint list
PYTHONPATH=src python3 -m gameforge rollback <checkpoint-id>

# Templates, validação estrutural/score e resumo compacto de contexto
PYTHONPATH=src python3 -m gameforge template list
PYTHONPATH=src python3 -m gameforge template init game-brief
PYTHONPATH=src python3 -m gameforge validate docs/game/game-brief.md --type game-brief
PYTHONPATH=src python3 -m gameforge validate --all
PYTHONPATH=src python3 -m gameforge digest build --max-lines 120

# Agentes em 3 Tiers e instalação portável de Agent Skills
PYTHONPATH=src python3 -m gameforge agents list
PYTHONPATH=src python3 -m gameforge agents help
PYTHONPATH=src python3 -m gameforge agents for-phase ideation --json
PYTHONPATH=src python3 -m gameforge install-skills --target antigravity
PYTHONPATH=src python3 -m gameforge uninstall-skills

# Diagnóstico de ambiente, seleção agnóstica de engine 2D e wrappers uniformes
PYTHONPATH=src python3 -m gameforge env check
PYTHONPATH=src python3 -m gameforge engine profiles
PYTHONPATH=src python3 -m gameforge engine recommend --genre plataforma
PYTHONPATH=src python3 -m gameforge engine select web-html5 --rationale "Web e Desktop Electron/Tauri"
PYTHONPATH=src python3 -m gameforge scaffold --dry-run
PYTHONPATH=src python3 -m gameforge scaffold
PYTHONPATH=src python3 -m gameforge env verify
PYTHONPATH=src python3 -m gameforge run
PYTHONPATH=src python3 -m gameforge test
PYTHONPATH=src python3 -m gameforge build

# Orquestrador do pipeline das 7 fases, fila de features e comando único `next`
PYTHONPATH=src python3 -m gameforge next
PYTHONPATH=src python3 -m gameforge pipeline show
PYTHONPATH=src python3 -m gameforge phase start-guide --clarity vague
PYTHONPATH=src python3 -m gameforge phase can-enter prototype
PYTHONPATH=src python3 -m gameforge phase reopen design --reason "Ajustar controles"
PYTHONPATH=src python3 -m gameforge feature add movimento-jogador --title "Movimento e pulo 2D"
PYTHONPATH=src python3 -m gameforge feature start movimento-jogador
PYTHONPATH=src python3 -m gameforge feature pause --summary "Limite diário de tokens"
PYTHONPATH=src python3 -m gameforge feature done movimento-jogador

# Geração procedural local de sprites PNG e efeitos WAV (Fase 4 — zero dependências)
PYTHONPATH=src python3 -m gameforge assets list
PYTHONPATH=src python3 -m gameforge assets sprite player --palette neon --scale 4
PYTHONPATH=src python3 -m gameforge assets sfx coin
PYTHONPATH=src python3 -m gameforge assets generate-pack --palette retro --scale 4

# Hub Vivo de Documentação Anti-Amnésia & Retomada Instantânea (qualquer engine)
PYTHONPATH=src python3 -m gameforge story note "Protagonista explora estação orbital" --summary "Ação sci-fi"
PYTHONPATH=src python3 -m gameforge hub questions enemy --title "Inimigo Atirador"
PYTHONPATH=src python3 -m gameforge hub create mechanic andar --title "Mecânica de Andar" --active
PYTHONPATH=src python3 -m gameforge hub create enemy inimigo-tiro --title "Inimigo Atirador" --active
PYTHONPATH=src python3 -m gameforge hub create world estacao-01 --title "Cenário Estação 01"
PYTHONPATH=src python3 -m gameforge hub update enemy inimigo-tiro \
  --status in_progress \
  --approved "Mira e linha de visão funcionando" \
  --done "Prefab/Actor base criado" \
  --todo "Adicionar som de disparo e recarga"
PYTHONPATH=src python3 -m gameforge hub list
PYTHONPATH=src python3 -m gameforge hub sync
PYTHONPATH=src python3 -m gameforge resume

# Suporte a Unity, Unreal Engine 5.9, Godot 4, GameMaker e Blender + Servidores MCP
PYTHONPATH=src python3 -m gameforge engine select unity --rationale "Jogo 2D/3D na Unity"
PYTHONPATH=src python3 -m gameforge mcp list
PYTHONPATH=src python3 -m gameforge mcp init --engine unity --client all --install-bridge
PYTHONPATH=src python3 -m gameforge mcp init --engine blender --client all --install-bridge
PYTHONPATH=src python3 -m gameforge mcp status

# Pipeline Profissional Blender -> Art Bible -> Turnaround 4 Ângulos -> QA Técnico -> Engine Ativa
PYTHONPATH=src python3 -m gameforge blender configure --path "/caminho/para/blender" --export-format glb
PYTHONPATH=src python3 -m gameforge blender art-bible --style stylized --workflow procedural
PYTHONPATH=src python3 -m gameforge blender status
PYTHONPATH=src python3 -m gameforge blender next
# Modo procedural (bmesh + modificadores + PBR + UV + LODs + colisor + turnaround 4 ângulos)
PYTHONPATH=src python3 -m gameforge blender create-script heroi-principal --title "Herói Principal" --preset character --mode procedural --with-lods --with-collider
# Modo hybrid (base mesh Image-to-3D -> limpeza, escala 1.8m, pivô Z=0, decimate, UV, LODs, QA)
PYTHONPATH=src python3 -m gameforge blender create-script chefe-dragao --title "Chefe Dragão" --preset enemy --mode hybrid --source-mesh assets/blender/references/dragao_raw.glb --target-height 3.2 --with-lods
# Modo copilot (blockout + gaiola de proporção + imagens de referência Front/Side no Blender)
PYTHONPATH=src python3 -m gameforge blender create-script armadura-real --title "Armadura Real" --preset character --mode copilot --reference-front assets/blender/references/armadura_front.png --reference-side assets/blender/references/armadura_side.png
PYTHONPATH=src python3 -m gameforge blender run-script assets/blender/scripts/heroi-principal.py
PYTHONPATH=src python3 -m gameforge blender preview heroi-principal
PYTHONPATH=src python3 -m gameforge blender qa heroi-principal
PYTHONPATH=src python3 -m gameforge blender import heroi-principal
```

## Executar Testes

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
