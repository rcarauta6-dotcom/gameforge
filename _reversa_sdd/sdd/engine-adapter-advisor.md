# Spec: engine-adapter-advisor (Consultor Agnóstico de Engine e Setup)

> Selo 🟡 PLANEJADO em todos os itens desta especificação.

**Versão:** 1.0
**Status:** Rascunho
**Autor:** reversa-spec-sdd
**Data:** 2026-12-17
**Reviewers:** Reanto

---

## 1. Resumo

🟡 O componente `engine-adapter-advisor` materializa a atuação determinística do *Technical Director* na transição entre `/design-gdd` (Fase 2) e `/prototype` (Fase 3). Ele avalia o `game-brief.md` e o `gdd.md` de forma agnóstica para recomendar a engine 2D/single-player mais adequada ao projeto, inspeciona o ambiente local do usuário no terminal e gera um plano guiado de setup e comandos de execução/build para que uma pessoa totalmente leiga consiga rodar seu protótipo e seu jogo final.

---

## 2. Contexto e Motivação

**Problema:**
🟡 Uma pessoa que não sabe programar jogos nem conhece engines (Godot, Phaser/HTML5, Pygame, Love2D) trava ao tentar sair do papel para o primeiro protótipo jogável: não sabe qual engine escolher para o gênero do seu jogo, não sabe instalar dependências nem sabe qual comando rodar para abrir ou exportar o jogo.

**Evidências:**
🟡 No `_reversa_sdd/prd.md` (Seção 7 e 8), foi definido que o GameForge v1 é **agnóstico de engine** (o *Technical Director* escolhe a melhor engine 2D/single-player sob demanda), sendo o risco de falha de setup no computador do iniciante classificado como impacto Alto.

**Por que agora:**
🟡 Sem uma camada padronizada de diagnóstico de ambiente e contrato de adaptadores de engine, o `/prototype`, o `/qa-run` e o `/polish-release` ficariam presos a instruções improvisadas com alta chance de erro na máquina do usuário.

---

## 3. Goals (Objetivos)

- [ ] 🟡 G-01: Fornecer uma matriz objetiva de decisão para o *Technical Director* escolher a engine 2D/single-player mais adequada ao gênero, plataforma-alvo e simplicidade de setup no computador do usuário.
- [ ] 🟡 G-02: Inspecionar automaticamente o ambiente local (`gameforge env check`) detectando sistema operacional e ferramentas já instaladas (Python, Node.js, Godot, Love2D, navegadores) sem modificar nada silenciosamente.
- [ ] 🟡 G-03: Definir um contrato padrão de perfil técnico do projeto (`docs/game/tech-stack.md` + metadados no `state.json`) registrando engine escolhida, comando de executar protótipo, comando de testes e comando de build final.
- [ ] 🟡 G-04: Guiar o usuário iniciante com instruções passo a passo copiáveis e verificação pós-instalação até o comando de execução do protótipo funcionar com sucesso.

**Métricas de sucesso:**
| Métrica | Baseline atual | Target | Prazo |
|---------|---------------|--------|-------|
| 🟡 Diagnóstico local de ambiente (`env check`) | 🟡 Manual e sujeito a erro | 🟡 < 2s para detectar SO e runtimes instalados | 🟡 Na entrega da v1 |
| 🟡 Taxa de sucesso no primeiro boot do protótipo no jogo piloto | 🟡 0% padronizado | 🟡 100% do protótipo executando a partir de 1 comando registrado (`gameforge run`) | 🟡 No 1º jogo (≤ 30 dias) |
| 🟡 Engines 2D com perfis de referência prontos (além de modo agnóstico livre) | 🟡 0 perfis documentados | 🟡 ≥ 3 perfis de referência prontos (HTML5/Phaser ou Canvas, Pygame, Godot 4 2D) + suporte agnóstico extensível | 🟡 Na entrega da v1 |

---

## 4. Non-Goals (Fora do Escopo)

- 🟡 NG-01: Empacotar ou redistribuir binários de engines pesadas (como o executável do Godot ou Unity) dentro do pacote Python do GameForge.
- 🟡 NG-02: Suporte a engines 3D pesadas (Unreal Engine, pipelines 3D AAA) ou servidores dedicados multiplayer na v1.
- 🟡 NG-03: Instalação silenciosa com privilégios de administrador (`sudo` automático) sem consentimento explícito do usuário.

---

## 5. Usuários e Personas

