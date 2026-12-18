# Interface Contract: CLI `agents`, `install-skills` e `uninstall-skills`

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`

## 1. `gameforge agents list [--tier 1|2|3] [--json]`
- Lista os 19 agentes (ou filtrados por tier). Código `0`.

## 2. `gameforge agents for-phase <fase> [--json]`
- Retorna o subconjunto de agentes para `ideation | design | prototype | art_audio | implementation | qa | release`.
- Para `ideation`: retorna apenas `creative-director` e `game-designer` (exatamente conforme critério de aceite `RF-03`).

## 3. `gameforge agents help [--phase <fase>] [--json]`
- Exibe guia amigável em português simples explicando os 3 Tiers e o papel prático de cada agente.

## 4. `gameforge install-skills --target <alvo> [--dest <caminho>] [--force] [--project-dir <dir>] [--json]`
- Alvos válidos: `antigravity`, `gemini-cli`, `claude-code`, `codex`, `opencode`, `all`, `custom` (com `--dest`).
- Alvo desconhecido: código `1` listando os alvos suportados.
- Conflito com arquivo editado manualmente sem `--force`: código `1`, preservando a edição do usuário.
- Erro de permissão/I/O: reverte arquivos recém-criados na transação e retorna código `2`.

## 5. `gameforge uninstall-skills [--project-dir <dir>] [--json]`
- Remove estritamente os arquivos registrados em `.gameforge/skills-manifest.json`, limpa diretórios vazios criados pelo GameForge e remove o manifesto, preservando 100% dos skills de terceiros.
