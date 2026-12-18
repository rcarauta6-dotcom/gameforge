# Spec: artifact-templates-validator (Templates, Memória Documental e Validador)

> Selo 🟡 PLANEJADO em todos os itens desta especificação.

**Versão:** 1.0
**Status:** Rascunho
**Autor:** reversa-spec-sdd
**Data:** 2026-12-17
**Reviewers:** Reanto

---

## 1. Resumo

🟡 O componente `artifact-templates-validator` fornece os templates padronizados em Markdown de cada fase do GameForge (`game-brief.md`, `gdd.md`, `prototype-report.md`, `art-audio-plan.md`, specs de feature, `qa-report.md` e `release-checklist.md`) e o validador determinístico em Python que verifica completude, estrutura e ausência de lacunas críticas antes de liberar a transição de fase.

---

## 2. Contexto e Motivação

**Problema:**
🟡 Sem templates estruturados e validação automática dos documentos gerados pela IA, os arquivos `.md` crescem de maneira desorganizada, deixam seções críticas em branco (como controles, critérios de QA ou checklist de loja) e falham em manter o contexto confiável para as sessões seguintes.

**Evidências:**
🟡 Uma das 3 premissas críticas do `_reversa_sdd/ideation.md` é justamente manter uma documentação forte à medida que o projeto cresce para preservar o contexto da IA entre sessões curtas com limite de tokens.

**Por que agora:**
🟡 A qualidade dos artefatos `.md` é o contrato de comunicação entre todos os 3 Tiers de agentes; validar esses documentos de forma determinística antes de avançar evita propagar defeitos para código, assets e QA.

---

## 3. Goals (Objetivos)

- [ ] 🟡 G-01: Fornecer templates Markdown enxutos e completos para todos os artefatos obrigatórios das 7 fases do GameForge.
- [ ] 🟡 G-02: Implementar um validador determinístico em Python (`gameforge validate`) que verifica seções obrigatórias, ausência de placeholders não preenchidos e critérios mínimos de qualidade de cada artefato.
- [ ] 🟡 G-03: Gerar resumos compactos (`summary` / índice documental) a partir dos artefatos validados para alimentar a janela de contexto da IA em fases posteriores sem estourar tokens.
- [ ] 🟡 G-04: Garantir que o checklist de lançamento (Fase 7) inclua verificações práticas de build, telas essenciais ("game feel", menus, save/load, opções) e itens de publicação em loja (capa, screenshots, descrição).

**Métricas de sucesso:**
| Métrica | Baseline atual | Target | Prazo |
|---------|---------------|--------|-------|
| 🟡 Cobertura de templates para as 7 fases do pipeline | 🟡 0 templates padronizados | 🟡 100% das 7 fases cobertas com template + regras de validação | 🟡 Na entrega da v1 |
| 🟡 Tempo de execução da validação de artefatos | 🟡 Revisão manual incerta | 🟡 < 250ms por arquivo validado | 🟡 Na entrega da v1 |
| 🟡 Artefatos com placeholders esquecidos passando de fase | 🟡 Frequente em prompts soltos | 🟡 0% de placeholders obrigatórios não preenchidos aprovados no gate | 🟡 Na entrega da v1 |

---

## 4. Non-Goals (Fora do Escopo)

- 🟡 NG-01: Exportação automática para formatos proprietários como PDF estilizado, DOCX, Confluence ou Notion na v1 — todos os artefatos são Markdown puro versionável em Git.
- 🟡 NG-02: Validação semântica por chamada paga a API externa de LLM — o validador da v1 é 100% local e determinístico em Python.
- 🟡 NG-03: Geração automática de site HTML interativo de documentação (similar ao Reversa Docs) — poderá ser considerado em versões posteriores após a v1.

---

## 5. Usuários e Personas

**Usuário primário:** 🟡 Criador de Jogos Iniciante (ver `_reversa_sdd/personas.md`): lê documentos organizados em português claro para aprovar o rumo do jogo sem precisar decifrar termos técnicos obscuros.
**Usuário secundário:** 🟡 Agentes do GameForge (Game Designer, Lead Programmer, QA Lead, Release Manager) que geram e consomem artefatos `.md` padronizados entre sessões.

**Jornada atual (sem a feature):**
🟡 1. A IA escreve um GDD gigante em formato livre, esquecendo controles, condição de vitória ou lista de assets.
🟡 2. Na etapa de código, a IA não encontra as regras definidas antes e inventa mecânicas diferentes.
🟡 3. Na hora de publicar, faltam tela de pausa, ícone, descrição de loja e testes de regressão.

