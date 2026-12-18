# Roadmap: Gerador Procedural Local de Assets 2D e Áudio (`procedural-assets-generator`)

> Identificador: `007-procedural-assets-generator`
> Data: `2026-12-17`
> Requirements: `_reversa_forward/007-procedural-assets-generator/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

A feature `007-procedural-assets-generator` adiciona `atomic_write_bytes` em `src/gameforge/io_utils.py`, cria `src/gameforge/assets_gen.py` usando 100% biblioteca padrão Python (`struct`, `zlib`, `wave`, `math`, `io`) para codificar sprites pixel art 16x16 escaláveis em PNG RGBA válido (6 presets x 4 paletas) e sintetizar efeitos sonoros WAV 16-bit PCM mono 22050 Hz (6 presets), grava `assets/assets-manifest.json`, expõe `gameforge assets list/sprite/sfx/generate-pack` em `src/gameforge/cli.py` e atualiza o skill `gameforge-art-pipeline` em `src/gameforge/skills_installer.py`.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| Non-destructive (regra do projeto) | Pré-checagem de conflitos antes de gravar, bloqueio sem `--force`, escrita binária atômica (`tempfile` + `os.replace`) e validação anti path-traversal. | respeita |
| `.reversa/principles.md` | Arquivo ausente no projeto atual. | n/a |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | Implementar encoder PNG RGBA 8-bit puro via `struct.pack` + `zlib.compress` + `zlib.crc32` (chunks `IHDR`, `IDAT`, `IEND`). | Zero dependências externas (dispensa Pillow/PIL), < 2ms por sprite e 100% compatível com navegadores, Pygame e Godot 4. | Exigir `pip install pillow`. | 🟢 |
| D-02 | Sintetizar efeitos sonoros WAV 16-bit PCM mono (22050 Hz) via `math.sin` / onda quadrada / ruído pseudoaleatório determinístico com envelope ADSR simples e módulo `wave` da stdlib. | Zero dependências (dispensa NumPy/SciPy), áudio limpo sem clipping e verificável por `wave.open`. | Exigir biblioteca externa ou arquivos binários embutidos em base64. | 🟢 |
| D-03 | Adicionar `atomic_write_bytes` em `src/gameforge/io_utils.py` reaproveitando o padrão `mkstemp` + `fsync` + `os.replace`. | Mantém a mesma garantia de integridade atômica dos arquivos de texto/JSON para arquivos binários `.png` e `.wav`. | Gravar binários com `open(..., "wb")` diretamente. | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| Nenhuma premissa de `[DÚVIDA]` pendente. | `requirements.md#10-lacunas` | n/a |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| `procedural-assets-generator` | `_reversa_sdd/prd.md#4-escopo-in` | componente-novo | Cria `src/gameforge/assets_gen.py`, `atomic_write_bytes` em `io_utils.py` e testes unitários/CLI em `tests/`. |
| `cli.py` e `skills_installer.py` | `_reversa_sdd/addenda/003-studio-agents-registry.md` | contrato-alterado | Expõe `gameforge assets` na CLI e menciona o comando no skill `gameforge-art-pipeline`. |

## 6. Delta no modelo de dados

- Resumo das mudanças: cria `assets/assets-manifest.json` listando todos os sprites PNG (dimensões, paleta, escala) e efeitos WAV (sample rate, duração) gerados; sem quebra de schema em `.gameforge/state.json`.
- Detalhe completo em: `_reversa_forward/007-procedural-assets-generator/data-delta.md`

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| CLI `gameforge assets list/sprite/sfx/generate-pack` | CLI / arquivo | `_reversa_forward/007-procedural-assets-generator/interfaces/cli-assets.md` |

## 8. Plano de migração

n/a — 100% retrocompatível com projetos v1.0/v1.1.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| CRC32 ou cabeçalho PNG incorreto impedir carregamento em engines | alto | baixo | Validar assinatura PNG, `IHDR`, descompressão `zlib` de `IDAT` e CRC32 de todos os chunks diretamente nos testes unitários. |
| Sobrescrita acidental de arte final substituída pelo usuário | alto | médio | Bloquear qualquer escrita sobre arquivo existente sem `--force` (código de saída `1`). |

## 10. Critério de pronto

- [ ] Todas as ações do `actions.md` marcadas `[X]`
- [ ] Todos os testes (Módulos 1–6 + Módulo 7) passando 100% em `unittest`
- [ ] Geração do pacote completo validada em `< 300ms` com cabeçalhos PNG e WAV verificados
- [ ] `legacy-impact.md` e `regression-watch.md` gerados pelo `/reversa-coding`

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-plan` | reversa |
