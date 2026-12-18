# Requirements: Templates, Memória Documental e Validador (`artifact-templates-validator`)

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `artifact-templates-validator` fornece os modelos (templates) padronizados em formato Markdown (`.md`) para todas as 7 fases do GameForge, um validador determinístico local que verifica completude estrutural e ausência de marcadores pendentes antes de avançar de fase, e um gerador automático de resumo compacto de contexto (`docs/game/context-digest.md`). Ele atende o Criador de Jogos Iniciante e os agentes de Inteligência Artificial (IA), impedindo documentação desorganizada, falhas silenciosas de Qualidade (QA) e desperdício da cota diária de tokens.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#4-escopo-in` | Define a memória documental em `.md` e a validação determinística de artefatos por fase (Game Brief, Game Design Document — GDD, protótipo, arte/áudio, features, QA e lançamento). | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona precisa ler documentos claros em português e preservar o contexto do jogo entre sessões curtas com limite diário de tokens. | 🟡 |
| `_reversa_sdd/sdd/artifact-templates-validator.md#6-requisitos-funcionais` | Detalha os 8 templates versionados, inicialização segura sem sobrescrita, validação estrutural, contagem de bugs bloqueantes em QA, checagem de checklist de loja e geração de `context-digest.md`. | 🟡 |
| `_reversa_sdd/sdd/artifact-templates-validator.md#14-open-questions` | Dúvida `OQ-01` esclarecida em `/reversa-clarify`: calcular score 0–100 para `game-brief` e `gdd` exigindo `score >= 80` para `PASS`. | 🟢 |
| `_reversa_sdd/addenda/001-cli-state-engine.md#impacto-por-artefato-da-extracao` | Confirma que o núcleo CLI, a escrita atômica UTF-8 sem BOM, a proteção de caminhos e o `ProjectState` (`state.json`) já existem no Módulo 1 (`001-cli-state-engine`). | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Aprovar documentos curtos, claros e completos em português em cada fase sem deixar de lado itens críticos como controles, testes ou checklist de loja. | Recebe cada documento preenchido a partir do template oficial e vê confirmação clara (`PASS`) antes de seguir para a próxima fase. |
| Agentes de IA do GameForge | Criar artefatos padronizados, corrigir cirurgicamente apenas seções faltantes e consumir um resumo compacto de contexto na Fase 5. | Instancia templates via Interface de Linha de Comando (CLI), executa validação estrutural antes de salvar checkpoint e regenera `context-digest.md` com até 120 linhas. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** O sistema deve embutir 8 templates Markdown oficiais cobrindo as 7 fases do GameForge: `game-brief` (`docs/game/game-brief.md`), `gdd` (`docs/game/gdd.md`), `prototype-report` (`docs/game/prototype-report.md`), `art-audio-plan` (`docs/game/art-audio-plan.md`), `backlog` (`docs/features/backlog.md`), `feature-spec` (`docs/features/<slug>.md`), `qa-report` (`docs/qa/qa-report.md`) e `release-checklist` (`docs/game/release-checklist.md`). 🟡
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#61-requisitos-principais`
   - Tipo: nova
2. **RN-02:** A inicialização de um template nunca sobrescreve um arquivo já existente no projeto, salvo quando explicitamente solicitada com opção de sobrescrita após confirmação do usuário. 🟡
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#11-edge-cases-e-tratamento-de-erros`
   - Tipo: nova
3. **RN-03:** A validação estrutural compara títulos de seção normalizando acentos e caixa (maiúsculas/minúsculas) para evitar falsos negativos, e reprova qualquer artefato que contenha seções obrigatórias ausentes, vazias ou com marcadores pendentes (`TODO:`, `TBD`, placeholders não preenchidos). 🟡
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#61-requisitos-principais`
   - Tipo: nova
4. **RN-04:** Uma seção opcionalmente não aplicável a um jogo minimalista (por exemplo, narrativa longa em um jogo arcade simples) deve ser aceita pelo validador quando preenchida explicitamente no formato `N/A — Justificativa: <motivo curto>`. 🟡
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#63-fluxos-alternativos`
   - Tipo: nova
5. **RN-05:** Na validação de `qa-report.md`, o sistema deve contar bugs com severidade bloqueante (`blocker`) em estado aberto (`open`) e reportar `release_ready = false` sempre que existir ao menos 1 bug bloqueante aberto. 🟡
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#61-requisitos-principais`
   - Tipo: nova
6. **RN-06:** O resumo documental compacto (`docs/game/context-digest.md`) deve consolidar os dados essenciais do projeto (visão, pilares, loop principal, engine escolhida, lista de artefatos e resumo do backlog) respeitando o teto estrito de no máximo 120 linhas para economizar tokens. 🟡
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#7-requisitos-nao-funcionais`
   - Tipo: nova
