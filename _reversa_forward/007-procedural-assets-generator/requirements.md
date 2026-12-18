# Requirements: Gerador Procedural Local de Assets 2D e Áudio (`procedural-assets-generator`)

> Identificador: `007-procedural-assets-generator`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `procedural-assets-generator` (v1.2) adiciona o comando `gameforge assets` para gerar localmente, sem dependências externas nem ferramentas pagas, sprites 2D reais no formato Portable Network Graphics (PNG) com canal de transparência (RGBA) em pixel art e efeitos sonoros reais no formato Waveform Audio File Format (WAV) em Modulação por Código de Pulso (PCM) de 16 bits. Ele resolve a principal barreira da Fase 4 (`/art-pipeline`) para o Criador de Jogos Iniciante, entregando assets utilizáveis imediatamente em HTML5, Pygame e Godot 4.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/ideation.md#premissas-a-validar` | Premissa crítica nº 1: validar que o sistema consegue gerar código e assets funcionais sem o usuário saber programar nem depender de ferramentas pagas. | 🟡 |
| `_reversa_sdd/prd.md#4-escopo-in` e `#5-nao-objetivos-out` | Define a Fase 4 (`/art-pipeline`) priorizando assets 2D e áudio procedurais/gratuitos sem ferramentas pagas de geração. | 🟡 |
| `_reversa_sdd/addenda/001-cli-state-engine.md` | Confirma runtime Python 3.10+ biblioteca padrão pura, escrita atômica e proteção anti travessia de diretórios. | 🟢 |
| `_reversa_sdd/addenda/003-studio-agents-registry.md` | Confirma o skill `gameforge-art-pipeline` que orienta o usuário na Fase 4. | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Obter sprites 2D nítidos (personagem, inimigo, item, bloco, coração, portal) e efeitos sonoros reais (pulo, moeda, dano, vitória, clique, laser) em segundos sem saber desenhar ou compor. | Executa `gameforge assets generate-pack --palette retro` na Fase 4 e recebe os arquivos `.png` e `.wav` organizados em `assets/sprites/` e `assets/audio/` com manifesto JSON. |
| Art Director / 2D Artist / Sound Designer (agentes de IA) | Gerar pacotes coesos com paleta consistente ou assets individuais sob demanda sem desperdiçar tokens descrevendo binários. | Chama `gameforge assets sprite <preset>` ou `gameforge assets sfx <preset>` via Interface de Linha de Comando (CLI) com `--json`. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** 100% da geração de imagens PNG (RGBA 8-bit com transparência) e áudios WAV (16-bit PCM mono 22050 Hz) deve rodar localmente usando exclusivamente a biblioteca padrão da linguagem (zero bibliotecas externas de imagem ou áudio). 🟢
   - Origem no legado: `_reversa_sdd/prd.md#6-restricoes`
   - Tipo: nova
2. **RN-02:** O catálogo de sprites 2D contém pelo menos 6 presets essenciais (`player`, `enemy`, `collectible`, `tile`, `heart`, `portal`), renderizáveis em múltiplas paletas de cores (`retro`, `neon`, `forest`, `dungeon`) e fator de escala inteiro (`1` a `16`, padrão `4`, gerando imagens 32x32 ou 64x64 nítidas em pixel art). 🟢
   - Origem no legado: `_reversa_sdd/prd.md#4-escopo-in`
   - Tipo: nova
