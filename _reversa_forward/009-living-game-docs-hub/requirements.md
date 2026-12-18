# Requirements: Hub Vivo de Documentação de Jogos & Retomada Instantânea (`living-game-docs-hub`)

> Identificador: `009-living-game-docs-hub`
> Data: `2026-12-18`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `living-game-docs-hub` (v1.4) garante que **todo projeto inicializado pelo GameForge** — independentemente da engine (Web/HTML5, Pygame, Godot 4, Unity, Unreal Engine 5.9 ou Custom) — nasça com uma **arquitetura viva de documentação em Markdown anti-amnésia** inspirada no Reversa:

1. **Índice Mestre Compacto (`docs/GAME_INDEX.md`, sempre `<= 120` linhas):** ponto único de entrada para qualquer sessão de IA. Contém resumo executivo, engine/MCP, estado atual, **ponto exato de retomada** e índices com links e progresso (`[x]/[total]`) para todos os MDs modulares do jogo.
2. **História & Diário de Concepção (`docs/story/historia.md`):** guarda a narrativa, o que foi pensado e decisões criativas, atualizado continuamente pela IA orquestrada pelo GameForge.
3. **MDs Modulares por Domínio (`docs/mechanics/`, `docs/world/`, `docs/enemies/`, `docs/systems/`):** cada mecânica (ex.: andar, pular, tiro do inimigo), cenário, inimigo ou sistema ganha seu próprio `.md` com **perguntas guiadas de descoberta** ("o que precisa, o que quer, como fazer"), além das seções vivas **"O que Está Certo"**, **"O que Já Foi Feito"** e **"O que Ainda Falta Fazer"**.
4. **Retomada Instantânea (`gameforge resume` + Agent Skill `gameforge-docs-hub`):** permite fechar o prompt e reabrir em uma nova sessão retomando imediatamente de onde parou, lendo apenas `docs/GAME_INDEX.md` + o MD ativo.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#4-escopo-in` | Documentação viva em `.md` com economia de tokens e retomada entre sessões sem perda de contexto. | 🟢 |
| `_reversa_sdd/addenda/001-cli-state-engine.md` | `init_project` cria a estrutura inicial do workspace e `.gameforge/state.json`; `build_context_manifest` limita contexto em Fase 5 (`<= 4` arquivos). | 🟢 |
| `_reversa_sdd/addenda/003-studio-agents-registry.md` | `skills_installer.py` gera e audita Agent Skills portáveis (`<= 250` linhas por arquivo) em `.agents/skills/` e demais plataformas. | 🟢 |
| `_reversa_sdd/addenda/005-pipeline-orchestrator.md` | `pipeline.py` coordena fila de features e `gameforge next`. | 🟢 |
| `_reversa_sdd/addenda/008-interactive-wizard.md` | `wizard.py` expõe todas as áreas operacionais por menus numerados. | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos (2D/3D em qualquer engine) | Criar mecânicas, cenários e inimigos de forma guiada pela IA sem perder contexto ao fechar e reabrir o chat. | Cria o projeto (`gameforge init meu-jogo`), abre a IA em qualquer sessão, a IA lê `docs/GAME_INDEX.md`, pergunta qual mecânica construir (ex.: "inimigo-atirador"), faz perguntas de alinhamento, registra em `docs/enemies/inimigo-atirador.md` o que está certo, feito e pendente, e sincroniza o índice mestre. No dia seguinte, abre um novo prompt e retoma exatamente de onde parou com `gameforge resume`. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01 (Criação obrigatória no `init`):** `init_project()` deve sempre criar `docs/GAME_INDEX.md`, `docs/story/historia.md` e os diretórios `docs/story/`, `docs/mechanics/`, `docs/world/`, `docs/enemies/` e `docs/systems/`, registrando `game-index` e `story` em `state.artifacts`, independentemente da engine que será escolhida depois. 🟢
2. **RN-02 (Teto rígido do índice mestre):** `docs/GAME_INDEX.md` deve permanecer sempre compacto (`<= 120` linhas por padrão, configurável via `--max-lines >= 40`), funcionando exclusivamente como mapa de índices, resumo e ponteiro de retomada — detalhes longos ficam nos MDs específicos. 🟢
3. **RN-03 (Progresso calculado de artefatos físicos):** ao sincronizar `docs/GAME_INDEX.md` ou listar documentos do hub, a contagem de itens aprovados (`o que está certo`), concluídos (`- [x]`) e pendentes (`- [ ]`) deve ser lida dos arquivos `.md` reais em disco, evitando metadados defasados. 🟢
4. **RN-04 (Descoberta guiada antes de implementar):** todo documento modular criado no hub (`mechanic`, `world`, `enemy`, `system`) deve incluir perguntas de alinhamento contextualizadas para aquela categoria (ex.: controles/sensação para mecânica; comportamento/ataque/dano para inimigo; ambientação/colisões para cenário), e os Agent Skills do GameForge devem instruir a IA a perguntar antes de codar e atualizar o `.md` durante e após a execução. 🟢
5. **RN-05 (Sincronização automática):** operações de estado relevantes (`save_checkpoint`, `select_engine`, `add_feature`, `start_feature`, `pause_feature`, `complete_feature`, criação/atualização de docs do hub e notas de história) devem manter `docs/GAME_INDEX.md` atualizado automaticamente sem corromper o projeto se o arquivo ainda não existir em workspaces legados. 🟢
6. **RN-06 (Retrocompatibilidade do manifesto de contexto):** `build_context_manifest()` deve continuar respeitando o teto `<= 4` arquivos em `"files"` na Fase 5 e expor `"game_index"` como campo de primeira classe apontando para `docs/GAME_INDEX.md`. 🟢

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | `init_project` cria automaticamente `docs/GAME_INDEX.md`, `docs/story/historia.md` e as pastas `docs/story/`, `docs/mechanics/`, `docs/world/`, `docs/enemies/`, `docs/systems/`. | Must | Dado `gameforge init meu-jogo`, então `docs/GAME_INDEX.md` (`<= 120` linhas) e `docs/story/historia.md` existem e estão registrados em `.gameforge/state.json`. | 🟢 |
| RF-02 | Subcomandos `gameforge hub create|update|list|sync|questions` para gerenciar MDs modulares nas categorias `mechanic`, `world`, `enemy`, `system` e `story`. | Must | Dado `gameforge hub create mechanic andar-pular --title "Andar e Pular"`, cria `docs/mechanics/andar-pular.md` com seções de descoberta, "O que Está Certo", "O que Já Foi Feito" e "O que Ainda Falta Fazer", e atualiza o índice em `docs/GAME_INDEX.md`. | 🟢 |
| RF-03 | `gameforge hub update` permite atualizar status (`planned`, `in_progress`, `done`, `blocked`), adicionar itens em `--approved`, `--done`, `--todo`, registrar `--note` datada e marcar foco ativo (`--active`), sincronizando `docs/GAME_INDEX.md`. | Must | Dado `gameforge hub update enemy inimigo-tiro --status in_progress --approved "Detecção de visão" --done "Prefab base" --todo "Cadência de tiro" --active`, o MD e `docs/GAME_INDEX.md` refletem exatamente os itens e contagens `[x]/[total]`. | 🟢 |
| RF-04 | Subcomando `gameforge story note "<texto>" [--summary "<sinopse>"]` atualiza a história/diário vivo em `docs/story/historia.md` e sincroniza o resumo no `docs/GAME_INDEX.md`. | Must | Dado `gameforge story note "Decidimos câmera isométrica"`, a nota datada aparece em `docs/story/historia.md` e a sinopse (se informada) atualiza `docs/GAME_INDEX.md`. | 🟢 |
| RF-05 | Subcomando `gameforge resume [--json]` gera um briefing instantâneo de retomada de sessão contendo caminho de `docs/GAME_INDEX.md`, foco ativo (`active_doc` ou `active_feature`), último checkpoint, pendências abertas do MD ativo e próxima ação/perguntas guiadas. | Must | Dado um projeto pausado com uma mecânica `in_progress` e itens `[ ]`, ao rodar `gameforge resume --json` em uma nova sessão, retorna exatamente `index_path`, `active_doc`, pendências abertas e próximos passos sem precisar ler histórico de chat anterior. | 🟢 |
| RF-06 | Novo Agent Skill `gameforge-docs-hub` (`/game-doc`) + atualização do orquestrador `gameforge/SKILL.md` ensinando a IA a sempre iniciar por `docs/GAME_INDEX.md` + `gameforge resume --json`, guiar o usuário com perguntas e manter os MDs sempre atualizados. | Must | `audit_skill_bundle()` passa 100% (`<= 250` linhas por skill) e `gameforge/SKILL.md` referencia explicitamente `docs/GAME_INDEX.md` e `gameforge resume`. | 🟢 |
| RF-07 | Integração do Hub Vivo de Documentação e Retomada no `gameforge wizard`. | Should | O menu do wizard permite criar/atualizar mecânicas/cenários/inimigos, anotar na história e visualizar o resumo de retomada instantânea. | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Economia de Tokens | `docs/GAME_INDEX.md` nunca excede 120 linhas por padrão (`<= ~1200` tokens). | Evita amnésia e estouro de contexto em projetos grandes (Unity/Unreal/Godot). | 🟢 |
| Atomicidade e Segurança | Escritas atômicas UTF-8 sem BOM + validação anti path-traversal via `safe_resolve_relative`. | Consistência com Módulo 1 (`io_utils.py`). | 🟢 |
| Zero Dependências | 100% biblioteca padrão Python 3.10+. | Restrição arquitetural do PRD. | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Projeto novo já nasce com índice mestre compacto e história viva (RF-01, RN-01, RN-02)
  Dado uma pasta vazia
  Quando executo "gameforge init rpg-espacial"
  Então "docs/GAME_INDEX.md" e "docs/story/historia.md" são criados automaticamente
  E "docs/GAME_INDEX.md" possui no máximo 120 linhas e aponta para "docs/story/historia.md"

