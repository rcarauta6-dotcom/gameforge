# PRD: GameForge

> Selo 🟡 PLANEJADO. Documento gerado a partir de ideation + personas.

**Versão:** 1.1
**Data:** 2026-12-17T22:16:12-03:00
**Autor:** reversa-drafter
**Status:** rascunho

---

## 1. Problema

🟡 Hoje, pessoas que tentam desenvolver jogos usando inteligência artificial o fazem sem um orquestrador que conduza o processo passo a passo, sem documentação contínua em arquivos estruturados, sem testes e sem método. Como consequência, mesmo usando IAs competentes, o contexto se perde à medida que o projeto cresce, tokens são desperdiçados em retrabalho e os jogos resultantes saem incompletos ou com baixa qualidade.

### Quem sente
🟡 Pessoas que não sabem programar jogos, trabalham durante o dia e usam o PC de casa nas horas vagas (com pouco tempo disponível e limite diário de tokens) quando tentam transformar uma ideia de jogo em um produto profissional usando agentes de IA no terminal.

---

## 2. Personas-alvo

🟡 Referência completa em [`personas.md`](./personas.md). Resumo:

- **Criador de Jogos Iniciante**: 🟡 Pessoa que não sabe programar jogos, sabe apenas usar o PC e comandos básicos no terminal, tem pouco tempo livre e limite diário de tokens, e sofre com perda de contexto e baixa qualidade ao criar jogos com IA sem método — buscando realizar um projeto criativo profissional para publicar e vender.

---

## 3. Métricas de sucesso

🟡 Indicadores derivados do `ideation.md` para validar se o GameForge entrega valor real ao criador iniciante:

| Métrica | Unidade | Alvo | Prazo |
|---|---|---|---|
| 🟡 Jogos publicáveis e profissionais concluídos | 🟡 Jogos completos, testados e prontos para venda | 🟡 >= 1 jogo | 🟡 Até 30 dias após a conclusão do orquestrador |
| 🟡 Escala de jogos lançados e vendidos | 🟡 Jogos publicados/vendidos | 🟡 [INDEFINIDO, validar com usuário] (`X` jogos) | 🟡 3 meses após o lançamento do orquestrador |
| 🟡 Velocidade de criação mantendo qualidade | 🟡 Dias por jogo publicável com checklist de QA aprovado | 🟡 <= 30 dias no 1º jogo (meta recorrente: [INDEFINIDO, validar com usuário]) | 🟡 Contínuo a partir do 1º jogo |

---

## 4. Escopo (in)

🟡 Conjunto de capacidades do GameForge v1 derivado de `ideation.md`, `personas.md` e das decisões de cobertura:

- 🟡 **CLI modular em Python 3.10+**: gerenciador de projetos GameForge responsável por inicialização, estado persistente, checkpoints retomáveis, geração/validação de templates `.md`, controle de progresso por fase e estrutura modular para minimizar consumo de tokens.
- 🟡 **Pacote de Agent Skills em Markdown (agnóstico de IA)**: definições de agentes e comandos compatíveis com múltiplos assistentes/engines de IA (Gemini CLI, Antigravity, Claude Code, Codex, OpenCode e similares), sem exigir custo adicional de API própria.
- 🟡 **Hierarquia de agentes inspirada em estúdios de jogos (3 Tiers)**:
  - 🟡 **Tier 1 — Diretores**: Creative Director, Technical Director, Producer.
  - 🟡 **Tier 2 — Líderes de Departamento**: Game Designer, Lead Programmer, Art Director, Audio Director, Narrative Director, QA Lead, Release Manager.
  - 🟡 **Tier 3 — Especialistas**: Gameplay Programmer, Engine Programmer, AI Programmer, UI/UX Designer, 2D Artist, Animator, Sound Designer, Composer, QA Tester *(mantendo extensibilidade para outros especialistas como 3D Artist em versões futuras)*.
