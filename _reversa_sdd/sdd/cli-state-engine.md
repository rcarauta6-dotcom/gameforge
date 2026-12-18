# Spec: cli-state-engine (Motor CLI, Estado e Checkpoints)

> Selo 🟡 PLANEJADO em todos os itens desta especificação.

**Versão:** 1.0
**Status:** Rascunho
**Autor:** reversa-spec-sdd
**Data:** 2026-12-17
**Reviewers:** Reanto

---

## 1. Resumo

🟡 O componente `cli-state-engine` é a base executável em Python 3.10+ do GameForge. Ele fornece a interface de linha de comando para inicializar projetos de jogos, persistir o estado e os checkpoints de forma atômica em disco e montar o pacote mínimo de contexto documental (`.md`) necessário para a sessão ativa, permitindo retomadas seguras entre sessões curtas sem estourar limites diários de tokens.

---

## 2. Contexto e Motivação

**Problema:**
🟡 Pessoas que não sabem programar jogos e criam jogos com apoio de IA em casa possuem tempo limitado e cota diária restrita de tokens. Sem um motor determinístico de estado e checkpoints no terminal, cada nova sessão exige reexplicar o projeto inteiro, gerando perda de contexto, retrabalho e consumo excessivo de tokens.

**Evidências:**
🟡 Definido no `_reversa_sdd/prd.md` e no `_reversa_sdd/personas.md`: a persona principal usa computador doméstico no terminal, é totalmente leiga em programação/engines, tem limite diário de tokens e precisa avançar em passos curtos até publicar ao menos 1 jogo profissional em 30 dias.

**Por que agora:**
🟡 Toda a arquitetura híbrida do GameForge (CLI Python + Agent Skills em Markdown) depende de uma camada determinística de estado e checkpoints antes que os agentes e as 7 fases do pipeline possam operar com previsibilidade.

---

## 3. Goals (Objetivos)

- [ ] 🟡 G-01: Permitir que o usuário inicialize um projeto GameForge no terminal com um único comando, criando a estrutura modular de diretórios e o arquivo de estado inicial.
- [ ] 🟡 G-02: Garantir persistência atômica de checkpoints (escrita em arquivo temporário seguida de renomeação) para evitar corrupção do progresso em quedas de energia, interrupções ou estouro de cota de tokens.
- [ ] 🟡 G-03: Entregar um comando de resumo de contexto (`context` / `resume`) que seleciona apenas os arquivos `.md` essenciais à fase ou feature ativa, reduzindo o volume de leitura da IA em cada sessão.
- [ ] 🟡 G-04: Exibir ao usuário iniciante, em linguagem simples no terminal, o estado atual do projeto, o último checkpoint concluído e o próximo comando recomendado.

**Métricas de sucesso:**
| Métrica | Baseline atual | Target | Prazo |
|---------|---------------|--------|-------|
| 🟡 Tempo de resposta dos comandos locais de estado/checkpoint | 🟡 N/A (manual) | 🟡 < 200ms por comando local | 🟡 Na entrega da v1 |
| 🟡 Taxa de integridade do arquivo de estado após interrupção | 🟡 0% garantido | 🟡 ≥ 99,9% (escrita atômica UTF-8 sem BOM) | 🟡 Na entrega da v1 |
| 🟡 Redução de arquivos carregados por sessão na fase de produção | 🟡 100% do repositório lido manualmente | 🟡 ≤ 4 arquivos `.md` essenciais carregados por feature ativa | 🟡 No 1º jogo (≤ 30 dias) |

---

## 4. Non-Goals (Fora do Escopo)

- 🟡 NG-01: Interface gráfica Web ou Desktop — toda interação da v1 ocorre exclusivamente via terminal/CLI e arquivos Markdown.
- 🟡 NG-02: Chamadas diretas a APIs externas de LLM (Gemini API, OpenAI API, Anthropic API) — o CLI nunca solicita nem armazena chaves de API de modelo.
- 🟡 NG-03: Sincronização em nuvem ou banco de dados remoto — toda persistência da v1 é local em arquivos JSON e Markdown dentro do projeto do usuário.
- 🟡 NG-04: Execução da lógica criativa dos agentes ou geração direta de código do jogo — essa responsabilidade pertence aos Agent Skills em `studio-agents-registry` e `pipeline-orchestrator`.

---

## 5. Usuários e Personas

