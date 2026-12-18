# Requirements: Consultor Agnóstico de Engine e Setup (`engine-adapter-advisor`)

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `engine-adapter-advisor` fornece ao *Technical Director* e ao Criador de Jogos Iniciante o diagnóstico automático do ambiente local, perfis de referência para motores (engines) de jogos 2D mais um modo agnóstico customizado, a geração do documento técnico `docs/game/tech-stack.md` e comandos uniformes (`gameforge run`, `gameforge test`, `gameforge build`). Ele resolve o principal ponto de travamento de iniciantes ao sair do Game Design Document (GDD) para o primeiro protótipo jogável sem precisar decorar comandos específicos de cada engine.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#7-dependencias-externas` | Estabelece escolha agnóstica de engine 2D sob demanda pelo *Technical Director* conforme o `gdd.md` e configuração guiada do ambiente. | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona é totalmente leiga em programação e engines, sabe apenas usar computador e comandos básicos no terminal, e precisa rodar o protótipo com atrito mínimo. | 🟡 |
| `_reversa_sdd/sdd/engine-adapter-advisor.md#6-requisitos-funcionais` | Especifica `env check`, `engine profiles`, `engine select` (gerando `docs/game/tech-stack.md` + `commands` em `state.json`), `env verify`, wrappers `run`/`test`/`build` e modo `custom`. | 🟡 |
| `_reversa_sdd/sdd/engine-adapter-advisor.md#14-open-questions` | Dúvida `OQ-01` esclarecida em `/reversa-clarify`: incluir empacotamento desktop (Electron/Tauri) no comando padrão `build` do perfil `web-html5`. | 🟢 |
| `_reversa_sdd/addenda/001-cli-state-engine.md#impacto-por-artefato-da-extracao` | Confirma que `.gameforge/state.json` já possui o campo `selected_engine`, escrita atômica UTF-8 sem marca de ordem de bytes (BOM) e proteção de caminhos. | 🟢 |
| `_reversa_sdd/addenda/002-artifact-templates-validator.md#impacto-por-artefato-da-extracao` | Confirma que artefatos em `docs/game/` podem ser registrados no mapa `state.artifacts` e integrados ao manifesto de contexto. | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Abrir, testar e empacotar seu jogo 2D digitando comandos simples e iguais em qualquer projeto, sem precisar entender como cada engine funciona por baixo. | Executa `gameforge env check`, aprova a engine 2D recomendada, verifica `AMBIENTE PRONTO` com `gameforge env verify` e abre o jogo digitando `gameforge run`. |
| Technical Director, Lead Programmer e Release Manager (agentes de IA) | Escolher a engine de menor atrito para o computador do usuário e registrar comandos padronizados de execução, teste e build. | Lê o relatório JSON de `gameforge env check --json`, seleciona um perfil de referência ou `custom` e grava `docs/game/tech-stack.md` mais os comandos no estado do projeto. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** O diagnóstico de ambiente (`gameforge env check`) opera em modo estritamente somente leitura: detecta Sistema Operacional (SO), versão do runtime local e disponibilidade na variável de busca de executáveis (PATH) de ferramentas comuns (`python3`, `node`, `npm`, `godot`, `love`, `git`) sem instalar nem alterar arquivos do computador do usuário. 🟡
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#61-requisitos-principais`
   - Tipo: nova
2. **RN-02:** O catálogo de perfis 2D de referência contém ao menos 3 perfis gratuitos e acessíveis (`web-html5`, `pygame`, `godot4-2d`) com requisitos de ambiente, gêneros recomendados, dificuldade de setup, plataformas de exportação e comandos padrão (`verify`, `run`, `test`, `build`), mantendo suporte aberto ao modo agnóstico `custom`. 🟡
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#61-requisitos-principais`
   - Tipo: nova
3. **RN-03:** A seleção de engine (`gameforge engine select`) grava atomicamente `selected_engine` e o mapa `engine_commands` (`setup`, `verify`, `run`, `test`, `build`) em `.gameforge/state.json`, gera `docs/game/tech-stack.md` com justificativa da escolha e registra `"tech-stack"` em `state.artifacts`. 🟡
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#61-requisitos-principais`
   - Tipo: nova
4. **RN-04:** Nenhum comando externo executado por `gameforge run`, `gameforge test`, `gameforge build` ou `gameforge env verify` pode rodar ocultamente: o sistema deve exibir exatamente a linha de comando que será executada antes de iniciá-la e nunca executar escalada de privilégios administrativos automaticamente. 🟡
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#7-requisitos-nao-funcionais` e `#12-seguranca-e-privacidade`
   - Tipo: nova
5. **RN-05:** Caso `gameforge run`, `gameforge test` ou `gameforge build` seja invocado antes da seleção de engine ou com comando vazio/ausente, o sistema deve bloquear a execução com mensagem amigável em português orientando configurar a engine na Fase 3 (`/prototype`). 🟡
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#11-edge-cases-e-tratamento-de-erros`
   - Tipo: nova