- 🟡 **Pipeline sequencial de 7 fases com checkpoints obrigatórios e comandos dedicados**:
  - 🟡 Fase 1 — **Ideação & Conceito** (`/start`): conduz entrevista adaptada ao nível de clareza da ideia e gera `game-brief.md`.
  - 🟡 Fase 2 — **Design / GDD** (`/design-gdd`): gera `gdd.md` cobrindo mecânicas, sistemas, narrativa, direção de arte e áudio.
  - 🟡 Fase 3 — **Prototipagem** (`/prototype`): escolha agnóstica e configuração guiada de engine/ambiente pelo Technical Director + geração de protótipo jogável mínimo com placeholder art.
  - 🟡 Fase 4 — **Produção de Arte & Áudio** (`/art-pipeline`): conduz produção/importação de assets 2D e áudio (procedurais, gratuitos ou via prompts estruturados) em etapas pequenas.
  - 🟡 Fase 5 — **Implementação / Produção** (`/implement-feature <nome>`): implementa uma feature por vez com salvamento de checkpoint e documentação atualizada para respeitar sessões curtas e limite diário de tokens.
  - 🟡 Fase 6 — **QA & Testes** (`/qa-run`): gera plano de testes, critérios de aceitação, executa verificações e registra/valida correção de bugs.
  - 🟡 Fase 7 — **Polimento & Lançamento** (`/polish-release`): conduz polimento final, geração de build final, checklist guiado de lançamento/loja para publicação e venda, e documentação pós-lançamento.
- 🟡 **Sistema de memória documental em `.md` e checkpoints retomáveis**: persistência atômica do estado da fase/feature atual e artefatos leves e modulares para que a IA mantenha contexto consistente entre sessões diferentes sem reler todo o histórico.
- 🟡 **Experiência guiada para iniciantes no terminal**: perguntas simples em linguagem acessível, sem pressupor conhecimento prévio de programação ou engines de jogos.

---

## 5. Não-objetivos (out)

🟡 Itens explicitamente **fora** do escopo da v1 do GameForge:

- 🟡 **Interface gráfica Web ou Desktop**: a v1 é focada 100% em terminal/CLI e arquivos Markdown (`.md`).
- 🟡 **Jogos 3D complexos ou multiplayer online**: a v1 foca em jogos **2D e single-player**, viabilizando o objetivo de concluir o primeiro jogo publicável em até 30 dias.
- 🟡 **Publicação automática em lojas via API** (ex.: Steamworks API, itch.io API): a v1 entrega a build pronta + checklist guiado de publicação manual.
- 🟡 **Geração paga de modelos 3D ou vídeo complexos**: a v1 prioriza assets 2D e áudio procedurais, gratuitos ou criados via prompts estruturados.
- 🟡 **Chamadas diretas pagas a APIs de LLM**: a v1 opera sobre o assistente de IA já usado pelo usuário (via Agent Skills), sem exigir chave de API extra.

---

## 6. Restrições

🟡 Restrições técnicas e operacionais confirmadas, além de pontos ainda em aberto:

| Tipo | Descrição |
|---|---|
| 🟡 Técnica | 🟡 Arquitetura híbrida estilo Reversa: CLI modular em **Python 3.10+** (estado, checkpoints, templates, validação) + **Agent Skills em Markdown** compatíveis com Gemini CLI, Antigravity, Claude Code e outras IAs compatíveis com Agent Skills, sem necessidade de pagar chave de API separada. Foco em terminal/CLI, jogos 2D/single-player e baixo consumo de tokens. |
| 🟡 Prazo | 🟡 Prazo de entrega do próprio orquestrador: [INDEFINIDO, validar com usuário]. Marco pós-entrega definido: concluir >= 1 jogo publicável em até 30 dias após o orquestrador ficar pronto. |
| 🟡 Compliance | 🟡 [INDEFINIDO, validar com usuário] (nenhuma exigência regulatória, licenciamento específico ou restrição legal informada até o momento). |
| 🟡 Orçamento | 🟡 Operação desenhada para evitar custos extras de API de LLM separada e ferramentas pagas de geração de assets 3D/vídeo, respeitando o limite diário de tokens do plano já usado pelo usuário; orçamento adicional para taxas de lojas: [INDEFINIDO, validar com usuário]. |

---

## 7. Dependências externas

🟡 Dependências de ecossistema necessárias para operação do GameForge:

- 🟡 **Runtime Python 3.10+** instalado localmente no computador do usuário para execução do CLI modular.
- 🟡 **Agente/CLI de IA compatível com Agent Skills em Markdown** (ex.: Gemini CLI, Antigravity, Claude Code, Codex ou OpenCode) já instalado pelo usuário.
- 🟡 **Engine de jogo 2D escolhida sob demanda (agnóstico)**: o *Technical Director* avalia o `game-brief.md` e `gdd.md` e escolhe a engine mais adequada ao projeto (ex.: Godot 4, HTML5/Phaser, Pygame, Love2D, etc.), guiando a instalação/configuração inicial automaticamente.