**Usuário primário:** 🟡 Criador de Jogos Iniciante (ver `_reversa_sdd/personas.md`): pessoa que trabalha fora, sabe usar o PC e comandos básicos no terminal, tem limite diário de tokens e desconhece programação e engines de jogos.
**Usuário secundário:** 🟡 Assistentes de IA compatíveis com Agent Skills (Gemini CLI, Antigravity, Claude Code, Codex, OpenCode) que invocam subcomandos do CLI para ler estado e gravar checkpoints de maneira padronizada.

**Jornada atual (sem a feature):**
🟡 1. O usuário abre o chat de IA e cola manualmente vários trechos de conversas anteriores.
🟡 2. A IA esquece decisões tomadas ontem ou estoura a cota diária de tokens relendo histórico longo.
🟡 3. O projeto perde consistência e o usuário abandona o desenvolvimento.

**Jornada futura (com a feature):**
🟡 1. O usuário executa `gameforge init <nome>` no terminal e recebe a pasta estruturada com checkpoint inicial.
🟡 2. Ao voltar no dia seguinte, executa `gameforge status` ou `gameforge resume` e vê exatamente onde parou e qual comando rodar.
🟡 3. A IA lê apenas o pacote enxuto de arquivos indicado pelo `cli-state-engine` e salva novo checkpoint ao concluir o passo.

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| 🟡 RF-01 | 🟡 O sistema deve inicializar um novo workspace GameForge criando a pasta `.gameforge/` com `state.json` válido em UTF-8 sem BOM e diretórios modulares para docs, artefatos e checkpoints. | Must | 🟡 Dado um diretório vazio, quando o usuário executa `gameforge init meu-jogo`, então `.gameforge/state.json` existe, é JSON válido com versão de schema, `project_name = "meu-jogo"` e `current_phase = "ideation"`. |
| 🟡 RF-02 | 🟡 O sistema deve salvar checkpoints de forma atômica (arquivo temporário no mesmo diretório + `os.replace`) registrando fase, feature ativa, timestamp ISO 8601, artefatos gerados e histórico de etapas concluídas. | Must | 🟡 Dado um projeto inicializado, quando o usuário ou agente grava um checkpoint, então o `state.json` é atualizado sem truncamento e um snapshot imutável é gravado em `.gameforge/checkpoints/`. |
| 🟡 RF-03 | 🟡 O sistema deve exibir o status legível do projeto em português simples, indicando fase atual, porcentagem de progresso das 7 fases, último checkpoint e o próximo passo recomendado. | Must | 🟡 Dado um projeto na fase 2 com checkpoint salvo, quando o usuário executa `gameforge status`, então o terminal exibe a fase atual, o progresso (ex.: 1/7 concluídas) e o comando exato da próxima ação. |
| 🟡 RF-04 | 🟡 O sistema deve gerar um manifesto de contexto mínimo (`gameforge context`) listando apenas os caminhos de arquivos `.md` obrigatórios para a fase ou feature em execução, com estimativa aproximada de tamanho em caracteres/tokens. | Must | 🟡 Dado um projeto na fase 5 com 10 features concluídas e 1 feature ativa, quando `gameforge context` é executado, então o manifesto retorna apenas `game-brief.md`, resumo de `gdd.md`, spec da feature ativa e estado atual, omitindo specs de features não relacionadas. |
| 🟡 RF-05 | 🟡 O usuário deve poder restaurar um checkpoint anterior específico (`gameforge rollback <checkpoint-id>`) caso uma sessão de IA produza resultados indesejados, preservando backup automático do estado descartado. | Should | 🟡 Dado 2 checkpoints salvos (`cp-001` e `cp-002`), quando o usuário executa `gameforge rollback cp-001`, então `state.json` retorna ao estado de `cp-001` e um backup pré-rollback é salvo em `.gameforge/checkpoints/`. |
| 🟡 RF-06 | 🟡 O sistema deve oferecer saída estruturada opcional em JSON (`--json`) nos comandos de leitura (`status`, `context`, `checkpoints`) para consumo determinístico por agentes de IA. | Must | 🟡 Dado um projeto válido, quando `gameforge status --json` é executado, então a saída padrão contém exclusivamente JSON válido com código de saída `0`. |

### 6.2 Fluxo Principal (Happy Path)

1. 🟡 O usuário abre o terminal na pasta escolhida e executa `gameforge init meu-jogo`.
2. 🟡 O sistema cria `.gameforge/state.json`, a pasta de snapshots `.gameforge/checkpoints/` e a estrutura modular de documentação (`docs/game/`, `docs/features/`, `docs/qa/`).
3. 🟡 O sistema exibe confirmação amigável informando que o projeto foi criado e indicando o comando `/start` para iniciar a Fase 1.
4. 🟡 Ao concluir uma fase ou feature, o sistema grava um checkpoint atômico via `gameforge checkpoint save --phase <fase> --summary "<resumo>"`.
5. 🟡 No dia seguinte, o usuário executa `gameforge status` (ou o agente executa `gameforge context --json`) e retoma exatamente do ponto salvo sem reler sessões antigas.