**Jornada futura (com a feature):**
🟡 1. Em cada fase, o sistema gera o rascunho inicial a partir do template oficial (`gameforge template render <tipo>`).
🟡 2. O agente preenche o artefato com o usuário e executa `gameforge validate <arquivo>` antes de fechar a fase.
🟡 3. O validador aprova o documento (ou aponta exatamente qual seção falta) e atualiza o resumo compacto de contexto para as próximas sessões.

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| 🟡 RF-01 | 🟡 O sistema deve embutir templates Markdown versionados para os 7 artefatos-chave do pipeline: `game-brief.md` (Fase 1), `gdd.md` (Fase 2), `prototype-report.md` (Fase 3), `art-audio-plan.md` (Fase 4), `feature-spec.md` e `backlog.md` (Fase 5), `qa-report.md` (Fase 6) e `release-checklist.md` (Fase 7). | Must | 🟡 Dado o comando `gameforge template list`, então o sistema lista todos os 8 templates disponíveis com fase correspondente e descrição curta. |
| 🟡 RF-02 | 🟡 O usuário ou agente deve poder instanciar qualquer template no caminho padronizado do projeto (`gameforge template init <tipo>`) sem sobrescrever arquivos existentes sem confirmação explícita. | Must | 🟡 Dado um projeto sem `gdd.md`, quando `gameforge template init gdd` é executado, então `docs/game/gdd.md` é criado em UTF-8 sem BOM com todas as seções obrigatórias. |
| 🟡 RF-03 | 🟡 O sistema deve validar estruturalmente cada artefato (`gameforge validate <caminho> --type <tipo>`) verificando presença de todas as seções obrigatórias, conteúdo mínimo por seção e ausência de marcadores de preenchimento pendente (`TODO:`, `TBD`, placeholders). | Must | 🟡 Dado um `game-brief.md` sem a seção "Pilares do Jogo" ou contendo placeholder pendente, quando `gameforge validate` é executado, então retorna código de saída `1` listando exatamente a seção ausente e a linha do placeholder. |
| 🟡 RF-04 | 🟡 O sistema deve validar no `qa-report.md` a presença obrigatória do plano de testes, critérios de aceitação verificados e tabela de bugs com severidade (`blocker`, `major`, `minor`), reportando a contagem de bugs `blocker` em aberto para o gate da Fase 7. | Must | 🟡 Dado um `qa-report.md` com 2 bugs `blocker` em status `open`, quando `gameforge validate docs/qa/qa-report.md --type qa-report --json` é executado, então o JSON reporta `open_blockers = 2` e `release_ready = false`. |
| 🟡 RF-05 | 🟡 O sistema deve validar no `release-checklist.md` a cobertura de itens de build executável, telas essenciais de produto (menu inicial, pausa, configurações, save/load quando aplicável) e pacote de publicação em loja (título, sinopse, capa, screenshots, guia pós-lançamento). | Must | 🟡 Dado um `release-checklist.md` com itens obrigatórios desmarcados (`[ ]`), quando validado, então o sistema lista todos os itens pendentes antes de marcar o projeto como `completed`. |
| 🟡 RF-06 | 🟡 O sistema deve gerar automaticamente um resumo documental compacto (`docs/game/context-digest.md` com limite configurável de linhas) consolidando os pontos-chave de `game-brief.md`, `gdd.md`, engine escolhida e progresso de features para consumo econômico de tokens. | Should | 🟡 Dado um projeto na Fase 5 com `game-brief.md` e `gdd.md` validados, quando `gameforge digest build` é executado, então `docs/game/context-digest.md` é gerado com ≤ 120 linhas contendo visão, loop principal, engine, lista de assets e status do backlog. |

### 6.2 Fluxo Principal (Happy Path)

1. 🟡 Ao entrar em uma fase do pipeline, o agente executa `gameforge template init <tipo>` para criar o esqueleto oficial do artefato.
2. 🟡 O agente conduz as perguntas necessárias com o usuário e preenche todas as seções do arquivo `.md`.
3. 🟡 Antes de salvar o checkpoint de conclusão da fase, o agente executa `gameforge validate <caminho> --type <tipo>`.
4. 🟡 O sistema verifica todas as seções obrigatórias, confirma ausência de lacunas críticas e retorna status `PASS`.
5. 🟡 O sistema atualiza o resumo compacto `docs/game/context-digest.md` e libera o avanço para o `pipeline-orchestrator`.