7. **RN-07:** Para os artefatos `game-brief` (`docs/game/game-brief.md`) e `gdd` (`docs/game/gdd.md`), além da validação estrutural (`PASS`/`FAIL`), o validador deve calcular uma nota determinística de qualidade de `0` a `100` (avaliando completude de seções, densidade mínima de conteúdo e ausência de marcadores pendentes/vagos) e exigir `score >= 80` como critério adicional obrigatório para `PASS`. 🟢
   - Origem no legado: `_reversa_sdd/sdd/artifact-templates-validator.md#14-open-questions`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve disponibilizar e listar (`gameforge template list`) os 8 templates Markdown versionados das 7 fases com tipo, fase correspondente, caminho padrão e descrição curta. | Must | Dado o comando `gameforge template list --json`, então o sistema retorna JSON válido com exatamente 8 templates contendo `type`, `phase`, `default_path` e `description`. | 🟡 |
| RF-02 | O usuário ou agente deve poder instanciar qualquer template no projeto (`gameforge template init <tipo>`) em UTF-8 sem marca de ordem de bytes (BOM) e quebras LF, recusando sobrescrever arquivo já existente sem `--overwrite`. | Must | Dado um projeto sem `docs/game/gdd.md`, quando `gameforge template init gdd` é executado, então o arquivo é criado atomicamente e registrado em `.gameforge/state.json`; uma segunda execução sem `--overwrite` retorna código de saída `1` mantendo o arquivo intacto. | 🟡 |
| RF-03 | O sistema deve validar estruturalmente qualquer artefato (`gameforge validate <caminho> --type <tipo>`) ou todos os artefatos registrados (`gameforge validate --all`), verificando seções obrigatórias (com normalização de acentos/caixa), conteúdo mínimo, marcação `N/A — Justificativa:` e ausência de placeholders pendentes. | Must | Dado um `game-brief.md` sem a seção "Pilares do Jogo" ou contendo `TODO:`, quando `gameforge validate` é executado, então o comando retorna código de saída `1` indicando a seção ausente e a linha do marcador pendente. | 🟡 |
| RF-04 | O sistema deve analisar `qa-report.md` extraindo plano de testes, critérios verificados e contagem de bugs por severidade (`blocker`, `major`, `minor`) e status (`open`, `closed`), informando `open_blockers` e `release_ready`. | Must | Dado um `qa-report.md` com 2 bugs `blocker` em status `open`, quando validado com `--json`, então o relatório retorna `metrics.open_blockers = 2`, `metrics.release_ready = false` e `passed = false`. | 🟡 |
| RF-05 | O sistema deve analisar `release-checklist.md` verificando presença das seções obrigatórias (build executável, telas essenciais de produto e pacote de publicação em loja) e contagem de itens de checklist ainda desmarcados (`[ ]`). | Must | Dado um `release-checklist.md` contendo 3 itens `[ ]` desmarcados, quando validado com `--json`, então o relatório aponta `metrics.unchecked_items = 3` e `passed = false` listando os itens pendentes. | 🟡 |
| RF-06 | O sistema deve gerar automaticamente `docs/game/context-digest.md` (`gameforge digest build`) com teto de no máximo 120 linhas consolidando visão, pilares, mecânicas centrais, engine escolhida e resumo do backlog, registrando o artefato em `.gameforge/state.json`. | Should | Dado um projeto com `game-brief.md`, `gdd.md` e `backlog.md` preenchidos, quando `gameforge digest build` é executado, então `docs/game/context-digest.md` é gerado atomicamente com ≤ 120 linhas e passa a ser selecionado automaticamente por `gameforge context`. | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | A validação determinística de um arquivo Markdown de até 500 quilobytes (KB) deve concluir em menos de 250 milissegundos sem chamadas externas de rede. | `_reversa_sdd/sdd/artifact-templates-validator.md#7-requisitos-nao-funcionais` (RNF-01). | 🟡 |
| Economia de tokens | O documento gerado `docs/game/context-digest.md` deve respeitar limite estrito de ≤ 120 linhas (ou teto configurável por parâmetro `--max-lines`). | `_reversa_sdd/sdd/artifact-templates-validator.md#7-requisitos-nao-funcionais` (RNF-02). | 🟡 |
| Portabilidade | 100% dos templates e artefatos gerados devem ser gravados atomicamente em UTF-8 sem BOM com quebra de linha LF, usando apenas biblioteca padrão da linguagem. | `_reversa_sdd/sdd/artifact-templates-validator.md#7-requisitos-nao-funcionais` (RNF-03) e `_reversa_sdd/addenda/001-cli-state-engine.md`. | 🟢 |
| Usabilidade | 100% das reprovações de validação devem apontar arquivo, seção faltante ou número da linha do placeholder e o motivo exato em português simples. | `_reversa_sdd/sdd/artifact-templates-validator.md#7-requisitos-nao-funcionais` (RNF-04). | 🟡 |
| Segurança | O validador opera estritamente em modo somente leitura sobre arquivos existentes, e todas as escritas (`template init` e `digest build`) respeitam a validação anti travessia de diretórios dentro da raiz do projeto. | `_reversa_sdd/sdd/artifact-templates-validator.md#12-seguranca-e-privacidade`. | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Listar todos os templates oficiais disponíveis (RF-01)
  Dado o CLI do GameForge instalado
  Quando o usuário executa "gameforge template list --json"
  Então a saída padrão contém JSON válido com exatamente 8 templates cobrindo as 7 fases do pipeline
  E retorna código de saída 0

