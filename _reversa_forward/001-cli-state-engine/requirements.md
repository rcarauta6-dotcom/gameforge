# Requirements: Motor CLI, Estado e Checkpoints (`cli-state-engine`)

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `cli-state-engine` entrega a base de Interface de Linha de Comando (CLI) do GameForge para inicializar projetos de jogos, gravar e restaurar checkpoints (pontos de salvamento) de forma segura e montar o manifesto mínimo de documentação Markdown (`.md`) necessária em cada sessão. Ele atende o Criador de Jogos Iniciante e os assistentes de Inteligência Artificial (IA) que operam sobre o projeto, resolvendo a perda de contexto entre sessões curtas e o desperdício da cota diária de tokens.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#4-escopo-in` | Define o CLI modular em linguagem de execução local para inicialização, estado persistente, checkpoints retomáveis e redução do consumo de tokens. | 🟡 |
| `_reversa_sdd/prd.md#5-nao-objetivos-out` | Exclui interface gráfica Web/Desktop e chamadas pagas diretas a interfaces de modelos de linguagem na versão inicial. | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona usa computador doméstico no terminal, tem pouco tempo livre, possui limite diário de tokens e desconhece programação e motores de jogos. | 🟡 |
| `_reversa_sdd/sdd/cli-state-engine.md#6-requisitos-funcionais` | Detalha inicialização de projeto, checkpoints atômicos, status legível, manifesto mínimo de contexto, restauração (rollback) e saída estruturada. | 🟡 |
| `_reversa_sdd/sdd/cli-state-engine.md#11-edge-cases-e-tratamento-de-erros` | Define comportamento para estado corrompido, diretório sem permissão de escrita, artefato ausente e ambiente incompatível. | 🟡 |
| `_reversa_sdd/sdd/cli-state-engine.md#14-open-questions` | Política de retenção de snapshots (`OQ-01`) esclarecida em sessão `/reversa-clarify` (últimos 50 checkpoints + preservação de backups de rollback). | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Criar e concluir um jogo próprio profissional em sessões curtas sem se perder no terminal nem desperdiçar tokens. | Inicializa um projeto de jogo no terminal, pausa ao fim do tempo disponível ou da cota diária de tokens e retoma no dia seguinte sabendo exatamente qual comando executar. |
| Assistente de IA compatível com Agent Skills | Ler o estado atual do projeto e carregar somente os arquivos essenciais para executar a etapa ativa com precisão. | Consulta o status e o manifesto mínimo de contexto em formato estruturado antes de agir e grava um novo checkpoint ao encerrar o passo. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** O estado oficial do projeto de jogo reside em um arquivo local de metadados (`.gameforge/state.json`) no padrão JavaScript Object Notation (JSON) codificado em formato Unicode UTF-8 sem marca de ordem de bytes (BOM), contendo versão de esquema, nome do projeto, fase atual, status da fase, feature ativa, mapa de artefatos e identificador do último checkpoint. 🟡
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#9-modelo-de-dados`
   - Tipo: nova
2. **RN-02:** Toda gravação do arquivo de estado e de snapshots de checkpoint deve ser atômica (substituição completa do arquivo sem escrita parcial), garantindo preservação do estado anterior em caso de interrupção abrupta ou falha de disco. 🟡
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#61-requisitos-principais`
   - Tipo: nova
3. **RN-03:** O comando de inicialização nunca sobrescreve silenciosamente um projeto já inicializado; quando detecta estado pré-existente, aborta a criação e orienta o usuário a consultar o status ou retomar o projeto. 🟡
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#63-fluxos-alternativos`
   - Tipo: nova
4. **RN-04:** O manifesto mínimo de contexto da fase de produção (Fase 5) deve restringir a leitura obrigatória aos documentos indispensáveis da sessão ativa (resumo do jogo, documento de design ou seu resumo compacto, especificação da feature ativa e estado atual), mantendo no máximo 4 arquivos `.md` essenciais por feature ativa para economizar tokens. 🟡
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#3-goals-objetivos`
   - Tipo: nova