---

## 8. Riscos

🟡 Riscos derivados das premissas críticas do `ideation.md`, do perfil iniciante em `personas.md` e das restrições técnicas:

| Risco | Impacto | Probabilidade | Mitigação proposta |
|---|---|---|---|
| 🟡 A IA não conseguir gerar código jogável e assets funcionais sem intervenção técnica de programação do usuário | 🟡 Alto | 🟡 Média | 🟡 Restringir o escopo da v1 a jogos 2D/single-player, dividir cada etapa em passos pequenos (`/implement-feature`), usar templates validados e testes automatizados em `/qa-run` antes de avançar de fase. |
| 🟡 Usuário iniciante se perder no terminal ou entre os 7 comandos e 3 tiers de agentes | 🟡 Alto | 🟡 Média | 🟡 Expor um comando único de orientação/retomada no CLI e fluxo guiado por menus simples, mantendo a hierarquia de agentes abstraída pelo orquestrador conforme a fase ativa. |
| 🟡 Perda de contexto da IA ou estouro do limite diário de tokens conforme o jogo cresce | 🟡 Alto | 🟡 Alta | 🟡 Modularizar artefatos em arquivos `.md` enxutos por fase/feature, carregar apenas o contexto mínimo necessário para a etapa ativa e salvar checkpoints atômicos a cada passo. |
| 🟡 Divergência de comportamento entre diferentes engines de IA (Gemini CLI, Antigravity, Claude Code, etc.) ao interpretar Agent Skills | 🟡 Médio | 🟡 Média | 🟡 Concentrar estado, validação estrutural e checkpoints determinísticos no CLI Python, mantendo os arquivos de skills em formato padrão Agent Skills simples e portável. |
| 🟡 Escolha agnóstica de engine de jogo gerar falhas de setup no PC de um usuário leigo | 🟡 Alto | 🟡 Média | 🟡 Definir critérios objetivos para o *Technical Director* priorizar engines 2D gratuitas, leves e com setup automatizável por CLI, validando o ambiente antes de iniciar o `/prototype`. |

---

## 9. Critérios de aceite (alto nível)

🟡 Critérios de aceite orientados à persona principal (**Criador de Jogos Iniciante**):

- 🟡 **Dado** um usuário iniciante no terminal sem conhecimento de programação de jogos, **Quando** ele executa `/start` e responde às perguntas guiadas sobre sua ideia, **Então** o GameForge cria o projeto, registra o checkpoint inicial e gera um `game-brief.md` claro e estruturado.
- 🟡 **Dado** um projeto GameForge em andamento interrompido por falta de tempo ou limite diário de tokens, **Quando** o usuário retorna em uma nova sessão e retoma o orquestrador, **Então** o sistema identifica exatamente a fase/feature salva no checkpoint e carrega apenas a documentação `.md` necessária para continuar sem retrabalho.
- 🟡 **Dado** um projeto 2D/single-player que concluiu as fases `/start` até `/qa-run` implementando uma feature por vez, **Quando** o usuário executa `/polish-release`, **Então** o GameForge guia o polimento final e produz uma build jogável acompanhada de checklist guiado de lançamento/loja e documentação completa do jogo.
- 🟡 **Dado** diferentes assistentes compatíveis com Agent Skills (ex.: Gemini CLI, Antigravity, Claude Code), **Quando** o pacote de skills do GameForge é instalado junto ao CLI Python 3.10+, **Então** o pipeline das 7 fases e os checkpoints funcionam de forma consistente sem exigir chave de API paga separada.

---

## Pendências de cobertura

🟡 Itens ainda marcados como `[INDEFINIDO, validar com usuário]` (opcionais para a decomposição técnica, mas recomendados para revisão futura):

1. 🟡 **Seção 3 — Métricas de sucesso (escala):** meta numérica de `X` jogos em 3 meses além do marco inicial de >= 1 jogo em 30 dias.
2. 🟡 **Seção 6 — Restrições (Prazo do orquestrador, Compliance e Orçamento de lojas):** prazo desejado para construir o GameForge, licenciamento (ex.: MIT) e eventual limite de orçamento para taxas de publicação em lojas.

---

Gerado por reversa-drafter em 2026-12-17T22:16:12-03:00
Fontes: ideation.md, personas.md