### 6.3 Fluxos Alternativos

**Fluxo Alternativo A — Retomada em projeto já inicializado:**
1. 🟡 O usuário executa `gameforge init` em uma pasta onde `.gameforge/state.json` já existe.
2. 🟡 O sistema detecta o estado pré-existente, recusa sobrescrever silenciosamente e orienta o usuário a rodar `gameforge status` ou `gameforge resume`.

**Fluxo Alternativo B — Recuperação após cota diária de tokens esgotada:**
1. 🟡 O usuário encerra a sessão no meio da Fase 5 após concluir parte de uma feature.
2. 🟡 O sistema salva checkpoint com status `"paused"` e nota da última subtarefa pendente, exibindo a instrução exata de retomada para o dia seguinte.

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| 🟡 RNF-01 | 🟡 Portabilidade de runtime | 🟡 Python 3.10+ usando biblioteca padrão no núcleo | 🟡 Evitar dependências pesadas de compilação para funcionar em Linux, Windows e macOS |
| 🟡 RNF-02 | 🟡 Latência de CLI local | 🟡 < 200ms para comandos de leitura/escrita de estado | 🟡 Garante fluidez em máquinas domésticas |
| 🟡 RNF-03 | 🟡 Integridade de escrita | 🟡 100% escrita atômica UTF-8 sem BOM com quebra de linha LF | 🟡 Evita corrupção de `state.json` em interrupções abruptas |
| 🟡 RNF-04 | 🟡 Clareza para iniciantes | 🟡 100% das mensagens de erro com causa e comando sugerido de correção | 🟡 Sem stack traces brutos em erros esperados do usuário |

---

## 8. Design e Interface

**Componentes afetados:** 🟡 Interface de linha de comando (`gameforge` / `python -m gameforge`), diretório `.gameforge/` e estrutura modular de documentação do projeto do usuário.

**Comportamento esperado:**
🟡 Cada subcomando (`init`, `status`, `resume`, `context`, `checkpoint`, `rollback`) retorna código de saída `0` em sucesso e código diferente de zero em erro, imprimindo mensagens curtas em português sem jargão técnico desnecessário (ou JSON limpo quando `--json` estiver ativo).

**Estados da UI (Terminal):**
- 🟡 Estado vazio: ao rodar `gameforge status` fora de um projeto GameForge, informa que nenhum projeto foi encontrado e sugere `gameforge init <nome>`.
- 🟡 Estado de carregamento: operações locais concluem em < 200ms; em varreduras maiores de arquivos, exibe linha simples de progresso.
- 🟡 Estado de erro: exibe ícone/prefixo claro (`ERRO:`), explicação humana do problema e exatamente qual comando executar para resolver.
- 🟡 Estado de sucesso: exibe confirmação do checkpoint salvo, arquivo atualizado e o próximo comando do pipeline.

---

## 9. Modelo de Dados

**Entidades novas ou modificadas:**

```
ProjectState (.gameforge/state.json) {
  schema_version: string        // ex: "1.0"
  project_name: string          // nome legível do jogo
  created_at: string            // ISO 8601
  updated_at: string            // ISO 8601
  current_phase: string         // ideation | design | prototype | art_audio | implementation | qa | release | completed
  phase_status: string          // not_started | in_progress | paused | completed
  active_feature: string | null // identificador kebab-case da feature ativa na fase 5
  selected_engine: string | null // engine escolhida pelo Technical Director
  completed_phases: array de string
  artifacts: mapa string -> string // mapa nome_logico -> caminho relativo
  last_checkpoint_id: string | null
}

CheckpointSnapshot (.gameforge/checkpoints/<id>.json) {
  checkpoint_id: string         // ex: "cp-20261217-221800-001"
  timestamp: string             // ISO 8601
  phase: string
  feature: string | null
  summary: string
  state_snapshot: ProjectState
}
```

**Migrações necessárias:** 🟡 Não (sistema greenfield; futuras evoluções usarão `schema_version` para migração controlada).

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| 🟡 Python 3.10+ (biblioteca padrão: `pathlib`, `json`, `argparse`, `tempfile`) | 🟡 Obrigatória | 🟡 CLI não executa; o instalador/script de verificação exibe instrução de instalação do Python 3.10+. |
| 🟡 Sistema de arquivos local com permissão de escrita na pasta do projeto | 🟡 Obrigatória | 🟡 Não é possível criar `.gameforge/`; o sistema aborta com mensagem explicando a falta de permissão. |
| 🟡 `pipeline-orchestrator` e `artifact-templates-validator` (módulos internos) | 🟡 Obrigatória | 🟡 Sem eles, apenas leitura/escrita básica de estado opera; validação de pré-requisitos de fase fica indisponível. |

