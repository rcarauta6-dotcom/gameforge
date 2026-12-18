# Requirements: Assistente Interativo Guiado no Terminal (`interactive-wizard`)

> Identificador: `008-interactive-wizard`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `interactive-wizard` (v1.3) adiciona o comando `gameforge wizard`, um menu interativo numerado em português simples no terminal que integra todos os 7 módulos anteriores do GameForge. Ele permite que o Criador de Jogos Iniciante inicialize projetos, instale Agent Skills, consulte o próximo passo, crie/valide documentos, selecione a engine 2D, gere o starter, produza sprites e sons procedurais e gerencie features/checkpoints apenas digitando números, sem precisar decorar subcomandos ou flags.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/ideation.md#premissas-a-validar` | Premissa crítica nº 2: uma pessoa que não sabe programar jogos precisa conduzir todo o pipeline sem se perder. | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona sabe usar computador e comandos básicos no terminal, tem pouco tempo livre e desconhece programação e engines de jogos. | 🟡 |
| `_reversa_sdd/addenda/001-cli-state-engine.md` até `007-procedural-assets-generator.md` | Confirma todas as APIs internas já implementadas (`init_project`, `install_skills`, `recommend_next_action`, `init_template`, `validate_all_artifacts`, `build_context_digest`, `recommend_engines`, `select_engine`, `verify_environment`, `scaffold_project`, `generate_asset_pack`, `add_feature`/`start_feature`/`pause_feature`/`complete_feature`, `save_checkpoint`, `run_engine_command`, `render_agents_help`). | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Operar todo o GameForge digitando um único comando (`gameforge wizard`) e escolhendo opções numeradas em linguagem simples. | Abre o terminal em uma pasta vazia, digita `gameforge wizard`, escolhe o nome do jogo, a plataforma de Inteligência Artificial (IA), a engine 2D e gera starter + assets sem digitar nenhuma flag técnica. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** Ao iniciar `gameforge wizard` em um diretório sem projeto GameForge, o assistente oferece o fluxo guiado de primeira configuração (nome do jogo → `init_project` → escolha opcional da plataforma de IA para `install_skills`), encerrando limpo sem criar arquivos se o usuário cancelar. 🟢
   - Origem no legado: `_reversa_sdd/addenda/001-cli-state-engine.md` e `003-studio-agents-registry.md`
   - Tipo: nova
2. **RN-02:** Em um projeto já inicializado, o menu principal exibe o cabeçalho curto com nome do jogo, progresso (`N/7`), fase atual e o próximo comando recomendado (`recommend_next_action`), seguido de opções numeradas fixas (`1` a `7` e `0` para sair). 🟢
   - Origem no legado: `_reversa_sdd/addenda/005-pipeline-orchestrator.md`
   - Tipo: nova
3. **RN-03:** Qualquer erro de domínio retornado pelos módulos internos (`GameForgeError`) dentro do wizard é exibido em português amigável com sugestão de correção e devolve o usuário ao menu principal sem encerrar bruscamente nem mostrar stack trace. 🟢
   - Origem no legado: `_reversa_sdd/addenda/001-cli-state-engine.md`
   - Tipo: nova
4. **RN-04:** Entradas inválidas no menu (texto desconhecido ou número fora da faixa) exibem aviso curto pedindo nova escolha, e fim de entrada (EOF) ou `Ctrl+C` encerram o wizard com código de saída `0` de forma limpa. 🟢
   - Origem no legado: `_reversa_sdd/personas.md`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve disponibilizar o comando `gameforge wizard [--project-dir <dir>]` funcionando com menus numerados 100% em português simples e apenas biblioteca padrão da linguagem. | Must | Dado qualquer terminal compatível, quando `gameforge wizard` é executado com opção `0`, então encerra com código de saída `0` sem erros. | 🟢 |