Cenário: Instanciar template de GDD em projeto inicializado sem sobrescrita acidental (RF-02, RN-02)
  Dado um projeto GameForge inicializado sem "docs/game/gdd.md"
  Quando o usuário executa "gameforge template init gdd"
  Então o sistema cria "docs/game/gdd.md" atomicamente em UTF-8 sem BOM e registra "gdd" em ".gameforge/state.json"
  E quando o comando é repetido sem "--overwrite", o sistema mantém o arquivo intacto e retorna código de saída 1

Cenário: Validar artefato completo com variação de acentuação nos títulos (RF-03, RN-03)
  Dado um "docs/game/game-brief.md" preenchido com todas as seções obrigatórias, sem placeholders e com título "## 2. Mecanicas e Pilares" sem acento
  Quando o usuário executa "gameforge validate docs/game/game-brief.md --type game-brief --json"
  Então o sistema retorna passed igual a true e código de saída 0

Cenário: Reprovar artefato com seção ausente ou marcador pendente (RF-03, RN-03)
  Dado um "docs/game/game-brief.md" sem a seção "Pilares do Jogo" e contendo "TODO: definir plataforma" na linha 12
  Quando o usuário executa "gameforge validate docs/game/game-brief.md --type game-brief"
  Então o sistema retorna código de saída 1
  E lista a seção ausente e a linha 12 com o marcador pendente

Cenário: Aceitar seção explicitamente marcada como não aplicável com justificativa (RF-03, RN-04)
  Dado um "docs/game/gdd.md" cuja seção de narrativa contém "N/A — Justificativa: jogo arcade de pontuação sem história"
  Quando o sistema valida o arquivo
  Então o validador aceita a seção como resolvida sem emitir erro de seção vazia

Cenário: Detectar bugs bloqueantes em aberto no relatório de QA (RF-04, RN-05)
  Dado um "docs/qa/qa-report.md" contendo 2 bugs com severidade "blocker" e status "open"
  Quando o sistema executa "gameforge validate docs/qa/qa-report.md --type qa-report --json"
  Então o JSON retorna metrics.open_blockers igual a 2, metrics.release_ready igual a false e passed igual a false

Cenário: Detectar itens desmarcados no checklist de lançamento e loja (RF-05)
  Dado um "docs/game/release-checklist.md" com 3 itens de checklist "[ ]" ainda abertos
  Quando o sistema executa "gameforge validate docs/game/release-checklist.md --type release-checklist --json"
  Então o JSON retorna metrics.unchecked_items igual a 3 e passed igual a false

Cenário: Gerar resumo compacto de contexto dentro do teto de 120 linhas (RF-06, RN-06)
  Dado um projeto com "docs/game/game-brief.md", "docs/game/gdd.md" extenso (300 linhas) e "docs/features/backlog.md" preenchidos
  Quando o usuário executa "gameforge digest build"
  Então o sistema cria "docs/game/context-digest.md" com no máximo 120 linhas e registra "context-digest" em ".gameforge/state.json"

Cenário: Tratar arquivo com codificação inválida sem quebrar com stack trace (EC-01)
  Dado um arquivo "docs/game/gdd.md" contendo bytes inválidos fora de UTF-8
  Quando o usuário executa "gameforge validate docs/game/gdd.md --type gdd"
  Então o sistema retorna código de saída 2 com mensagem amigável indicando problema de codificação UTF-8
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 e RF-02 (Catálogo e inicialização segura dos 8 templates) | Must | Padroniza a saída documental de todas as 7 fases e previne perda acidental de trabalho. |
| RF-03 (Validador estrutural determinístico com normalização) | Must | Base obrigatória para os gates de qualidade entre fases do orquestrador. |
| RF-04 e RF-05 (Regras específicas de QA blockers e checklist de lançamento/loja) | Must | Garante que jogos com defeitos críticos ou sem pacote de loja não sejam dados como prontos. |
| RF-06 (Gerador automático de `context-digest.md` ≤ 120 linhas) | Should | Reduz diretamente o consumo de tokens na Fase 5 integrando-se nativamente ao `gameforge context` do Módulo 1. |

## 9. Esclarecimentos

### Sessão 2026-12-17

- **Q:** Sobre `RN-07`: o validador `gameforge validate` deve incluir uma nota numérica (0 a 100) além de `PASS`/`FAIL`?
  **R:** Sim — calcular nota 0–100 (além de `PASS`/`FAIL`) para `game-brief.md` e `gdd.md`, estilo `spec_scorer` do Reversa, exigindo `score >= 80` para `PASS`.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para o módulo `artifact-templates-validator` | reversa |
| 2026-12-17 | Dúvida `RN-07` esclarecida via `/reversa-clarify` (score 0–100 com mínimo >= 80 para `game-brief` e `gdd`) | reversa-clarify |