---

## 11. Edge Cases e Tratamento de Erros

| Cenário | Trigger | Comportamento esperado |
|---------|---------|----------------------|
| 🟡 EC-01: Arquivo `state.json` corrompido ou JSON inválido | 🟡 Edição manual acidental ou falha de disco fora do CLI | 🟡 O sistema detecta erro de parse, não sobrescreve o arquivo corrompido, lista o último snapshot válido em `.gameforge/checkpoints/` e oferece o comando `gameforge rollback <id>` para recuperação. |
| 🟡 EC-02: Diretório sem permissão de escrita ou disco cheio | 🟡 Execução de `init` ou `checkpoint save` em pasta protegida ou volume sem espaço | 🟡 O sistema remove qualquer arquivo temporário residual, preserva o `state.json` anterior intacto e retorna código de saída `2` com mensagem clara orientando verificar permissões/espaço. |
| 🟡 EC-03: Artefato referenciado no `state.json` foi apagado ou movido | 🟡 Usuário excluiu manualmente `docs/game/gdd.md` antes de rodar `gameforge context` | 🟡 O sistema sinaliza o arquivo ausente com aviso explícito (`MISSING`), não quebra o comando e informa qual fase regenera aquele artefato. |
| 🟡 EC-04: Dependência externa indisponível (versão Python < 3.10 ou caminho de projeto inacessível em unidade de rede com timeout) | 🟡 Usuário executa CLI em Python 3.8 ou pasta montada indisponível | 🟡 O sistema aborta imediatamente com código de saída `3`, exibindo a versão mínima exigida (Python 3.10+) ou erro de acesso ao diretório sem criar arquivos parciais. |

---

## 12. Segurança e Privacidade

- 🟡 **Autenticação:** Não aplicável na v1 (ferramenta 100% local executada pelo usuário no próprio computador).
- 🟡 **Autorização:** Limitada às permissões do usuário do sistema operacional dentro do diretório do projeto; o CLI valida caminhos relativos para impedir path traversal fora da raiz do projeto.
- 🟡 **Dados sensíveis:** O `state.json` não armazena senhas, tokens de acesso ou chaves de API; guarda apenas metadados do projeto de jogo.
- 🟡 **Auditoria:** Cada checkpoint grava histórico imutável com timestamp ISO 8601 em `.gameforge/checkpoints/` para rastreabilidade de progresso e rollback.

---

## 13. Plano de Rollout

- 🟡 **Estratégia:** Distribuição inicial como pacote Python instalável localmente (`pip install -e .` ou `pyproject.toml`) na v1.0, validado primeiro no desenvolvimento do 1º jogo piloto em ≤ 30 dias.
- 🟡 **Como reverter (rollback):** Desinstalar o pacote via `pip uninstall gameforge` ou retornar ao commit anterior; os arquivos `.md` e `.gameforge/state.json` do jogo do usuário permanecem intactos e legíveis em texto puro.
- 🟡 **Monitoramento pós-deploy:** Verificar taxa de conclusão sem erros de checkpoint e média de arquivos carregados por sessão durante a produção do jogo piloto.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| 🟡 OQ-01 | 🟡 ⚠️ ABERTO: O limite máximo padrão de retenção de snapshots em `.gameforge/checkpoints/` deve ser ilimitado ou rotacionado (ex.: últimos 50 checkpoints)? | 🟡 Baixo | 🟡 Reanto | 🟡 Antes do `/reversa-plan` |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|---------|
| 🟡 Persistência local em JSON + Markdown com escrita atômica | 🟡 Banco SQLite ou serviço em nuvem | 🟡 Arquivos `.md` e `.json` são legíveis diretamente por qualquer agente de IA e pelo usuário, sem dependência externa ou servidor. |
| 🟡 Arquitetura CLI sem chamada direta a APIs de LLM | 🟡 CLI chamando APIs pagas diretamente | 🟡 Respeita a restrição de não gerar custo extra de API e funciona sobre qualquer assistente já usado pelo criador iniciante. |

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
  Arquivo: /home/renato/Downloads/desenvolvimento/projetos/gemini/_reversa_sdd/sdd/cli-state-engine.md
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
