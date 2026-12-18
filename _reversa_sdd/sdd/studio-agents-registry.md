# Spec: studio-agents-registry (Hierarquia de Agentes e Agent Skills)

> Selo 🟡 PLANEJADO em todos os itens desta especificação.

**Versão:** 1.0
**Status:** Rascunho
**Autor:** reversa-spec-sdd
**Data:** 2026-12-17
**Reviewers:** Reanto

---

## 1. Resumo

🟡 O componente `studio-agents-registry` organiza e empacota a hierarquia de agentes especializados do GameForge nos 3 Tiers de um estúdio de jogos (Diretores, Líderes de Departamento e Especialistas) no padrão aberto de Agent Skills em Markdown, permitindo instalação e execução consistentes em Gemini CLI, Antigravity, Claude Code, Codex e OpenCode.

---

## 2. Contexto e Motivação

**Problema:**
🟡 Frameworks existentes de agentes para jogos (como o Claude-Code-Game-Studios) são acoplados a uma única plataforma de IA ou carecem de separação clara de responsabilidades por fase, fazendo com que a IA misture papéis de design, código, arte e QA no mesmo turno e produza resultados inconsistentes.

**Evidências:**
🟡 Conforme registrado no `_reversa_sdd/ideation.md` e no `_reversa_sdd/prd.md`, o usuário precisa de uma solução genérica que combine a hierarquia de estúdio de jogos com o método portável de Agent Skills do Reversa, sem ficar preso a uma única IA.

**Por que agora:**
🟡 Definir o contrato dos agentes, seus limites de atuação e seu formato portável em `.md` antes do código garante que todos os 7 comandos do pipeline deleguem tarefas para papéis coesos, enxutos em tokens e compatíveis entre engines.

---

## 3. Goals (Objetivos)

- [ ] 🟡 G-01: Catalogar formalmente os agentes nos 3 Tiers (Tier 1 Diretores, Tier 2 Líderes de Departamento e Tier 3 Especialistas) com responsabilidades, entradas, saídas e regras de fronteira explícitas.
- [ ] 🟡 G-02: Empacotar cada agente e comando em arquivos Markdown no padrão Agent Skills (frontmatter YAML + instruções concisas) para uso direto em múltiplos assistentes de IA.
- [ ] 🟡 G-03: Fornecer um instalador via CLI (`gameforge install-skills`) que instala os Agent Skills nos diretórios corretos da(s) engine(s) escolhida(s) pelo usuário sem sobrescrever skills pré-existentes sem confirmação.
- [ ] 🟡 G-04: Manter cada definição de agente modular e enxuta para que apenas os agentes necessários à fase ativa sejam carregados na janela de contexto.

**Métricas de sucesso:**
| Métrica | Baseline atual | Target | Prazo |
|---------|---------------|--------|-------|
| 🟡 Engines de IA compatíveis com o pacote de skills | 🟡 1 (soluções presas a uma única engine) | 🟡 ≥ 3 engines suportadas (Gemini CLI, Antigravity, Claude Code) | 🟡 Na entrega da v1 |
| 🟡 Cobertura da hierarquia de estúdio no catálogo | 🟡 0 agentes padronizados | 🟡 100% dos 3 Diretores + 7 Líderes + especialistas 2D essenciais catalogados | 🟡 Na entrega da v1 |
| 🟡 Tamanho máximo por arquivo de definição de agente | 🟡 Sem limite (prompts gigantes) | 🟡 ≤ 250 linhas por agente para economizar tokens | 🟡 Na entrega da v1 |

---

## 4. Non-Goals (Fora do Escopo)

- 🟡 NG-01: Execução paralela autônoma de dezenas de processos de LLM em servidor dedicado — a invocação dos agentes segue o fluxo passo a passo no assistente local do usuário.
- 🟡 NG-02: Especialistas dedicados a modelagem 3D complexa, shaders 3D AAA ou arquitetura de servidores multiplayer — fora do escopo 2D/single-player da v1 (podem ser adicionados como extensões futuras).
- 🟡 NG-03: Editor visual de prompts ou marketplace online de agentes — toda personalização da v1 ocorre em arquivos `.md` e `.json`/`.yaml` locais.

---

## 5. Usuários e Personas

