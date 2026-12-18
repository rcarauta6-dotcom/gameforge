# Requirements: Hierarquia de Agentes e Agent Skills (`studio-agents-registry`)

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `studio-agents-registry` organiza a hierarquia de 19 agentes de estúdio de jogos em 3 níveis (Tier 1 Diretores, Tier 2 Líderes de Departamento e Tier 3 Especialistas 2D) em um catálogo declarativo e empacota esses papéis no formato aberto de Agent Skills em Markdown (`.md`) compatível com múltiplas plataformas de Inteligência Artificial (IA). Ele atende o Criador de Jogos Iniciante e os assistentes de IA no terminal, garantindo portabilidade entre engines (Gemini CLI, Antigravity, Claude Code, Codex e OpenCode) sem acoplamento a uma única ferramenta nem estouro de tokens.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#4-escopo-in` | Define a hierarquia de 3 Tiers (3 Diretores, 7 Líderes e 9 Especialistas 2D essenciais) e o pacote de Agent Skills agnóstico de IA sem chave de API paga separada. | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona não precisa decorar 19 agentes nem editar arquivos de configuração; precisa de instalação simples no terminal e explicações em português acessível. | 🟡 |
| `_reversa_sdd/sdd/studio-agents-registry.md#6-requisitos-funcionais` | Especifica catálogo declarativo, geração/empacotamento de Agent Skills com frontmatter YAML (YAML Ain't Markup Language), consulta por fase/tier, instalador/desinstalador com manifesto e regra de escalonamento para Tier 1. | 🟡 |
| `_reversa_sdd/sdd/studio-agents-registry.md#14-open-questions` | Dúvida `OQ-01` esclarecida em `/reversa-clarify`: instalar 8 skills raiz (`gameforge` + 7 comandos) e os 19 papéis em `gameforge/agents/*.md`. | 🟢 |
| `_reversa_sdd/addenda/001-cli-state-engine.md#impacto-por-artefato-da-extracao` | Confirma disponibilidade da camada de escrita atômica UTF-8 sem marca de ordem de bytes (BOM), proteção de caminhos e estado local `.gameforge/`. | 🟢 |
| `_reversa_sdd/addenda/002-artifact-templates-validator.md#impacto-por-artefato-da-extracao` | Confirma disponibilidade dos 8 templates oficiais e dos comandos `template`, `validate` e `digest` referenciados pelos skills dos agentes. | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Instalar os agentes do GameForge no seu assistente de IA com um único comando e entender quem ajuda em cada fase sem memorizar papéis técnicos. | Executa `gameforge install-skills --target antigravity` (ou outra engine) e consulta `gameforge agents help` em português simples quando tem dúvida. |
| Assistentes de IA compatíveis com Agent Skills | Carregar apenas as instruções dos agentes relevantes à fase ativa e escalar conflitos técnicos ou criativos para o diretor correspondente. | Consulta `gameforge agents for-phase <fase> --json` e lê apenas os arquivos `.md` curtos daquela fase. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** O catálogo oficial da versão inicial contém exatamente 19 agentes distribuídos em 3 Tiers: **Tier 1 — Diretores** (3: Creative Director, Technical Director, Producer), **Tier 2 — Líderes de Departamento** (7: Game Designer, Lead Programmer, Art Director, Audio Director, Narrative Director, QA Lead, Release Manager) e **Tier 3 — Especialistas 2D essenciais** (9: Gameplay Programmer, Engine Programmer, AI Programmer, UI/UX Designer, 2D Artist, Animator, Sound Designer, Composer, QA Tester). 🟡
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#61-requisitos-principais`
   - Tipo: nova
2. **RN-02:** Todo agente de Tier 2 e Tier 3 possui um superior hierárquico explícito (`reports_to`) e regra obrigatória em suas instruções determinando o escalonamento de conflitos de design, escopo ou arquitetura para o Diretor de Tier 1 correspondente (Creative Director, Technical Director ou Producer). 🟡
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#61-requisitos-principais`
   - Tipo: nova
3. **RN-03:** Todos os arquivos de skill instalados no workspace do usuário devem usar o prefixo obrigatório `gameforge-` no nome do diretório/skill para evitar colisão com skills de outros frameworks (como o Reversa). 🟡
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#7-requisitos-nao-funcionais`
   - Tipo: nova
4. **RN-04:** Cada arquivo de definição de agente ou skill em Markdown deve ter no máximo 250 linhas, usando Markdown padrão CommonMark com cabeçalho frontmatter YAML válido (`name`, `description`, `metadata`), garantindo economia de tokens e portabilidade entre engines. 🟡
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#7-requisitos-nao-funcionais`
   - Tipo: nova
5. **RN-05:** O instalador de skills nunca sobrescreve arquivos pré-existentes que tenham sido modificados manualmente pelo usuário sem confirmação explícita (`--force`), e registra cada arquivo criado em `.gameforge/skills-manifest.json` para suportar desinstalação limpa (`gameforge uninstall-skills`) sem apagar skills de terceiros. 🟡
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#11-edge-cases-e-tratamento-de-erros` e `#13-plano-de-rollout`
   - Tipo: nova
6. **RN-06:** O instalador deve suportar os alvos de plataforma `antigravity`, `gemini-cli`, `claude-code`, `codex`, `opencode`, `all` e caminho customizado (`--dest <caminho>`), validando o alvo antes de gravar qualquer arquivo. 🟡
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#10-integracoes-e-dependencias` e `#11-edge-cases-e-tratamento-de-erros`
   - Tipo: nova
7. **RN-07:** Ao executar `gameforge install-skills`, o sistema deve instalar **8 diretórios de skill principais** (`gameforge` orquestrador + os 7 comandos de fase: `gameforge-start`, `gameforge-design-gdd`, `gameforge-prototype`, `gameforge-art-pipeline`, `gameforge-implement-feature`, `gameforge-qa-run`, `gameforge-polish-release`) e armazenar as definições individuais dos **19 papéis dos 3 Tiers** em subarquivos `gameforge/agents/<agent-id>.md` referenciados sob demanda por cada fase, mantendo o catálogo do assistente limpo e economizando tokens. 🟢
   - Origem no legado: `_reversa_sdd/sdd/studio-agents-registry.md#14-open-questions`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve manter um catálogo declarativo completo dos 19 agentes dos 3 Tiers e listá-los na Interface de Linha de Comando (CLI) com `gameforge agents list [--tier 1\|2\|3] [--json]`. | Must | Dado o comando `gameforge agents list --json`, então a saída contém JSON válido com exatamente 19 agentes (3 de Tier 1, 7 de Tier 2 e 9 de Tier 3), todos com `id`, `display_name`, `tier`, `reports_to`, `phases`, `required_inputs`, `produced_outputs` e `summary_ptbr` preenchidos. | 🟡 |
| RF-02 | O sistema deve gerar e validar definições Markdown padrão Agent Skills (`SKILL.md` com frontmatter YAML e regra de escalonamento para Tier 1) com no máximo 250 linhas por arquivo. | Must | Dado o verificador interno de skills, quando audita todos os arquivos empacotados do GameForge, então 100% têm frontmatter YAML válido, prefixo `gameforge-`, regra de escalonamento (Tier 2/3) e ≤ 250 linhas. | 🟡 |
| RF-03 | O sistema deve consultar apenas os agentes pertencentes a uma fase específica do pipeline (`gameforge agents for-phase <fase> [--json]`). | Must | Dado o comando `gameforge agents for-phase ideation --json`, então o sistema retorna apenas `creative-director` e `game-designer` com seus metadados e caminhos de definição. | 🟡 |
| RF-04 | O usuário deve poder instalar os Agent Skills do GameForge para uma ou mais plataformas (`gameforge install-skills --target <alvo> [--dest <dir>] [--force] [--json]`), gravando o manifesto `.gameforge/skills-manifest.json` e preservando arquivos modificados manualmente sem `--force`. | Must | Dado um workspace limpo, quando `gameforge install-skills --target antigravity` é executado, então os skills `gameforge-*` são gravados em `.agents/skills/` e `.gameforge/skills-manifest.json` lista todos os arquivos criados; ao alterar um arquivo instalado e reexecutar sem `--force`, o sistema recusa sobrescrever e retorna código `1`. | 🟡 |
| RF-05 | O usuário deve poder remover de forma limpa apenas os arquivos instalados pelo GameForge (`gameforge uninstall-skills [--json]`), mantendo intactos skills de terceiros na mesma pasta. | Must | Dado um workspace contendo skills do GameForge e um skill terceiro `.agents/skills/reversa/SKILL.md`, quando `gameforge uninstall-skills` é executado, então todos os arquivos listados em `.gameforge/skills-manifest.json` são removidos e o skill `reversa` permanece intocado. | 🟡 |
| RF-06 | O sistema deve oferecer ajuda acessível em português (`gameforge agents help [--phase <fase>]`) explicando o papel de cada agente com linguagem simples para iniciantes. | Should | Dado um usuário iniciante no terminal, quando executa `gameforge agents help`, então o terminal exibe o mapa dos 3 Tiers e explica em linguagem clara o que cada agente faz durante a criação do jogo. | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Economia de tokens | 100% dos arquivos de definição de skill e agente devem ter no máximo 250 linhas para não sobrecarregar a janela de contexto da IA. | `_reversa_sdd/sdd/studio-agents-registry.md#7-requisitos-nao-funcionais` (RNF-01). | 🟡 |
| Portabilidade | 100% dos arquivos gerados devem usar Markdown padrão CommonMark + frontmatter YAML em UTF-8 sem BOM com quebras LF, sem sintaxe proprietária exclusiva de uma única ferramenta de IA. | `_reversa_sdd/sdd/studio-agents-registry.md#7-requisitos-nao-funcionais` (RNF-02). | 🟡 |
| Isolamento | 100% dos diretórios de skill instalados devem usar prefixo `gameforge-` e gravações devem respeitar proteção anti travessia de diretórios dentro do workspace. | `_reversa_sdd/sdd/studio-agents-registry.md#7-requisitos-nao-funcionais` (RNF-03) e `#12-seguranca-e-privacidade`. | 🟡 |
| Confiabilidade | Falha durante a instalação (ex.: diretório destino sem permissão) deve reverter arquivos parcialmente copiados na transação atual e retornar código de saída `2` com instrução clara em português. | `_reversa_sdd/sdd/studio-agents-registry.md#11-edge-cases-e-tratamento-de-erros` (EC-04). | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Listar catálogo completo de 19 agentes agrupados por Tier (RF-01)
  Dado o pacote GameForge instalado
  Quando o usuário executa "gameforge agents list --json"
  Então a saída contém JSON válido com 19 agentes (3 de Tier 1, 7 de Tier 2 e 9 de Tier 3)
  E todos os agentes de Tier 2 e Tier 3 possuem o campo reports_to preenchido

Cenário: Consultar apenas os agentes de uma fase específica (RF-03)
  Dado o catálogo de agentes carregado
  Quando o assistente executa "gameforge agents for-phase ideation --json"
  Então o resultado lista exclusivamente "creative-director" e "game-designer"

Cenário: Instalar skills para Antigravity e registrar manifesto (RF-04, RN-03, RN-05)
  Dado um workspace limpo com permissão de escrita
  Quando o usuário executa "gameforge install-skills --target antigravity --json"
  Então os skills com prefixo "gameforge-" são criados em ".agents/skills/"
  E todos os arquivos gerados possuem frontmatter YAML válido e <= 250 linhas
  E ".gameforge/skills-manifest.json" registra a lista exata de arquivos e hashes instalados

Cenário: Proteger skill editado manualmente contra sobrescrita silenciosa (RF-04, EC-01)
  Dado um workspace onde um arquivo instalado do GameForge foi editado manualmente pelo usuário
  Quando o usuário executa "gameforge install-skills --target antigravity" sem "--force"
  Então o sistema detecta a divergência de hash, preserva a edição do usuário e retorna código de saída 1

Cenário: Desinstalar skills do GameForge preservando skills de terceiros (RF-05, RN-05)
  Dado um workspace com skills do GameForge instalados junto com ".agents/skills/reversa/SKILL.md"
  Quando o usuário executa "gameforge uninstall-skills"
  Então todos os arquivos do GameForge listados no manifesto são removidos
  E ".agents/skills/reversa/SKILL.md" permanece intacto

Cenário: Rejeitar plataforma alvo desconhecida antes de escrever arquivos (RF-04, EC-02)
  Dado um workspace limpo
  Quando o usuário executa "gameforge install-skills --target plataforma-desconhecida"
  Então nenhum arquivo é criado e o comando retorna código de saída 1 listando os alvos suportados

Cenário: Reverter instalação parcial em pasta de destino sem permissão de escrita (EC-04)
  Dado um diretório destino protegido contra gravação
  Quando o usuário executa "gameforge install-skills --target custom --dest <pasta-protegida>"
  Então o sistema não deixa instalação parcial e retorna código de saída 2 com orientação clara

Cenário: Exibir guia amigável dos agentes para iniciantes (RF-06)
  Dado um usuário iniciante no terminal
  Quando ele executa "gameforge agents help"
  Então o terminal exibe explicações em português simples para os 3 Tiers e seus papéis no estúdio
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 e RF-03 (Catálogo declarativo dos 19 agentes e filtro por fase/tier) | Must | Base consumida pelo `pipeline-orchestrator` e pelos skills para carregar somente os agentes certos. |
| RF-02 (Geração e validação de Agent Skills <= 250 linhas com frontmatter YAML) | Must | Garante portabilidade real entre Gemini CLI, Antigravity, Claude Code, Codex e OpenCode. |
| RF-04 e RF-05 (Instalador seguro com detecção de conflito + desinstalador limpo) | Must | Permite instalar/remover o GameForge em qualquer projeto sem risco a arquivos existentes. |
| RF-06 (Ajuda em linguagem simples `gameforge agents help`) | Should | Melhora a clareza para a persona iniciante que não conhece cargos de estúdio de jogos. |

## 9. Esclarecimentos

### Sessão 2026-12-17

- **Q:** Sobre `RN-07`: como `gameforge install-skills` deve expor os agentes e comandos na pasta de skills do assistente de IA?
  **R:** 8 skills principais (`gameforge` orquestrador + 7 comandos de fase) com os 19 papéis em subarquivos `agents/*.md` — lista limpa e máxima economia de tokens.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para o módulo `studio-agents-registry` | reversa |
| 2026-12-17 | Dúvida `RN-07` esclarecida via `/reversa-clarify` (8 skills raiz + 19 papéis em `gameforge/agents/*.md`) | reversa-clarify |