5. **RN-05:** Toda operação de restauração para um checkpoint anterior (rollback) deve criar previamente uma cópia de segurança (backup) do estado atual descartado antes de aplicar o snapshot escolhido. 🟡
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#61-requisitos-principais`
   - Tipo: nova
6. **RN-06:** O sistema nunca solicita, lê ou armazena credenciais pessoais, senhas ou chaves de acesso de serviços externos de modelos de linguagem no estado do projeto. 🟡
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#12-seguranca-e-privacidade`
   - Tipo: nova
7. **RN-07:** O diretório `.gameforge/checkpoints/` deve aplicar rotação automática mantendo os últimos 50 checkpoints regulares (removendo apenas os excedentes mais antigos) e preservando sempre todos os snapshots de backup criados por operações de rollback. 🟢
   - Origem no legado: `_reversa_sdd/sdd/cli-state-engine.md#14-open-questions`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve inicializar um novo workspace GameForge criando o diretório `.gameforge/`, o arquivo `.gameforge/state.json` válido, o diretório `.gameforge/checkpoints/` e a estrutura modular de documentação (`docs/game/`, `docs/features/`, `docs/qa/`). | Must | Dado um diretório sem projeto GameForge, quando o usuário executa `gameforge init meu-jogo`, então o arquivo `.gameforge/state.json` é criado em UTF-8 sem BOM com `project_name = "meu-jogo"`, `current_phase = "ideation"` e código de saída `0`. | 🟡 |
| RF-02 | O sistema deve gravar checkpoints de forma atômica registrando fase atual, feature ativa, carimbo de data e hora no padrão internacional ISO 8601, resumo do passo, mapa de artefatos e snapshot completo imutável em `.gameforge/checkpoints/`. | Must | Dado um projeto inicializado, quando o comando de salvar checkpoint é executado com fase e resumo, então `state.json` atualiza `last_checkpoint_id` e um arquivo de snapshot correspondente é criado em `.gameforge/checkpoints/` com código de saída `0`. | 🟡 |
| RF-03 | O sistema deve apresentar o status do projeto em linguagem simples em português, exibindo fase atual, contagem de fases concluídas dentre as 7 fases, último checkpoint gravado e o próximo comando recomendado. | Must | Dado um projeto com 1 fase concluída e checkpoint salvo, quando o usuário executa `gameforge status`, então o terminal exibe a fase atual, o progresso `1/7`, o último checkpoint e o comando sugerido para o próximo passo. | 🟡 |
| RF-04 | O sistema deve gerar um manifesto mínimo de contexto (`gameforge context`) listando apenas os caminhos de arquivos `.md` necessários para a fase ou feature ativa, sinalizando eventual arquivo ausente e informando estimativa de tamanho em caracteres e tokens. | Must | Dado um projeto na fase de implementação com 10 features concluídas e 1 feature ativa, quando `gameforge context` é executado, então o manifesto lista apenas os documentos essenciais da feature ativa (≤ 4 arquivos `.md`) e omite especificações de features concluídas não relacionadas. | 🟡 |
| RF-05 | O usuário deve poder restaurar o estado do projeto para um checkpoint anterior específico (`gameforge rollback <checkpoint-id>`), preservando backup automático do estado pré-restauração em `.gameforge/checkpoints/`. | Should | Dado um projeto com dois checkpoints salvos (`cp-001` e `cp-002`), quando o usuário executa `gameforge rollback cp-001`, então `state.json` retorna exatamente ao conteúdo de `cp-001` e um snapshot de backup do estado anterior é salvo no diretório de checkpoints. | 🟡 |
| RF-06 | O sistema deve fornecer saída estruturada opcional em JSON (`--json`) nos comandos de leitura (`status`, `context` e listagem de `checkpoints`) para consumo determinístico por assistentes de IA. | Must | Dado um projeto inicializado, quando o assistente executa `gameforge status --json`, `gameforge context --json` ou `gameforge checkpoint list --json`, então a saída padrão contém exclusivamente JSON válido e retorna código de saída `0`. | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | Cada comando local de leitura ou gravação de estado (`init`, `status`, `context`, `checkpoint`, `rollback`) deve concluir em menos de 200 milissegundos em computador doméstico padrão. | `_reversa_sdd/sdd/cli-state-engine.md#7-requisitos-nao-funcionais` (RNF-02). | 🟡 |
| Confiabilidade | 100% das gravações de `state.json` e snapshots de checkpoint devem ocorrer de maneira atômica em UTF-8 sem BOM com quebra de linha LF, alcançando taxa de integridade ≥ 99,9% após interrupções. | `_reversa_sdd/sdd/cli-state-engine.md#3-goals-objetivos` e `#7-requisitos-nao-funcionais` (RNF-03). | 🟡 |
| Portabilidade | O executável de linha de comando deve operar em sistemas operacionais Linux, Windows e macOS usando runtime local padrão sem exigir compilação nativa de dependências externas. | `_reversa_sdd/sdd/cli-state-engine.md#7-requisitos-nao-funcionais` (RNF-01) e `_reversa_sdd/prd.md#6-restricoes`. | 🟡 |
| Usabilidade | 100% das mensagens de erro esperadas no terminal devem exibir explicação clara em português e o comando sugerido de correção, sem rastreamentos técnicos brutos de exceção. | `_reversa_sdd/sdd/cli-state-engine.md#7-requisitos-nao-funcionais` (RNF-04) e `_reversa_sdd/personas.md`. | 🟡 |
| Segurança | O sistema deve validar todos os caminhos relativos de artefatos e checkpoints para impedir leitura ou escrita fora do diretório raiz do projeto (proteção contra travessia de diretórios). | `_reversa_sdd/sdd/cli-state-engine.md#12-seguranca-e-privacidade`. | 🟡 |
| Observabilidade | Todo checkpoint gravado deve registrar carimbo de data e hora ISO 8601, fase, feature ativa e resumo textual em histórico imutável local para auditoria de progresso e diagnóstico. | `_reversa_sdd/sdd/cli-state-engine.md#12-seguranca-e-privacidade`. | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Inicializar novo projeto GameForge em pasta vazia (RF-01)
  Dado um diretório local vazio com permissão de escrita
  Quando o usuário executa "gameforge init aventura-2d"
  Então o sistema cria ".gameforge/state.json", ".gameforge/checkpoints/", "docs/game/", "docs/features/" e "docs/qa/"
  E o arquivo ".gameforge/state.json" contém project_name igual a "aventura-2d" e current_phase igual a "ideation"
  E o comando termina com código de saída 0 exibindo o próximo passo "/start"