**Usuário primário:** 🟡 Criador de Jogos Iniciante (ver `_reversa_sdd/personas.md`): não precisa memorizar os 19 agentes nem saber qual especialista chamar; o orquestrador seleciona o agente certo em cada fase e interage em linguagem acessível.
**Usuário secundário:** 🟡 Assistentes de IA (Gemini CLI, Antigravity, Claude Code, Codex, OpenCode) que leem o catálogo e executam o papel do agente correspondente à etapa ativa.

**Jornada atual (sem a feature):**
🟡 1. O usuário usa um único prompt genérico pedindo para a IA fazer design, arte, código e testes de uma vez.
🟡 2. A IA mistura decisões criativas com código quebrado e não valida requisitos de QA.
🟡 3. Se o usuário troca de ferramenta de IA por limite de tokens, perde todo o conjunto de instruções.

**Jornada futura (com a feature):**
🟡 1. O usuário executa `gameforge install-skills --target gemini` (ou `antigravity`, `claude`, `all`) uma única vez no terminal.
🟡 2. Ao rodar um comando do pipeline (ex.: `/design-gdd`), o orquestrador carrega apenas os agentes daquela fase (Game Designer, Narrative Director, Art Director).
🟡 3. Caso o usuário alterne para outra engine de IA no dia seguinte, os mesmos skills e artefatos `.md` continuam funcionando de forma idêntica.

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| 🟡 RF-01 | 🟡 O sistema deve manter um registro declarativo (`registry.json` ou `registry.yaml`) mapeando todos os agentes dos 3 Tiers com `id`, `name`, `tier`, `role`, `phases`, `inputs`, `outputs` e `skill_path`. | Must | 🟡 Dado o pacote instalado, quando `gameforge agents list` é executado, então o sistema lista todos os agentes agrupados por Tier 1, Tier 2 e Tier 3 sem campos obrigatórios vazios. |
| 🟡 RF-02 | 🟡 O sistema deve incluir definições em Markdown padrão Agent Skills (`SKILL.md` com frontmatter YAML contendo `name`, `description` e `metadata`) para os 3 Diretores (Creative Director, Technical Director, Producer), os 7 Líderes de Departamento (Game Designer, Lead Programmer, Art Director, Audio Director, Narrative Director, QA Lead, Release Manager) e os Especialistas 2D essenciais (Gameplay Programmer, Engine Programmer, AI Programmer, UI/UX Designer, 2D Artist, Animator, Sound Designer, Composer, QA Tester). | Must | 🟡 Dado o diretório de skills do GameForge, quando o validador verifica todos os arquivos `SKILL.md`, então 100% possuem frontmatter YAML válido, selo de fase/tier e instruções de entrada/saída. |
| 🟡 RF-03 | 🟡 O sistema deve consultar quais agentes pertencem a uma determinada fase do pipeline (`gameforge agents for-phase <fase>`) retornando apenas o subconjunto mínimo necessário. | Must | 🟡 Dado o comando `gameforge agents for-phase ideation --json`, então a saída retorna exclusivamente `creative-director` e `game-designer` com seus caminhos de skill. |
| 🟡 RF-04 | 🟡 O usuário deve poder instalar os Agent Skills do GameForge no workspace alvo para uma ou mais engines compatíveis (`gameforge install-skills --target <engine>`), gerando arquivos portáveis sem alterar arquivos não relacionados do projeto. | Must | 🟡 Dado um projeto limpo, quando o usuário executa `gameforge install-skills --target antigravity`, então os skills do GameForge são copiados para `.agents/skills/gameforge-*` com manifesto de arquivos instalados salvo em `.gameforge/`. |
| 🟡 RF-05 | 🟡 O sistema deve oferecer um comando de ajuda em linguagem acessível (`gameforge agents help`) explicando o papel de cada agente com exemplos simples para usuários sem formação técnica em jogos. | Should | 🟡 Dado um usuário iniciante no terminal, quando executa `gameforge agents help`, então o terminal exibe um catálogo resumido em português explicando quem faz o quê em cada etapa do jogo. |
| 🟡 RF-06 | 🟡 O sistema deve validar que conflitos de design ou arquitetura entre agentes de Tier 2/3 sejam escalados explicitamente para o Diretor correspondente de Tier 1 (Creative Director, Technical Director ou Producer) nas instruções dos skills. | Must | 🟡 Dado cada skill de Tier 2 e Tier 3, quando auditado pelo verificador de skills, então consta regra explícita de escalonamento para seu diretor de Tier 1. |

### 6.2 Fluxo Principal (Happy Path)