**Usuário primário:** 🟡 Criador de Jogos Iniciante (ver `_reversa_sdd/personas.md`): totalmente leigo em engines e programação; precisa que o sistema escolha a engine certa, verifique o que já está instalado no PC e dê passos simples até ver o jogo abrindo na tela.
**Usuário secundário:** 🟡 *Technical Director*, *Lead Programmer*, *QA Lead* e *Release Manager* que leem `docs/game/tech-stack.md` e o contrato de comandos para gerar código, rodar testes e empacotar a build final de forma consistente.

**Jornada atual (sem a feature):**
🟡 1. A IA sugere uma engine complexa que o usuário não sabe instalar ou que exige configuração pesada.
🟡 2. O usuário recebe erros de ambiente no terminal e não sabe se o defeito está no código da IA ou na instalação.
🟡 3. O protótipo nunca chega a abrir e o projeto é abandonado.

**Jornada futura (com a feature):**
🟡 1. Ao iniciar `/prototype`, o sistema executa `gameforge env check` e mostra ao *Technical Director* o que já existe no PC do usuário.
🟡 2. O *Technical Director* recomenda a melhor engine 2D para aquele GDD (explicando em linguagem simples o porquê), pede aprovação e registra a decisão em `docs/game/tech-stack.md`.
🟡 3. O sistema verifica o setup e registra os comandos padronizados (`run`, `test`, `build`), permitindo ao usuário abrir o jogo no terminal digitando apenas `gameforge run`.

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| 🟡 RF-01 | 🟡 O sistema deve executar diagnóstico local de ambiente (`gameforge env check`) detectando sistema operacional, versão do Python e disponibilidade no PATH de runtimes/engines comuns (`python3`, `node`, `npm`, `godot`, `love`, `git`) sem instalar nem alterar arquivos do sistema. | Must | 🟡 Dado qualquer terminal Linux, Windows ou macOS com Python 3.10+, quando `gameforge env check --json` é executado, então retorna JSON válido com `os`, `python_version` e status booleano + versão detectada de cada ferramenta verificada. |
| 🟡 RF-02 | 🟡 O sistema deve disponibilizar critérios objetivos e perfis de referência (mínimo: Web 2D/HTML5-Phaser, Python/Pygame e Godot 4 2D, além de opção customizada agnóstica) para orientar o *Technical Director* a escolher a engine 2D/single-player mais adequada ao `gdd.md` e ao ambiente já disponível no PC do usuário. | Must | 🟡 Dado o comando `gameforge engine profiles --json`, então o sistema lista os perfis 2D de referência com requisitos de ambiente, plataformas de exportação suportadas e complexidade de setup para iniciantes. |
| 🟡 RF-03 | 🟡 O sistema deve registrar a escolha aprovada pelo usuário em `docs/game/tech-stack.md` e em `.gameforge/state.json` (campo `selected_engine` + objeto `commands` contendo `setup`, `run`, `test` e `build`). | Must | 🟡 Dado que o usuário aprovou a engine escolhida, quando `gameforge engine select <engine> --run-cmd "<cmd>"` é executado, então `state.json` armazena `selected_engine` e `commands`, e `docs/game/tech-stack.md` passa na validação estrutural. |
| 🟡 RF-04 | 🟡 O usuário deve poder iniciar o jogo ou protótipo usando um comando único agnóstico (`gameforge run`) e executar verificações usando `gameforge test`, que delegam para os comandos registrados em `state.json` independentemente da engine escolhida. | Must | 🟡 Dado um projeto com `commands.run` configurado, quando o usuário executa `gameforge run`, então o sistema executa o comando registrado na pasta do jogo e propaga o código de saída e logs legíveis no terminal. |
| 🟡 RF-05 | 🟡 O sistema deve executar um smoke-check de prontidão do ambiente (`gameforge env verify`) após o setup inicial e antes de iniciar a geração do protótipo, confirmando que o runtime da engine escolhida responde corretamente. | Must | 🟡 Dado um projeto cuja engine escolhida é `pygame` (ou `godot`/`node`), quando `gameforge env verify` é executado, então o sistema testa o comando de verificação do perfil e retorna `READY` ou lista exatamente o passo de instalação pendente. |
| 🟡 RF-06 | 🟡 O sistema deve permitir que o *Technical Director* registre um perfil customizado agnóstico (`engine = "custom"`) quando o jogo exigir uma engine 2D diferente dos perfis de referência, exigindo apenas a definição explícita dos comandos `verify`, `run`, `test` e `build`. | Should | 🟡 Dado um projeto configurado com `--engine custom --verify-cmd "..." --run-cmd "..."`, quando `gameforge env verify` e `gameforge run` são executados, então ambos operam normalmente usando os comandos declarados. |

### 6.2 Fluxo Principal (Happy Path)