3. **RN-03:** O catálogo de efeitos sonoros (SFX) contém pelo menos 6 presets essenciais (`jump`, `coin`, `hit`, `victory`, `click`, `laser`) sintetizados deterministicamente com amplitude normalizada para evitar distorção (clipping). 🟢
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md` (Sound Designer)
   - Tipo: nova
4. **RN-04:** A geração nunca sobrescreve assets pré-existentes sem a flag explícita `--force`, grava todos os arquivos binários atomicamente dentro de `assets/sprites/` e `assets/audio/` e mantém o manifesto `assets/assets-manifest.json` atualizado. 🟢
   - Origem no legado: `_reversa_sdd/addenda/006-starter-scaffolding.md`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve listar presets disponíveis de sprites, paletas e efeitos sonoros (`gameforge assets list [--json]`). | Must | Dado `gameforge assets list --json`, então retorna JSON válido com `sprites` (>= 6 presets), `palettes` (>= 4 paletas) e `sfx` (>= 6 efeitos). | 🟢 |
| RF-02 | O usuário ou agente deve poder gerar um sprite 2D PNG RGBA (`gameforge assets sprite <preset> [--palette <paleta>] [--scale <1..16>] [--output <caminho>] [--force] [--json]`). | Must | Dado `gameforge assets sprite player --palette retro --scale 4`, então `assets/sprites/player.png` é gravado atomicamente começando com assinatura PNG válida (`\x89PNG\r\n\x1a\n`) e dimensões exatas `width == 16 * 4` e `height == 16 * 4`. | 🟢 |
| RF-03 | O usuário ou agente deve poder gerar um efeito sonoro WAV 16-bit PCM (`gameforge assets sfx <preset> [--output <caminho>] [--force] [--json]`). | Must | Dado `gameforge assets sfx jump`, então `assets/audio/jump.wav` é gravado atomicamente com cabeçalho RIFF/WAVE válido, 1 canal, 16-bit PCM, taxa 22050 Hz e duração > 0 segundos. | 🟢 |
| RF-04 | O usuário deve poder gerar um pacote completo de assets da Fase 4 com um único comando (`gameforge assets generate-pack [--palette <paleta>] [--scale <1..16>] [--force] [--json]`), criando todos os sprites e efeitos sonoros essenciais e atualizando `assets/assets-manifest.json` + checkpoint. | Must | Dado um projeto inicializado, quando `gameforge assets generate-pack --palette neon --json` é executado, então 6 arquivos `.png`, 6 arquivos `.wav` e `assets/assets-manifest.json` existem e passam na validação de cabeçalho binário. | 🟢 |
| RF-05 | O sistema deve proteger assets pré-existentes contra sobrescrita silenciosa (código `1` sem `--force`) e atualizar o skill `gameforge-art-pipeline` para orientar o uso de `gameforge assets generate-pack`. | Must | Dado `assets/sprites/player.png` já existente, quando `gameforge assets sprite player` roda sem `--force`, então preserva o arquivo original intacto e retorna código de saída `1`. | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | A geração do pacote completo (6 PNGs + 6 WAVs + manifesto) deve concluir em menos de 300 milissegundos sem dependências externas. | Mantém fluidez no computador doméstico do iniciante. | 🟢 |
| Integridade binária | 100% dos arquivos PNG gerados devem ter chunks `IHDR`, `IDAT` e `IEND` com CRC32 válidos, e 100% dos arquivos WAV devem ser legíveis pelo leitor padrão `wave`. | Garante compatibilidade imediata em navegadores, Pygame e Godot 4. | 🟢 |
| Segurança | Todos os caminhos de `--output` devem ser validados contra travessia de diretórios fora da raiz do projeto e escritos atomicamente. | Consistência com `_reversa_sdd/addenda/001-cli-state-engine.md`. | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Listar presets de sprites, paletas e efeitos sonoros (RF-01)
  Dado o CLI do GameForge instalado
  Quando o usuário executa "gameforge assets list --json"
  Então a saída retorna JSON válido com 6 sprites, 4 paletas e 6 efeitos sonoros

Cenário: Gerar sprite PNG RGBA válido com escala configurada (RF-02, RN-02)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge assets sprite player --palette neon --scale 4 --json"
  Então "assets/sprites/player.png" é criado com assinatura PNG válida e dimensão 64x64 pixels

Cenário: Gerar efeito sonoro WAV 16-bit PCM legível (RF-03, RN-03)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge assets sfx coin --json"
  Então "assets/audio/coin.wav" é criado como arquivo WAV mono 16-bit 22050 Hz com frames > 0

Cenário: Gerar pacote completo da Fase 4 com manifesto e checkpoint (RF-04)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge assets generate-pack --palette forest --json"
  Então 6 sprites PNG, 6 efeitos WAV e "assets/assets-manifest.json" são criados em menos de 300ms
  E um checkpoint é salvo em ".gameforge/checkpoints/"

Cenário: Proteger asset pré-existente sem --force (RF-05, RN-04)
  Dado um projeto onde "assets/sprites/player.png" já existe com arte customizada do usuário
  Quando o usuário executa "gameforge assets sprite player" sem "--force"
  Então o arquivo original permanece inalterado e o comando retorna código de saída 1
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01, RF-02, RF-03 (Encoder PNG RGBA puro + sintetizador WAV PCM puro + catálogo) | Must | Entrega assets reais sem dependências externas nem ferramentas pagas. |
| RF-04 e RF-05 (`generate-pack`, manifesto, proteção contra sobrescrita e atualização do skill) | Must | Torna a Fase 4 utilizável com 1 comando para o Criador de Jogos Iniciante. |

## 9. Esclarecimentos

> Nenhuma dúvida `[DÚVIDA]` aberta; escopo 100% fechado com base no PRD e nos adendos 001–006.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para a feature v1.2 `procedural-assets-generator` | reversa |