### 6.3 Fluxos Alternativos

**Fluxo Alternativo A — Artefato reprovado na validação:**
1. 🟡 O validador identifica seções obrigatórias vazias ou placeholders esquecidos no `gdd.md`.
2. 🟡 O sistema retorna lista enumerada de correções necessárias; o agente corrige apenas as seções apontadas e reexecuta `gameforge validate` até obter `PASS`.

**Fluxo Alternativo B — Marcação explícita de seção não aplicável:**
1. 🟡 Em um jogo 2D minimalista (ex.: arcade sem história longa), o usuário decide não ter diálogos complexos.
2. 🟡 O agente preenche a seção de narrativa com `N/A — Justificativa: <motivo curto>` e o validador aceita o campo como conscientemente resolvido sem bloquear a fase.

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| 🟡 RNF-01 | 🟡 Velocidade de validação | 🟡 < 250ms por documento `.md` de até 500 KB | 🟡 Uso puro de regex/parser leve em Python padrão |
| 🟡 RNF-02 | 🟡 Teto de tamanho do resumo de contexto | 🟡 ≤ 120 linhas em `docs/game/context-digest.md` | 🟡 Otimiza consumo de tokens em sessões futuras |
| 🟡 RNF-03 | 🟡 Codificação padronizada | 🟡 100% UTF-8 sem BOM com quebra de linha LF | 🟡 Compatibilidade total entre Linux, Windows e macOS |
| 🟡 RNF-04 | 🟡 Mensagens acionáveis | 🟡 100% das falhas de validação apontam arquivo, seção e motivo exato | 🟡 Permite correção cirúrgica pela IA sem reescrever o arquivo inteiro |

---

## 8. Design e Interface

**Componentes afetados:** 🟡 Subcomandos `gameforge template`, `gameforge validate`, `gameforge digest` e pasta `docs/` dentro do projeto de jogo do usuário.

**Comportamento esperado:**
🟡 Saída tabular limpa no terminal com status (`PASS` ou `FAIL`) e suporte a `--json` para leitura determinística pelo orquestrador e pelos agentes.

**Estados da UI (Terminal):**
- 🟡 Estado vazio: quando um artefato ainda não existe, o validador reporta `MISSING` e indica o comando `gameforge template init <tipo>`.
- 🟡 Estado de carregamento: validação em lote (`gameforge validate --all`) imprime cada arquivo verificado em linha dedicada.
- 🟡 Estado de erro: destaca em lista numerada as seções faltantes, placeholders encontrados ou bugs `blocker` em aberto.
- 🟡 Estado de sucesso: imprime `PASS`, contagem de seções verificadas e caminho do digest atualizado.

---

## 9. Modelo de Dados

**Entidades novas ou modificadas:**

```
ArtifactValidationReport (saída CLI --json) {
  file_path: string
  artifact_type: string         // game-brief | gdd | prototype-report | art-audio-plan | feature-spec | qa-report | release-checklist
  passed: bool
  missing_sections: array de string
  unfilled_placeholders: array de objetos // {line: int, text: string}
  warnings: array de string
  metrics: mapa string -> int    // ex: open_blockers, unchecked_items
}
```

**Migrações necessárias:** 🟡 Não (estrutura greenfield).

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| 🟡 `cli-state-engine` | 🟡 Obrigatória | 🟡 Necessária para registrar caminhos dos artefatos validados no `state.json`. |
| 🟡 `pipeline-orchestrator` | 🟡 Consumidor direto | 🟡 Consome o resultado do validador para aprovar ou bloquear gates entre fases. |
| 🟡 Biblioteca padrão Python (`re`, `pathlib`, `json`) | 🟡 Obrigatória | 🟡 Sem Python 3.10+, os validadores não executam. |

---

## 11. Edge Cases e Tratamento de Erros

