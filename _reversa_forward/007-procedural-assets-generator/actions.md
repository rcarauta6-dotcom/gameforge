# Actions: Gerador Procedural Local de Assets 2D e Áudio (`procedural-assets-generator`)

> Identificador: `007-procedural-assets-generator`
> Data: `2026-12-17`
> Roadmap: `_reversa_forward/007-procedural-assets-generator/roadmap.md`

## Resumo

| Métrica | Valor |
|---------|-------|
| Total de ações | 8 |
| Paralelizáveis (`[//]`) | 4 |
| Maior cadeia de dependência | 5 (`T001 → T004 → T005 → T007 → T008`) |

## Fase 1, Preparação

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T001 | Adicionar `atomic_write_bytes` em `src/gameforge/io_utils.py` para escrita binária atômica | - | `[//]` | `src/gameforge/io_utils.py` | 🟢 | [X] |
| T002 | Adicionar `AssetPresetNotFoundError` em `src/gameforge/errors.py` | - | `[//]` | `src/gameforge/errors.py` | 🟢 | [X] |

## Fase 2, Testes

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T003 | Criar testes unitários validando cabeçalhos/CRC32 de PNG RGBA, WAV PCM via `wave.open`, `generate-pack < 300ms`, proteção sem `--force` e anti path-traversal | T001, T002 | - | `tests/test_assets_gen.py` | 🟢 | [X] |

## Fase 3, Núcleo

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T004 | Implementar `src/gameforge/assets_gen.py` (encoder PNG RGBA puro, sintetizador WAV PCM puro, 6 sprites x 4 paletas, 6 SFX, `generate_asset_pack` e manifesto) | T001, T002 | - | `src/gameforge/assets_gen.py` | 🟢 | [X] |

## Fase 4, Integração

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T005 | Expor subcomandos `gameforge assets list/sprite/sfx/generate-pack` em `src/gameforge/cli.py` | T004 | `[//]` | `src/gameforge/cli.py` | 🟢 | [X] |
| T006 | Atualizar o skill `gameforge-art-pipeline` para orientar geração procedural via `gameforge assets generate-pack` | T004 | `[//]` | `src/gameforge/skills_installer.py` | 🟢 | [X] |
| T007 | Criar testes ponta a ponta via subprocesso para `gameforge assets` | T005 | - | `tests/test_cli_assets.py` | 🟢 | [X] |

## Fase 5, Polimento

| ID | Descrição | Dependências | Paralelismo | Arquivo alvo | Confidência | Status |
|----|-----------|--------------|-------------|--------------|-------------|--------|
| T008 | Rodar suíte completa (`unittest`), validar desempenho `< 300ms` e atualizar `README.md` | T003, T006, T007 | - | `README.md` | 🟢 | [X] |

## Notas de execução

- 2026-12-17: Todas as 8 ações executadas com sucesso; 75/75 testes `unittest` aprovados (incluindo verificação CRC32/zlib de PNGs RGBA, leitura via `wave` de WAVs 16-bit PCM e geração do pack completo `< 300ms`).

## Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-to-do` | reversa |
