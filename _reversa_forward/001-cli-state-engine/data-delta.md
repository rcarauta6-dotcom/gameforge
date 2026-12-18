# Data Delta: `cli-state-engine`

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`
> Origem: `_reversa_sdd/sdd/cli-state-engine.md#9-modelo-de-dados` e `_reversa_forward/001-cli-state-engine/requirements.md#4`

## 1. Estrutura de diretórios criada em um projeto GameForge

```text
<project_root>/
  .gameforge/
    state.json
    checkpoints/
      cp-YYYYMMDD-HHMMSS-NNN.json
      backup-YYYYMMDD-HHMMSS-NNN.json
  docs/
    game/
    features/
    qa/
```

## 2. Entidade `ProjectState` (`.gameforge/state.json`)

| Campo | Tipo | Obrigatório | Default na criação | Descrição |
|-------|------|-------------|--------------------|-----------|
| `schema_version` | `string` | Sim | `"1.0"` | Versão do contrato JSON para futuras migrações controladas. |
| `project_name` | `string` | Sim | `<nome informado>` | Nome legível do projeto de jogo. |
| `created_at` | `string` | Sim | `<ISO 8601>` | Timestamp de criação do projeto. |
| `updated_at` | `string` | Sim | `<ISO 8601>` | Timestamp da última modificação de estado. |
| `current_phase` | `string` | Sim | `"ideation"` | Um de: `ideation`, `design`, `prototype`, `art_audio`, `implementation`, `qa`, `release`, `completed`. |
| `phase_status` | `string` | Sim | `"not_started"` | Um de: `not_started`, `in_progress`, `paused`, `completed`. |
| `active_feature` | `string \| null` | Sim | `null` | Slug kebab-case da feature ativa na Fase 5 (`implementation`). |
| `selected_engine` | `string \| null` | Sim | `null` | Identificador da engine escolhida pelo Technical Director (populado no módulo 4). |
| `completed_phases` | `array[string]` | Sim | `[]` | Lista ordenada de fases concluídas (sem duplicatas). |
| `artifacts` | `object (string -> string)` | Sim | `{}` | Mapa de nome lógico (ex.: `"game-brief"`, `"gdd"`) para caminho relativo seguro dentro do projeto. |
| `last_checkpoint_id` | `string \| null` | Sim | `null` | Identificador do último checkpoint regular ou restaurado. |

## 3. Entidade `CheckpointSnapshot` (`.gameforge/checkpoints/<id>.json`)

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| `checkpoint_id` | `string` | Sim | ID único: `cp-YYYYMMDD-HHMMSS-NNN` (regular) ou `backup-YYYYMMDD-HHMMSS-NNN` (backup pré-rollback). |
| `kind` | `string` | Sim | `"regular"` ou `"rollback_backup"`. |
| `timestamp` | `string` | Sim | Carimbo de data/hora ISO 8601 com fuso horário. |
| `phase` | `string` | Sim | Fase registrada no momento do snapshot. |
| `feature` | `string \| null` | Sim | Feature ativa no momento do snapshot. |
| `summary` | `string` | Sim | Resumo legível do passo concluído ou motivo do backup. |
| `state_snapshot` | `ProjectState` | Sim | Cópia completa e imutável de `ProjectState` no momento do checkpoint. |

## 4. Política de retenção (`RN-07`)

- Checkpoints com `kind == "regular"` (ou prefixo `cp-`): manter no máximo os **50 mais recentes** ordenados por timestamp/ID; ao ultrapassar 50, remover apenas os excedentes mais antigos.
- Snapshots com `kind == "rollback_backup"` (ou prefixo `backup-`): **nunca removidos** pela rotação automática.

## 5. Regras de segurança de caminho

- Todos os caminhos em `artifacts` devem ser relativos à raiz do projeto (`project_root`), sem `..` que escape da raiz (validado via `Path.resolve().is_relative_to(project_root.resolve())`).
- Nenhuma credencial, senha ou chave de API é aceita ou persistida no schema.