Cenário: Criar e evoluir mecânica e inimigo mantendo índice sincronizado (RF-02, RF-03, RN-03)
  Dado um projeto inicializado
  Quando crio a mecânica "andar" e o inimigo "inimigo-tiro" com itens aprovados, feitos e pendentes
  Então "docs/mechanics/andar.md" e "docs/enemies/inimigo-tiro.md" contêm perguntas de alinhamento e listas estruturadas
  E "docs/GAME_INDEX.md" lista ambos nos respectivos índices com status e progresso real

Cenário: Retomada instantânea ao fechar e reabrir o prompt (RF-05)
  Dado um projeto com o inimigo "inimigo-tiro" ativo e 2 tarefas pendentes
  Quando executo "gameforge resume --json" em uma nova sessão
  Então o retorno aponta "docs/GAME_INDEX.md", "docs/enemies/inimigo-tiro.md", as 2 pendências e o próximo passo recomendado
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 a RF-06 | Must | Núcleo anti-amnésia pedido pelo usuário para qualquer engine e retomada entre sessões. |
| RF-07 | Should | Facilita uso via `gameforge wizard`. |

## 9. Esclarecimentos

> Nenhuma dúvida `[DÚVIDA]` aberta; todos os requisitos derivam diretamente da solicitação do usuário e das APIs existentes do GameForge.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-18 | Versão inicial gerada por `/reversa-requirements` para a feature `009-living-game-docs-hub` | reversa |