Cenário: Recusar inicialização sobre projeto já existente (RF-01, RN-03)
  Dado um diretório que já possui ".gameforge/state.json"
  Quando o usuário executa "gameforge init outro-nome"
  Então o sistema mantém ".gameforge/state.json" inalterado
  E o comando termina com código de saída diferente de 0 orientando executar "gameforge status"

Cenário: Salvar checkpoint atômico e listar histórico (RF-02, RF-06)
  Dado um projeto GameForge inicializado na fase "ideation"
  Quando o usuário executa o comando de salvar checkpoint com resumo "Brief inicial concluído"
  Então o sistema atualiza ".gameforge/state.json" com last_checkpoint_id e timestamp ISO 8601
  E o sistema cria um arquivo de snapshot imutável correspondente em ".gameforge/checkpoints/"
  E o comando "gameforge checkpoint list --json" retorna JSON válido contendo o checkpoint recém-criado

Cenário: Consultar status legível e em JSON para retomada de sessão (RF-03, RF-06)
  Dado um projeto GameForge na fase "design" com 1 fase concluída e checkpoint salvo
  Quando o usuário executa "gameforge status"
  Então o terminal exibe a fase "design", progresso "1/7", o último checkpoint e o próximo comando recomendado
  E quando o assistente executa "gameforge status --json", a saída padrão contém apenas JSON válido

Cenário: Consultar status fora de um projeto GameForge (RF-03, estado vazio)
  Dado um diretório sem pasta ".gameforge/"
  Quando o usuário executa "gameforge status"
  Então o sistema exibe mensagem amigável informando ausência de projeto e sugerindo "gameforge init <nome>"
  E retorna código de saída diferente de 0 sem exibir stack trace bruto