6. **RN-06:** Se um executável de engine desaparecer do ambiente entre sessões (por exemplo, desinstalado ou ambiente virtual removido), o sistema deve informar a ausência com clareza e sugerir `gameforge env verify` sem corromper `.gameforge/state.json`. 🟡
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#11-edge-cases-e-tratamento-de-erros`
   - Tipo: nova
7. **RN-07:** O perfil de referência `web-html5` já deve contemplar empacotamento desktop (Electron ou Tauri) em seu contrato padrão de `build` e em sua lista de plataformas de exportação (`web`, `windows`, `linux`, `macos`), incluindo também a verificação de pré-requisitos de empacotamento desktop nas orientações geradas em `docs/game/tech-stack.md`. 🟢
   - Origem no legado: `_reversa_sdd/sdd/engine-adapter-advisor.md#14-open-questions`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve executar diagnóstico local somente leitura (`gameforge env check [--json]`) identificando SO, versão do runtime e disponibilidade + versão das ferramentas (`python3`, `node`, `npm`, `godot`, `love`, `git`) com timeout individual ≤ 500 milissegundos por binário. | Must | Dado qualquer terminal compatível, quando `gameforge env check --json` é executado, então retorna JSON válido com `os_name`, `python_version` e `detected_tools` em menos de 2 segundos sem modificar arquivos do sistema. | 🟡 |
| RF-02 | O sistema deve listar os perfis 2D de referência e a opção `custom` (`gameforge engine profiles [--json]`), além de sugerir perfis mais adequados ao ambiente detectado (`gameforge engine recommend [--genre <genero>] [--json]`). | Must | Dado o comando `gameforge engine profiles --json`, então a saída lista `web-html5`, `pygame`, `godot4-2d` e `custom` com requisitos, dificuldade de setup, plataformas de exportação e comandos padrão. | 🟡 |
| RF-03 | O sistema deve registrar a engine escolhida e seus comandos padronizados (`gameforge engine select <perfil> [--rationale "..."] [--verify-cmd "..."] [--run-cmd "..."] [--test-cmd "..."] [--build-cmd "..."]`), gerando `docs/game/tech-stack.md` e atualizando `.gameforge/state.json`. | Must | Dado um projeto inicializado, quando `gameforge engine select web-html5 --rationale "Zero instalacao"` é executado, então `state.json` grava `selected_engine = "web-html5"` e `engine_commands`, e `docs/game/tech-stack.md` é criado atomicamente. | 🟡 |
| RF-04 | O sistema deve executar verificação de prontidão do ambiente para a engine selecionada (`gameforge env verify [--json]`), retornando `READY` quando o comando `verify` concluir com sucesso ou passos copiáveis de instalação para o SO detectado quando falhar. | Must | Dado um projeto com engine configurada cujo comando `verify` retorna código `0`, quando `gameforge env verify --json` é executado, então retorna `ready = true`; quando o executável está ausente, retorna `ready = false` e instruções de instalação para o SO atual. | 🟡 |
| RF-05 | O usuário deve poder executar, testar e empacotar o jogo usando comandos uniformes agnósticos (`gameforge run`, `gameforge test`, `gameforge build`), exibindo o comando antes de executá-lo e propagando a saída e o código de retorno. | Must | Dado um projeto com `engine_commands.run` configurado, quando o usuário executa `gameforge run`, então o sistema imprime o comando, executa-o no diretório do projeto e propaga o código de saída real. | 🟡 |
| RF-06 | O sistema deve permitir selecionar uma engine 2D arbitrária via `--engine custom` (ou `gameforge engine select custom`) exigindo definição explícita de `--verify-cmd`, `--run-cmd`, `--test-cmd` e `--build-cmd`. | Should | Dado um projeto configurado com `gameforge engine select custom --verify-cmd "..." --run-cmd "..." --test-cmd "..." --build-cmd "..."`, então `env verify`, `run`, `test` e `build` funcionam integralmente usando os comandos declarados. | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | O comando `gameforge env check` deve concluir em menos de 2 segundos, aplicando timeout rígido de ≤ 500 milissegundos por binário sondado para nunca travar o terminal. | `_reversa_sdd/sdd/engine-adapter-advisor.md#7-requisitos-nao-funcionais` (RNF-01). | 🟡 |
| Transparência | 100% dos comandos disparados por `gameforge run`, `gameforge test`, `gameforge build` e `gameforge env verify` devem ser exibidos integralmente no terminal antes da execução. | `_reversa_sdd/sdd/engine-adapter-advisor.md#7-requisitos-nao-funcionais` (RNF-02). | 🟡 |
| Portabilidade | A sondagem de ferramentas e execução de comandos deve funcionar em Linux, Windows e macOS usando apenas recursos multiplataforma da biblioteca padrão, sem sintaxe exclusiva de shell. | `_reversa_sdd/sdd/engine-adapter-advisor.md#7-requisitos-nao-funcionais` (RNF-03). | 🟡 |
| Extensibilidade | O núcleo do módulo deve manter zero acoplamento fixo a uma única engine de jogos, operando exclusivamente sobre perfis declarativos e o contrato `engine_commands`. | `_reversa_sdd/sdd/engine-adapter-advisor.md#7-requisitos-nao-funcionais` (RNF-04). | 🟡 |
| Segurança | O diagnóstico de ambiente nunca lê nem registra variáveis de ambiente secretas ou credenciais, e nenhuma instalação automática com privilégios elevados é executada. | `_reversa_sdd/sdd/engine-adapter-advisor.md#12-seguranca-e-privacidade`. | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Inspecionar ambiente local com timeout protegido (RF-01, RN-01)
  Dado um terminal em Linux, Windows ou macOS com Python 3.10+
  Quando o usuário executa "gameforge env check --json"
  Então a saída contém JSON válido com os_name, python_version e o status das 6 ferramentas sondadas
  E nenhum arquivo do sistema é criado ou alterado