| RF-02 | O wizard deve conduzir automaticamente o onboarding inicial quando `.gameforge/state.json` não existir na pasta (criar projeto + instalar Agent Skills para Antigravity, Gemini CLI, Claude Code, Codex, OpenCode ou Todos). | Must | Dado um diretório vazio com entrada simulada (`"meu-jogo"`, escolha de plataforma `1` Antigravity, depois `0`), quando `gameforge wizard` roda, então `.gameforge/state.json` e `.agents/skills/gameforge/SKILL.md` são criados. | 🟢 |
| RF-03 | O menu principal do wizard em projeto existente deve oferecer acesso guiado às 7 grandes áreas operacionais: (1) Próximo passo e contexto mínimo, (2) Documentos/Templates/Validação/Digest, (3) Engine 2D, verificação de ambiente e protótipo starter (`scaffold`), (4) Gerar sprites PNG e sons WAV (`assets`), (5) Fila de features e checkpoints, (6) Rodar/Testar/Build do jogo, (7) Conhecer os 19 agentes do estúdio, e (0) Sair. | Must | Dado um projeto inicializado, quando o usuário navega pelas opções do menu via entrada simulada, cada ação executa o módulo correspondente e retorna ao menu principal com resumo legível. | 🟢 |
| RF-04 | O wizard deve manter uma camada desacoplada com `input_fn` e `output_fn` injetáveis para permitir testes automatizados determinísticos de todos os submenus sem dependência de terminal interativo real (TTY). | Must | Dado `run_wizard(project_root, input_fn=..., output_fn=...)`, então todos os fluxos principais e de erro são validados em testes `unittest` em menos de 1 segundo. | 🟢 |
| RF-05 | O wizard deve tratar `GameForgeError`, entradas inválidas, `EOFError` e `KeyboardInterrupt` sem exibir stack traces brutos nem corromper arquivos do projeto. | Must | Dado um fluxo onde o usuário digita opção inválida `"xyz"` ou tenta rodar `gameforge run` antes de selecionar engine, então o wizard exibe mensagem amigável e continua operando até o usuário escolher `0`. | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Usabilidade | 100% das telas do wizard devem exibir opções numeradas claras em português simples, evitando exigir memorização de nomes de flags ou subcomandos. | `_reversa_sdd/personas.md`. | 🟢 |
| Portabilidade | O wizard usa exclusivamente `input()`/`print()` padrão sem bibliotecas de terminal dependentes de sistema operacional (`curses`), funcionando em Linux, Windows e macOS. | Consistência com `_reversa_sdd/prd.md#6-restricoes`. | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Onboarding completo em pasta vazia via wizard (RF-02, RN-01)
  Dado uma pasta vazia
  Quando o usuário executa "gameforge wizard", informa o nome "aventura-pixel", escolhe instalar skills para Antigravity e depois escolhe sair
  Então ".gameforge/state.json" e os 8 skills raiz + 19 agentes são criados em ".agents/skills/"
  E o comando termina com código de saída 0

Cenário: Selecionar engine, gerar starter e gerar pacote de assets pelo menu numerado (RF-03)
  Dado um projeto inicializado
  Quando o usuário entra no wizard, escolhe a opção de Engine/Starter (seleciona pygame e gera scaffold), depois escolhe Assets (paleta retro) e sai
  Então "docs/game/tech-stack.md", "main.py", "game_core.py" e "assets/assets-manifest.json" são criados sem o usuário digitar nenhuma flag

Cenário: Tratar opção inválida e erro de domínio sem derrubar o wizard (RF-05, RN-03, RN-04)
  Dado um projeto inicializado sem engine selecionada
  Quando o usuário digita "99" (opção inválida), depois tenta rodar o jogo (erro EngineNotConfiguredError) e por fim escolhe "0"
  Então o wizard exibe mensagens amigáveis em português sem stack trace e encerra normalmente com código 0
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01, RF-02, RF-03 (Onboarding inicial + menu numerado cobrindo os 7 módulos) | Must | Torna o GameForge acessível imediatamente para o Criador de Jogos Iniciante. |
| RF-04 e RF-05 (Injeção de I/O testável e resiliência contra erros/EOF) | Must | Garante estabilidade e cobertura automatizada completa. |

## 9. Esclarecimentos

> Nenhuma dúvida `[DÚVIDA]` aberta; todos os fluxos delegam diretamente para os 7 módulos já entregues e testados.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para a feature v1.3 `interactive-wizard` | reversa |