Cenário: Montar manifesto mínimo de contexto para economizar tokens (RF-04, RN-04)
  Dado um projeto na fase "implementation" com 10 features concluídas e 1 feature ativa "movimento-jogador"
  Quando o sistema executa "gameforge context --json"
  Então o manifesto retornado contém apenas os documentos essenciais da feature ativa (≤ 4 arquivos .md)
  E omite especificações de features concluídas não relacionadas
  E inclui estimativa numérica de caracteres e tokens

Cenário: Sinalizar artefato ausente no manifesto de contexto sem quebrar o comando (RF-04, EC-03)
  Dado um projeto cujo arquivo "docs/game/gdd.md" foi removido manualmente do disco
  Quando o usuário executa "gameforge context"
  Então o sistema marca "docs/game/gdd.md" como ausente (MISSING) no relatório
  E informa qual fase regenera o artefato sem encerrar com falha inesperada

Cenário: Restaurar checkpoint anterior preservando backup automático (RF-05, RN-05)
  Dado um projeto com dois checkpoints válidos "cp-001" e "cp-002"
  Quando o usuário executa "gameforge rollback cp-001"
  Então o sistema grava um snapshot de backup do estado de "cp-002" em ".gameforge/checkpoints/"
  E restaura ".gameforge/state.json" para o estado exato registrado em "cp-001"

Cenário: Detectar state.json corrompido e orientar recuperação segura (EC-01)
  Dado um projeto cujo arquivo ".gameforge/state.json" contém texto JSON inválido e existe ao menos 1 snapshot válido em ".gameforge/checkpoints/"
  Quando o usuário executa "gameforge status"
  Então o sistema não sobrescreve o arquivo corrompido
  E lista o último snapshot válido disponível orientando executar "gameforge rollback <id>"

Cenário: Falha de escrita por falta de permissão no diretório (EC-02)
  Dado um diretório protegido contra escrita
  Quando o usuário executa "gameforge init jogo-bloqueado" ou tenta salvar um checkpoint
  Então o sistema não deixa arquivos temporários residuais nem corrompe o estado anterior
  E retorna código de saída 2 com mensagem clara em português orientando verificar permissões
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 (Inicialização de projeto e estrutura modular) | Must | Sem o workspace e o arquivo de estado inicial, nenhum outro módulo do GameForge opera. |
| RF-02 (Gravação atômica de checkpoints e snapshots) | Must | Garante retomada segura entre sessões curtas sem risco de corrupção de progresso. |
| RF-03 (Status legível com próximo passo recomendado) | Must | Evita que o Criador de Jogos Iniciante se perca ao retornar ao terminal em outro dia. |
| RF-04 (Manifesto mínimo de contexto para economia de tokens) | Must | Ataca diretamente a dor principal de limite diário de tokens e perda de contexto da IA. |
| RF-06 (Saída estruturada `--json` para assistentes de IA) | Must | Permite integração determinística com Gemini CLI, Antigravity, Claude Code e demais engines. |
| RF-05 (Restauração de checkpoint anterior com backup) | Should | Aumenta significativamente a segurança psicológica do iniciante caso uma sessão de IA gere erro. |
| RNFs de confiabilidade atômica, desempenho (< 200ms) e usabilidade | Must | Requisitos estruturais para confiabilidade no PC doméstico do usuário iniciante. |

## 9. Esclarecimentos

### Sessão 2026-12-17

- **Q:** Política de retenção de snapshots em `.gameforge/checkpoints/` (`RN-07`): os checkpoints salvos devem ser mantidos indefinidamente ou rotacionados automaticamente?
  **R:** Rotação automática mantendo os últimos 50 checkpoints regulares e preservando sempre os backups de rollback.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para o módulo `cli-state-engine` | reversa |
| 2026-12-17 | Dúvida `RN-07` esclarecida via `/reversa-clarify` (rotação dos últimos 50 checkpoints preservando backups de rollback) | reversa-clarify |