| Cenário | Trigger | Comportamento esperado |
|---------|---------|----------------------|
| 🟡 EC-01: Arquivo Markdown com codificação incorreta ou caracteres binários | 🟡 Usuário ou ferramenta salva arquivo em Latin-1 ou corrompido | 🟡 O validador captura erro de decodificação UTF-8, retorna código `2` e informa o caminho exato e como converter o arquivo para UTF-8. |
| 🟡 EC-02: Títulos de seção com pequenas variações de acentuação ou maiúsculas | 🟡 Agente escreve `## 2. Mecanicas` em vez de `## 2. Mecânicas` | 🟡 O validador normaliza acentos e caixa ao casar cabeçalhos obrigatórios, evitando falsos negativos por variação ortográfica mínima. |
| 🟡 EC-03: Tentativa de inicializar template sobre arquivo já preenchido | 🟡 Agente executa `gameforge template init gdd` quando `docs/game/gdd.md` já existe | 🟡 O sistema bloqueia a sobrescrita por padrão, preserva o arquivo existente e exige flag explícita `--overwrite` após confirmação humana. |
| 🟡 EC-04: Falha de leitura ou timeout em arquivo hospedado em diretório sincronizado indisponível | 🟡 Sistema de arquivos externo (ex.: pasta em nuvem desconectada) retorna erro de I/O | 🟡 O validador encerra com código `3`, registra erro claro de leitura de I/O sem alterar nenhum arquivo nem marcar a fase como aprovada. |

---

## 12. Segurança e Privacidade

- 🟡 **Autenticação:** Não aplicável (validação local de documentos Markdown).
- 🟡 **Autorização:** O validador opera em modo somente leitura sobre artefatos existentes; `template init` e `digest build` escrevem apenas dentro de `docs/` no workspace do projeto.
- 🟡 **Dados sensíveis:** Nenhum dado sensível ou segredo é esperado nos templates de documentação de jogos.
- 🟡 **Auditoria:** Cada artefato gerado traz rodapé com data ISO 8601, fase e agente autor.

---

## 13. Plano de Rollout

- 🟡 **Estratégia:** Empacotamento de todos os templates e validadores na v1.0 com suíte de testes unitários contendo exemplos válidos e inválidos de cada artefato.
- 🟡 **Como reverter (rollback):** Desativar validação estrita via flag de diagnóstico não-padrão ou reverter pacote; os arquivos `.md` existentes permanecem 100% intactos.
- 🟡 **Monitoramento pós-deploy:** Medir quantas vezes cada template falha na primeira validação durante o jogo piloto para refinar a clareza das instruções nos templates.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| 🟡 OQ-01 | 🟡 ⚠️ ABERTO: Além de `PASS`/`FAIL`, o validador deve atribuir uma nota numérica (0 a 100, similar ao `spec_scorer.py` do Reversa) para `game-brief.md` e `gdd.md`? | 🟡 Baixo | 🟡 Reanto | 🟡 Antes do `/reversa-plan` |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|---------|
| 🟡 Validação determinística local em Python (regex + regras estruturais) | 🟡 Usar apenas revisão subjetiva de LLM | 🟡 Zero custo de tokens para checar completude estrutural e comportamento 100% reproduzível entre diferentes assistentes de IA. |
| 🟡 Geração de `context-digest.md` limitado a ≤ 120 linhas | 🟡 Reenviar o `gdd.md` inteiro em toda sessão | 🟡 Economiza diretamente a cota diária de tokens do usuário iniciante nas sessões da Fase 5. |

---

## Apêndice

### Referências
- 🟡 `_reversa_sdd/prd.md`
- 🟡 `_reversa_sdd/personas.md`
- 🟡 `_reversa_sdd/ideation.md`

### Histórico de Revisões
| Versão | Data | Autor | Mudanças |
|--------|------|-------|---------|
| 1.0 | 2026-12-17 | reversa-spec-sdd | Criação inicial |

---

## Relatório de Avaliação Automática (spec_scorer.py)

```text
============================================================
  SPEC QUALITY REPORT
  Arquivo: /home/renato/Downloads/desenvolvimento/projetos/gemini/_reversa_sdd/sdd/artifact-templates-validator.md
============================================================

  SCORE TOTAL: 100.0/100  —  ⭐ Excelente — Pronta para implementação

  BREAKDOWN POR DIMENSÃO:
  Dimensão             Score      Peso     Contribuição
  --------------------------------------------------
  Completude           100%       30%     30.0/pt
  Testabilidade        100%       25%     25.0/pt
  Clareza              100%       20%     20.0/pt
  Escopo               100%       15%     15.0/pt
  Edge Cases           100%       10%     10.0/pt

  ✅ PONTOS FORTES:
     ✅ Seção 1 (Resumo) presente e preenchida
     ✅ Seção 2 (Contexto) presente e preenchida
     ✅ Seção 3 (Goals) presente e preenchida
     ✅ Seção 4 (Non-Goals) presente e preenchida
     ✅ Seção 5 (Usuários) presente e preenchida

============================================================
```