1. 🟡 Ao iniciar a Fase 3 (`/prototype`), o orquestrador executa `gameforge env check --json` para inspecionar o PC do usuário.
2. 🟡 O *Technical Director* analisa `docs/game/gdd.md` em conjunto com o resultado do `env check` e propõe a engine 2D ideal (com justificativa clara em português simples).
3. 🟡 O usuário aprova a recomendação (ou escolhe outra engine 2D compatível).
4. 🟡 O sistema registra `docs/game/tech-stack.md` e os comandos `setup`, `verify`, `run`, `test` e `build` em `.gameforge/state.json`.
5. 🟡 O sistema executa `gameforge env verify`; estando `READY`, libera o *Lead Programmer* para criar o protótipo executável via `gameforge run`.

### 6.3 Fluxos Alternativos

**Fluxo Alternativo A — Runtime da engine escolhida ainda não instalado:**
1. 🟡 O `gameforge env verify` detecta que o runtime necessário (ex.: Godot 4 ou pacote Pygame) não está disponível no PC.
2. 🟡 O sistema não falha silenciosamente; exibe passo a passo curto e copiável para o sistema operacional detectado e orienta rodar `gameforge env verify` novamente após concluir a instalação.

**Fluxo Alternativo B — Usuário sem permissão de instalar softwares pesados no PC:**
1. 🟡 O `env check` identifica ausência de engines nativas e presença de navegador/Python padrão.
2. 🟡 O *Technical Director* prioriza uma stack 2D leve (ex.: HTML5/Canvas/Phaser servida via `python3 -m http.server` ou Pygame em virtualenv local) para zerar atrito de instalação.

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| 🟡 RNF-01 | 🟡 Tempo de diagnóstico de ambiente | 🟡 < 2s com timeout individual ≤ 500ms por binário sondado | 🟡 Evita travar o terminal caso algum binário no PATH trave |
| 🟡 RNF-02 | 🟡 Transparência de execução | 🟡 100% dos comandos executados por `gameforge run`/`test` exibidos no terminal antes da execução | 🟡 Dá controle e segurança ao usuário iniciante |
| 🟡 RNF-03 | 🟡 Compatibilidade multiplataforma | 🟡 Suporte a Linux, Windows e macOS via `shutil.which` e `subprocess` | 🟡 Sem dependência de comandos exclusivos de shell POSIX |
| 🟡 RNF-04 | 🟡 Extensibilidade agnóstica | 🟡 0 acoplamento fixo do núcleo do CLI a uma única engine de jogos | 🟡 Qualquer engine 2D pode ser acoplada via contrato declarativo de comandos |

---

## 8. Design e Interface

**Componentes afetados:** 🟡 Subcomandos `gameforge env`, `gameforge engine`, `gameforge run`, `gameforge test`, `gameforge build` e artefato `docs/game/tech-stack.md`.

**Comportamento esperado:**
🟡 O usuário iniciante interage com comandos uniformes (`gameforge run`, `gameforge test`, `gameforge build`) sem precisar decorar flags específicas de Godot, npm, Python ou outra engine.

**Estados da UI (Terminal):**
- 🟡 Estado vazio: se nenhuma engine foi selecionada ainda, `gameforge run` informa que a engine será definida na transição para `/prototype`.
- 🟡 Estado de carregamento: durante `env check`, lista cada ferramenta sondada com status `(OK)` ou `(AUSENTE)`.
- 🟡 Estado de erro: quando um comando da engine retorna erro, exibe resumo legível do erro e sugere enviar a saída ao *Lead Programmer* ou rodar `gameforge env verify`.
- 🟡 Estado de sucesso: imprime `AMBIENTE PRONTO (READY)` e o comando simples para testar o jogo.

---

## 9. Modelo de Dados

**Entidades novas ou modificadas:**

```
EngineProfile (catálogo interno + custom) {
  id: string                    // ex: "web-html5" | "pygame" | "godot4-2d" | "custom"
  display_name: string
  recommended_genres: array de string
  required_binaries: array de string
  setup_difficulty: string      // baixa | media
  export_targets: array de string  // ex: ["web", "windows", "linux"]
  default_commands: {
    verify: string
    run: string
    test: string
    build: string
  }
}

EnvironmentReport (saída CLI --json) {
  os_name: string               // linux | windows | darwin
  python_version: string
  detected_tools: mapa string -> {available: bool, version: string | null, path: string | null}]
}
```