1. 🟡 O usuário executa `gameforge install-skills --target all` (ou escolhe sua engine em um menu numerado no terminal).
2. 🟡 O sistema valida o catálogo interno de agentes e verifica se já existem arquivos de skill no destino.
3. 🟡 O sistema copia os arquivos `SKILL.md` do GameForge de forma atômica para a pasta padrão da engine selecionada.
4. 🟡 O sistema registra a lista de skills instalados e as engines configuradas em `.gameforge/state.json`.
5. 🟡 O usuário passa a ter acesso aos comandos do GameForge diretamente no chat do assistente de IA escolhido.

### 6.3 Fluxos Alternativos

**Fluxo Alternativo A — Atualização de skills já instalados:**
1. 🟡 O usuário executa `gameforge install-skills` em um projeto que já possui skills do GameForge em versão anterior.
2. 🟡 O sistema compara a versão instalada com a versão do pacote, mostra quais arquivos mudam e solicita confirmação explícita antes de sobrescrever.

**Fluxo Alternativo B — Consulta filtrada por Tier ou fase:**
1. 🟡 O usuário ou orquestrador executa `gameforge agents list --tier 2` ou `gameforge agents for-phase qa`.
2. 🟡 O sistema retorna apenas os agentes filtrados, economizando saída no terminal e tokens de contexto.

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| 🟡 RNF-01 | 🟡 Economia de contexto por agente | 🟡 ≤ 250 linhas por arquivo `SKILL.md` | 🟡 Evita consumir a cota diária de tokens apenas com instruções de persona |
| 🟡 RNF-02 | 🟡 Portabilidade de sintaxe | 🟡 100% Markdown padrão CommonMark + frontmatter YAML | 🟡 Sem macros proprietárias exclusivas de uma única IDE ou CLI |
| 🟡 RNF-03 | 🟡 Isolamento de namespace | 🟡 Prefixo obrigatório `gameforge-` em todos os skills instalados | 🟡 Evita colisão com skills de outros frameworks (ex.: Reversa) no mesmo workspace |
| 🟡 RNF-04 | 🟡 Idioma padrão | 🟡 100% das mensagens de interação ao usuário em Português (pt-br) configurável | 🟡 Alinhado à persona principal |

---

## 8. Design e Interface

**Componentes afetados:** 🟡 Subcomandos `gameforge agents` e `gameforge install-skills`, diretório interno de templates de skills do pacote Python e pasta `.agents/skills/` (ou equivalente por engine) no projeto do usuário.

**Comportamento esperado:**
🟡 O usuário nunca precisa editar YAML manualmente; menus interativos simples permitem escolher a engine de IA e consultar os papéis do estúdio.

**Estados da UI (Terminal):**
- 🟡 Estado vazio: se nenhum skill estiver instalado no projeto, exibe aviso sugerindo `gameforge install-skills`.
- 🟡 Estado de carregamento: mostra progresso simples de instalação (`Instalando skills: X/N`).
- 🟡 Estado de erro: informa exatamente qual engine não é reconhecida ou qual arquivo teve conflito de permissão/sobrescrita.
- 🟡 Estado de sucesso: lista quantos skills foram instalados, o diretório de destino e o comando `/start` para começar.

---

## 9. Modelo de Dados

**Entidades novas ou modificadas:**

```
AgentDefinition (registry.json) {
  id: string                    // ex: "creative-director"
  skill_name: string            // ex: "gameforge-creative-director"
  display_name: string          // ex: "Creative Director"
  tier: int                     // 1 | 2 | 3
  reports_to: string | null     // id do diretor/líder superior
  phases: array de string          // fases em que atua
  required_inputs: array de string // artefatos lidos
  produced_outputs: array de string// artefatos gerados
  summary_ptbr: string          // explicação simples para iniciantes
}

SkillInstallManifest (.gameforge/skills-manifest.json) {
  gameforge_version: string
  installed_at: string          // ISO 8601
  targets: array de string         // ex: ["antigravity", "gemini-cli", "claude-code"]
  installed_files: array de string // caminhos relativos instalados pelo GameForge
}
```

