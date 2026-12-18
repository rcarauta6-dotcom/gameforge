# Investigation: `interactive-wizard`

> Identificador: `008-interactive-wizard`
> Data: `2026-12-17`

## Árvore de menus do `gameforge wizard`

- **Sem projeto na pasta (Onboarding):**
  1. Pergunta o nome do jogo (vazio cancela e sai com código `0`).
  2. Inicializa o projeto (`init_project`).
  3. Oferece instalar Agent Skills (`[1] Antigravity`, `[2] Gemini CLI`, `[3] Claude Code`, `[4] Codex`, `[5] OpenCode`, `[6] Todos`, `[0] Pular`).
- **Menu Principal (projeto inicializado):**
  - `[1]` Ver próximo passo recomendado e contexto mínimo (`next` + `context`)
  - `[2]` Documentos do jogo (criar template, validar tudo, gerar `context-digest.md`)
  - `[3]` Engine 2D e Protótipo (recomendar/selecionar engine, verificar ambiente, gerar starter `scaffold`)
  - `[4]` Arte & Áudio procedural (gerar pacote de sprites PNG + efeitos WAV escolhendo paleta)
  - `[5]` Features e Checkpoints (cadastrar/iniciar/pausar/concluir feature ou salvar checkpoint)
  - `[6]` Executar, testar ou gerar build do jogo (`run` / `test` / `build`)
  - `[7]` Conhecer os 19 agentes do estúdio (`agents help`) e instalar Agent Skills
  - `[0]` Sair do GameForge