**Migrações necessárias:** 🟡 Não (estrutura greenfield).

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| 🟡 `cli-state-engine` | 🟡 Obrigatória | 🟡 Armazena `selected_engine` e mapa de `commands` no `state.json`. |
| 🟡 `artifact-templates-validator` | 🟡 Obrigatória | 🟡 Valida a estrutura de `docs/game/tech-stack.md` antes de liberar o `/prototype`. |
| 🟡 Subprocessos de runtimes externos (Godot, Node/npm, Python venv, etc.) | 🟡 Opcional (por engine escolhida) | 🟡 Se um runtime externo não estiver disponível no PATH, o *Technical Director* propõe alternativa já disponível ou guia instalação antes de prosseguir. |

---

## 11. Edge Cases e Tratamento de Erros

| Cenário | Trigger | Comportamento esperado |
|---------|---------|----------------------|
| 🟡 EC-01: Binário de engine encontrado no PATH trava ou excede timeout na sondagem de versão | 🟡 Execução de `<tool> --version` pendura por > 500ms | 🟡 O sistema aplica timeout rígido por processo, encerra o subprocesso pendente, marca a ferramenta como `timeout` no relatório e segue sondando as demais sem travar o CLI. |
| 🟡 EC-02: Execução de `gameforge run` antes de selecionar engine ou criar protótipo | 🟡 Usuário roda `gameforge run` ainda na Fase 1 ou Fase 2 | 🟡 O sistema bloqueia com mensagem amigável indicando que o protótipo é criado na Fase 3 (`/prototype`) e exibe o resultado de `gameforge next`. |
| 🟡 EC-03: Dependência externa removida ou atualizada entre sessões (ex.: Godot desinstalado ou virtualenv quebrado) | 🟡 Comando registrado em `commands.run` falha com `FileNotFoundError` | 🟡 O sistema identifica ausência do executável, sugere automaticamente `gameforge env verify` e exibe instruções de reparo sem corromper o `state.json`. |
| 🟡 EC-04: Comando de execução potencialmente inseguro ou vazio registrado manualmente no `state.json` | 🟡 Campo `commands.run` vazio ou alterado incorretamente | 🟡 O sistema valida que o comando não está vazio, exibe exatamente a string do comando antes de rodar e aborta com código `2` se a configuração estiver inválida. |

---

## 12. Segurança e Privacidade

- 🟡 **Autenticação:** Não aplicável (diagnóstico e execução locais).
- 🟡 **Autorização:** Nenhum instalador ou pacote externo é baixado ou executado automaticamente sem aprovação explícita do usuário; comandos registrados são sempre exibidos antes de rodar.
- 🟡 **Dados sensíveis:** O `env check` coleta apenas nome do SO, versões e caminhos de ferramentas de desenvolvimento, sem ler variáveis de ambiente secretas ou credenciais.
- 🟡 **Auditoria:** A decisão da engine, a justificativa técnica e os comandos configurados ficam versionados em `docs/game/tech-stack.md`.

---

## 13. Plano de Rollout

- 🟡 **Estratégia:** Entregar na v1.0 o diagnóstico de ambiente (`env check`/`env verify`), os 3 perfis 2D de referência (Web HTML5/Phaser, Pygame, Godot 4 2D) e o contrato agnóstico `custom`.
- 🟡 **Como reverter (rollback):** Reverter para checkpoint anterior (`gameforge rollback <id>`) ou trocar de engine antes da Fase 5 reabrindo a Fase 3 via `gameforge phase reopen prototype`.
- 🟡 **Monitoramento pós-deploy:** Validar no jogo piloto se o fluxo `env check` → escolha do *Technical Director* → `gameforge run` funciona sem intervenção manual complexa de terminal.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| 🟡 OQ-01 | 🟡 ⚠️ ABERTO: Para projetos Web 2D (HTML5/Phaser) voltados a venda em lojas de desktop (ex.: Steam), o perfil de referência já deve prever empacotamento desktop (ex.: Electron/Tauri) no comando `build` ou focar primeiro em exportação Web (itch.io) e nativo via Godot/PyInstaller? | 🟡 Médio | 🟡 Reanto | 🟡 Antes do `/reversa-plan` |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|---------|
| 🟡 Arquitetura agnóstica com perfis de referência 2D + modo `custom` | 🟡 Travar o GameForge em uma única engine fixa | 🟡 Atende à decisão explícita do usuário no `_reversa_sdd/prd.md` preservando a simplicidade para iniciantes por meio de comandos uniformes (`run`, `test`, `build`). |
| 🟡 Expor wrapper `gameforge run` / `gameforge test` / `gameforge build` | 🟡 Obrigar o usuário leigo a decorar comandos específicos de cada engine | 🟡 Reduz erros no terminal e garante interface consistente entre diferentes projetos de jogos. |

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
  Arquivo: /home/renato/Downloads/desenvolvimento/projetos/gemini/_reversa_sdd/sdd/engine-adapter-advisor.md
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
