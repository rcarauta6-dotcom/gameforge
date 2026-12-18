# Interface Contract: CLI `gameforge` (`cli-state-engine`)

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`
> Tipo: Interface de Linha de Comando (CLI) + saída JSON opcional (`--json`)

## 1. Opções globais e códigos de saída

- `--project-dir <caminho>` (opcional, padrão: diretório atual `.`): raiz do projeto de jogo alvo.
- `--json` (opcional nos comandos de leitura e operações suportadas): imprime exclusivamente JSON válido em `stdout`.

| Código de saída | Significado | Exemplos |
|-----------------|-------------|----------|
| `0` | Sucesso | `init`, `status`, `context`, `checkpoint save/list`, `rollback` concluídos |
| `1` | Erro de uso, estado ou regra de negócio | Projeto não encontrado, projeto já existente no `init`, checkpoint inexistente no `rollback`, `state.json` corrompido |
| `2` | Erro de E/S ou permissão de disco | Diretório sem permissão de escrita, falha ao salvar arquivo temporário, tentativa de path traversal |
| `3` | Erro de ambiente/runtime | Versão Python < 3.10 ou diretório raiz inacessível |

## 2. Comandos

### 2.1 `gameforge init <nome>`
- **Objetivo (`RF-01`, `RN-03`):** cria `.gameforge/state.json`, `.gameforge/checkpoints/`, `docs/game/`, `docs/features/` e `docs/qa/`.
- **Idempotência / Proteção:** se `.gameforge/state.json` já existir, NÃO sobrescreve; retorna código `1` orientando executar `gameforge status` ou `gameforge resume`.
- **Saída `--json`:** objeto `ProjectState` recém-criado + `next_command: "/start"`.

### 2.2 `gameforge status` / `gameforge resume`
- **Objetivo (`RF-03`, `RF-06`):** exibe fase atual, progresso (`N/7`), status da fase, feature ativa, último checkpoint e próximo comando recomendado.
- **Estado vazio:** fora de um projeto GameForge, retorna código `1` sugerindo `gameforge init <nome>`.
- **Estado corrompido (`EC-01`):** se `.gameforge/state.json` for JSON inválido, NÃO sobrescreve o arquivo; inspeciona `.gameforge/checkpoints/`, indica o último snapshot válido disponível e sugere `gameforge rollback <id>` (código `1`).
- **Payload `--json`:**
  ```json
  {
    "project_name": "aventura-2d",
    "current_phase": "design",
    "phase_status": "in_progress",
    "active_feature": null,
    "completed_phases_count": 1,
    "total_phases": 7,
    "last_checkpoint_id": "cp-20261217-223000-001",
    "next_command": "/design-gdd",
    "state": { "...": "..." }
  }
  ```

### 2.3 `gameforge checkpoint save`
- **Flags:**
  - `--summary "<texto>"` (obrigatória)
  - `--phase <fase>` (opcional; padrão mantém `current_phase`)
  - `--status <not_started|in_progress|paused|completed>` (opcional; quando `completed`, inclui a fase em `completed_phases` e avança `current_phase` para a próxima fase se houver)
  - `--feature <slug>` (opcional; atualiza `active_feature`, ou `"none"` para limpar)
  - `--artifact <nome>=<caminho_relativo>` (repetível; valida caminho seguro dentro do projeto e registra em `artifacts`)
- **Comportamento (`RF-02`, `RN-07`):** atualiza `state.json` atomicamente, cria snapshot regular em `.gameforge/checkpoints/cp-...json` e aplica rotação mantendo os últimos 50 regulares (preservando todos os `backup-...json`).

### 2.4 `gameforge checkpoint list`
- **Objetivo (`RF-02`, `RF-06`):** lista snapshots regulares e backups de rollback em ordem cronológica reversa (mais recente primeiro).
- **Payload `--json`:** `{"checkpoints": [{ "checkpoint_id", "kind", "timestamp", "phase", "feature", "summary" }]}`.

### 2.5 `gameforge context`
- **Objetivo (`RF-04`, `RN-04`, `EC-03`):** monta o manifesto mínimo de arquivos `.md` essenciais para a fase/feature ativa (≤ 4 `.md` na Fase 5), calculando `chars`, `estimated_tokens` e sinalizando artefatos registrados ausentes como `status: "MISSING"` com `regenerate_command`.
- **Payload `--json`:**
  ```json
  {
    "phase": "implementation",
    "active_feature": "movimento-jogador",
    "files": [
      {
        "logical_name": "game-brief",
        "path": "docs/game/game-brief.md",
        "status": "OK",
        "chars": 1200,
        "estimated_tokens": 300
      }
    ],
    "missing_files": [],
    "total_files": 4,
    "total_chars": 4800,
    "total_estimated_tokens": 1200
  }
  ```

### 2.6 `gameforge rollback <checkpoint-id>`
- **Objetivo (`RF-05`, `RN-05`):** se `state.json` atual for válido, salva previamente um snapshot `backup-YYYYMMDD-HHMMSS-NNN.json` (`kind = "rollback_backup"`) em `.gameforge/checkpoints/`; em seguida restaura `state.json` atomicamente com o `state_snapshot` do `<checkpoint-id>` solicitado.
- **Recuperação de corrupção (`EC-01`):** caso `state.json` atual esteja corrompido, guarda cópia bruta `.gameforge/checkpoints/corrupted-state-<timestamp>.raw` antes de restaurar o snapshot válido escolhido.
- **Erro:** se `<checkpoint-id>` não existir ou estiver corrompido, retorna código `1` sem alterar `state.json`.