**Migrações necessárias:** 🟡 Não (estrutura greenfield).

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| 🟡 `cli-state-engine` (estado e escrita atômica) | 🟡 Obrigatória | 🟡 Não registra manifesto de instalação em `.gameforge/`; bloqueia rastreamento de atualizações. |
| 🟡 Diretórios de descoberta de Agent Skills das engines alvo (`.agents/skills/`, `.claude/skills/`, `.gemini/skills/`) | 🟡 Obrigatória | 🟡 Caso uma engine mude sua convenção de pasta, o usuário pode passar `--dest <caminho>` como fallback explícito. |
| 🟡 Biblioteca padrão Python (`json`, `shutil`, `pathlib`) | 🟡 Obrigatória | 🟡 Sem Python 3.10+, o instalador CLI não executa. |

---

## 11. Edge Cases e Tratamento de Erros

| Cenário | Trigger | Comportamento esperado |
|---------|---------|----------------------|
| 🟡 EC-01: Conflito com skill pré-existente no projeto do usuário | 🟡 Pasta `.agents/skills/gameforge-*` já existe ou foi editada manualmente pelo usuário | 🟡 O sistema detecta divergência de hash, interrompe a sobrescrita automática e exige confirmação explícita (`--force` ou resposta `sim`) listando os arquivos afetados. |
| 🟡 EC-02: Engine alvo desconhecida informada em `--target` | 🟡 Usuário digita `--target foo` | 🟡 O sistema aborta com código `2` e lista exatamente as engines suportadas (`antigravity`, `gemini-cli`, `claude-code`, `codex`, `opencode`, `custom`). |
| 🟡 EC-03: Registro interno inconsistente (agente referenciando arquivo `SKILL.md` inexistente) | 🟡 Empacotamento incompleto ou corrupção de instalação do pacote | 🟡 O sistema executa pré-validação antes de copiar qualquer arquivo, aborta sem deixar instalação parcial e exibe lista dos arquivos faltantes. |
| 🟡 EC-04: Pasta de destino indisponível ou protegida contra gravação (falha de sistema externo/permissão) | 🟡 Diretório alvo somente leitura ou ponto de montagem indisponível | 🟡 O sistema reverte arquivos copiados na transação atual (rollback limpo) e exibe erro explicando como liberar escrita ou usar `--dest`. |

---

## 12. Segurança e Privacidade

- 🟡 **Autenticação:** Não aplicável (instalação local de arquivos Markdown).
- 🟡 **Autorização:** O instalador escreve apenas nos diretórios de skills declarados dentro do workspace do usuário (ou `--dest` explícito), nunca tocando em arquivos de código-fonte do projeto sem confirmação.
- 🟡 **Dados sensíveis:** Nenhum dado pessoal ou credencial é gravado nos arquivos de skill ou no manifesto.
- 🟡 **Auditoria:** Todo arquivo criado pelo instalador fica rastreado em `.gameforge/skills-manifest.json` para auditoria e desinstalação limpa.

---

## 13. Plano de Rollout

- 🟡 **Estratégia:** Publicação dos skills de Tier 1, Tier 2 e Especialistas 2D essenciais empacotados dentro do pacote Python v1.0, instalados via `gameforge install-skills`.
- 🟡 **Como reverter (rollback):** Executar `gameforge uninstall-skills`, que remove estritamente os caminhos listados em `.gameforge/skills-manifest.json` sem apagar skills de terceiros.
- 🟡 **Monitoramento pós-deploy:** Testar o carregamento e ativação dos skills em pelo menos 2 engines diferentes (Gemini CLI / Antigravity e Claude Code) durante o projeto piloto.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| 🟡 OQ-01 | 🟡 ⚠️ ABERTO: Na v1, cada um dos 19 agentes deve virar um diretório `SKILL.md` separado na pasta de skills ou apenas os 7 comandos de fase + 1 orquestrador expostos como skills principais, referenciando os papéis dos especialistas em subarquivos `agents/*.md` (reduzindo poluição da lista de skills do assistente)? | 🟡 Alto | 🟡 Reanto | 🟡 Antes do `/reversa-plan` |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|---------|
| 🟡 Prefixo `gameforge-` em todos os skills instalados | 🟡 Nomes genéricos como `/start` ou `designer` sem prefixo na pasta | 🟡 Evita conflitos quando o usuário já tem Reversa ou outros plugins instalados no mesmo workspace. |
| 🟡 Catálogo declarativo centralizado (`registry.json`) | 🟡 Lista hardcoded espalhada em múltiplos scripts | 🟡 Permite consultar agentes por fase/tier de forma única e validável por testes automatizados. |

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
  Arquivo: /home/renato/Downloads/desenvolvimento/projetos/gemini/_reversa_sdd/sdd/studio-agents-registry.md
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