Cenário: Listar perfis 2D de referência e recomendar stack pelo ambiente (RF-02, RN-02)
  Dado o CLI do GameForge instalado
  Quando o usuário executa "gameforge engine profiles --json"
  Então a saída contém os perfis "web-html5", "pygame", "godot4-2d" e "custom" com comandos padrão

Cenário: Selecionar engine 2D e gerar docs/game/tech-stack.md (RF-03, RN-03)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge engine select web-html5 --rationale 'Leve e sem instalacao pesada'"
  Então ".gameforge/state.json" armazena selected_engine igual a "web-html5" e o mapa engine_commands completo
  E "docs/game/tech-stack.md" é criado atomicamente e registrado em state.artifacts

Cenário: Verificar prontidão do ambiente e executar wrapper uniforme (RF-04, RF-05, RN-04)
  Dado um projeto configurado com engine custom cujo comando verify e run retornam sucesso
  Quando o usuário executa "gameforge env verify" e em seguida "gameforge run"
  Então o sistema exibe cada comando antes de executá-lo, reporta READY e propaga código de saída 0

Cenário: Bloquear gameforge run antes da seleção de engine (RF-05, RN-05, EC-02)
  Dado um projeto recém-inicializado na Fase 1 sem engine selecionada
  Quando o usuário executa "gameforge run"
  Então o sistema bloqueia com código de saída 1 e orienta configurar a engine na Fase 3 ("/prototype")

Cenário: Tratar binário travado por timeout durante env check (EC-01)
  Dado um executável no PATH que excede o timeout de 500 milissegundos ao responder "--version"
  Quando "gameforge env check --json" é executado
  Então o processo pendente é encerrado, a ferramenta é marcada com status "timeout" e as demais ferramentas são sondadas normalmente

Cenário: Tratar executável removido entre sessões sem corromper state.json (RN-06, EC-03)
  Dado um projeto cujo comando "run" aponta para um executável que não existe mais no PATH
  Quando o usuário executa "gameforge run"
  Então o sistema informa ausência do executável, sugere "gameforge env verify" e mantém ".gameforge/state.json" intacto

Cenário: Exigir comandos explícitos no modo agnóstico custom (RF-06)
  Dado um projeto inicializado
  Quando o usuário executa "gameforge engine select custom" sem informar "--run-cmd"
  Então o sistema recusa a seleção com código de saída 1 indicando quais flags obrigatórias faltam
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 e RF-04 (`env check` somente leitura e `env verify` com guia de instalação) | Must | Evita que o usuário iniciante trave no setup da engine antes do primeiro protótipo. |
| RF-02 e RF-03 (Perfis 2D de referência, seleção e geração de `docs/game/tech-stack.md`) | Must | Materializa a escolha agnóstica do *Technical Director* de forma rastreável em `.md` e JSON. |
| RF-05 (Wrappers uniformes `gameforge run`, `test`, `build`) | Must | Elimina a necessidade do usuário decorar comandos diferentes para cada engine. |
| RF-06 (Modo agnóstico `custom`) | Should | Garante liberdade total para o *Technical Director* adotar qualquer engine 2D além das 3 de referência. |

## 9. Esclarecimentos

### Sessão 2026-12-17

- **Q:** Sobre `RN-07`: qual deve ser o foco do comando `build` no perfil `web-html5` na v1?
  **R:** Já incluir empacotamento desktop (Electron/Tauri) no comando padrão `build` do perfil `web-html5`.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para o módulo `engine-adapter-advisor` | reversa |
| 2026-12-17 | Dúvida `RN-07` esclarecida via `/reversa-clarify` (incluir empacotamento desktop Electron/Tauri no comando `build` do perfil `web-html5`) | reversa-clarify |
