# Requirements: Gerador de Projetos Starter Jogáveis (`starter-scaffolding`)

> Identificador: `006-starter-scaffolding`
> Data: `2026-12-17`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

O módulo `starter-scaffolding` (v1.1) adiciona o comando `gameforge scaffold` para gerar automaticamente um projeto inicial mínimo, modular, jogável e testável para os três perfis 2D de referência (`web-html5` com empacotamento desktop Electron/Tauri, `pygame` e `godot4-2d`). Ele elimina o ponto de atrito inicial da Fase 3 (`/prototype`) para o Criador de Jogos Iniciante, alinhando imediatamente a estrutura gerada aos wrappers `gameforge run`, `gameforge test` e `gameforge build`.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `_reversa_sdd/prd.md#4-escopo-in` | Define a Fase 3 (`/prototype`) com protótipo jogável mínimo e placeholder art sem exigir conhecimento prévio de programação do usuário. | 🟡 |
| `_reversa_sdd/personas.md#persona-1-criador-de-jogos-iniciante` | Persona é leiga em código e motores de jogos e precisa validar o primeiro protótipo rodando no PC com atrito mínimo. | 🟡 |
| `_reversa_sdd/addenda/004-engine-adapter-advisor.md#impacto-por-artefato-da-extracao` | Confirma os 3 perfis de referência (`web-html5` com empacotamento desktop Electron/Tauri, `pygame`, `godot4-2d`), seus comandos padrão na raiz do projeto (`npm run dev`, `python3 main.py`, `godot --path .`) e `selected_engine` em `.gameforge/state.json`. | 🟢 |
| `_reversa_sdd/addenda/005-pipeline-orchestrator.md#impacto-por-artefato-da-extracao` | Confirma o pipeline de 7 fases e os gates da Fase 3 (`/prototype`). | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Criador de Jogos Iniciante | Ver um protótipo 2D mínimo abrindo e respondendo a controles em segundos sem precisar criar arquivos de configuração manualmente. | Após `gameforge engine select web-html5` (ou `pygame`/`godot4-2d`), executa `gameforge scaffold` e já consegue rodar `gameforge test` e `gameforge run`. |
| Lead Programmer / Gameplay Programmer (agentes de IA) | Partir de uma base limpa, modular e com teste automatizado funcionando em vez de gastar tokens gerando arquivos boilerplate repetitivos. | Invoca `gameforge scaffold --json` no início de `/prototype` e concentra seus tokens exclusivamente nas mecânicas do GDD. |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** O comando `gameforge scaffold [perfil]` utiliza automaticamente `state.selected_engine` quando o perfil não é passado como argumento; se um perfil de referência (`web-html5`, `pygame`, `godot4-2d`) for passado explicitamente, o comando gera o starter correspondente (e recusa `custom` informando que perfis customizados usam setup manual). 🟢
   - Origem no legado: `_reversa_sdd/addenda/004-engine-adapter-advisor.md`
   - Tipo: nova
2. **RN-02:** O gerador nunca sobrescreve arquivos pré-existentes no projeto do usuário sem a flag explícita `--force`; ao detectar qualquer conflito de arquivo antes de escrever, aborta com código de saída `1` listando os arquivos existentes e sem criar arquivos parciais. 🟢
   - Origem no legado: `_reversa_sdd/addenda/003-studio-agents-registry.md`
   - Tipo: nova
3. **RN-03:** Cada starter gerado na raiz do projeto deve casar exatamente com os comandos padrão do Módulo 4 (`gameforge run`, `gameforge test`, `gameforge build`):
   - `web-html5`: `package.json` (scripts `dev`, `test`, `build`, `package:desktop` com configuração Electron/Tauri), `index.html`, `src/game_logic.mjs`, `src/main.js`, `electron/main.cjs`, `tests/game_logic.test.mjs`.
   - `pygame`: `main.py`, `game_core.py` (lógica pura desacoplada testável sem janela gráfica), `requirements.txt`, `tests/test_game_core.py`.
   - `godot4-2d`: `project.godot` (Godot 4), `scenes/Main.tscn`, `scripts/player.gd`, `tests/test_smoke.gd`. 🟢
   - Origem no legado: `_reversa_sdd/addenda/004-engine-adapter-advisor.md`
   - Tipo: nova
4. **RN-04:** Toda geração de starter bem-sucedida deve gravar todos os arquivos atomicamente em UTF-8 sem marca de ordem de bytes (BOM) com quebra de linha LF e registrar um checkpoint informativo ou metadado de scaffolding no projeto sem corromper `state.json`. 🟢
   - Origem no legado: `_reversa_sdd/addenda/001-cli-state-engine.md`
   - Tipo: nova

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O sistema deve gerar starter completo para `web-html5` (`gameforge scaffold web-html5`) contendo página HTML5 Canvas 2D jogável com movimentação por teclado, lógica desacoplada testável, teste automatizado e scripts `dev`, `test`, `build` e `package:desktop` (Electron/Tauri) no `package.json`. | Must | Dado um projeto inicializado, quando `gameforge scaffold web-html5 --json` é executado, então todos os 6 arquivos do starter são criados em UTF-8 sem BOM e `package.json` é JSON válido contendo os 4 scripts obrigatórios. | 🟢 |
| RF-02 | O sistema deve gerar starter completo para `pygame` (`gameforge scaffold pygame`) contendo `game_core.py` (estado e movimentação 2D desacoplados), `main.py` (loop Pygame com placeholder art), `requirements.txt` e suíte `tests/test_game_core.py` executável diretamente com `python3 -m unittest discover -s tests`. | Must | Dado um projeto onde `gameforge scaffold pygame` foi executado, quando `python3 -m unittest discover -s tests` roda na pasta do projeto gerado, então todos os testes do starter passam com código de saída `0` mesmo sem biblioteca gráfica instalada. | 🟢 |
| RF-03 | O sistema deve gerar starter completo para `godot4-2d` (`gameforge scaffold godot4-2d`) contendo `project.godot` válido para Godot 4, cena inicial `scenes/Main.tscn`, script de jogador 2D `scripts/player.gd` e script de verificação `tests/test_smoke.gd`. | Must | Dado um projeto onde `gameforge scaffold godot4-2d` foi executado, então `project.godot`, `scenes/Main.tscn`, `scripts/player.gd` e `tests/test_smoke.gd` existem com conteúdo estruturalmente válido. | 🟢 |
| RF-04 | O sistema deve inferir automaticamente o perfil a partir de `selected_engine` quando `gameforge scaffold` for chamado sem argumento posicional, bloqueando com mensagem amigável se nenhuma engine estiver selecionada ou se for `custom`. | Must | Dado um projeto com `selected_engine = "pygame"`, quando `gameforge scaffold` é executado sem argumento, então gera o starter `pygame`; sem engine selecionada, retorna código `1` orientando `gameforge engine select`. | 🟢 |
| RF-05 | O sistema deve proteger arquivos já existentes contra sobrescrita silenciosa (pré-checagem completa antes de escrever, exigindo `--force` para sobrescrever) e oferecer `--dry-run` para pré-visualizar os arquivos que seriam criados. | Must | Dado um projeto onde `main.py` já existe, quando `gameforge scaffold pygame` roda sem `--force`, então nenhum arquivo novo é criado e o comando retorna código `1`; com `--dry-run`, lista os arquivos planejados sem escrever em disco. | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Desempenho | A geração de qualquer starter (`scaffold`) deve concluir em menos de 150 milissegundos usando apenas biblioteca padrão da linguagem. | Consistência com `_reversa_sdd/sdd/cli-state-engine.md#7`. | 🟢 |
| Segurança | Todos os caminhos de saída devem ser validados com proteção anti travessia de diretórios dentro da raiz do projeto, com rollback em caso de falha de E/S durante a escrita. | Consistência com `_reversa_sdd/addenda/001-cli-state-engine.md` e `003-studio-agents-registry.md`. | 🟢 |
| Economia de tokens | Todo código starter gerado deve ser curto, comentado em português simples e modular (separando lógica de jogo de renderização) para reduzir tokens na Fase 5. | Alinhado a `_reversa_sdd/prd.md#4` e `_reversa_sdd/personas.md`. | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: Gerar starter pygame e executar seus testes reais imediatamente (RF-02, RN-03)
  Dado um projeto GameForge inicializado com engine "pygame" selecionada
  Quando o usuário executa "gameforge scaffold" sem argumentos
  Então o sistema gera "main.py", "game_core.py", "requirements.txt" e "tests/test_game_core.py"
  E ao executar "gameforge test" no projeto gerado, os testes do starter passam com código de saída 0

Cenário: Gerar starter web-html5 com scripts Web e Desktop Electron/Tauri (RF-01, RN-03)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge scaffold web-html5 --json"
  Então o sistema cria "package.json", "index.html", "src/game_logic.mjs", "src/main.js", "electron/main.cjs" e "tests/game_logic.test.mjs"
  E "package.json" contém os scripts "dev", "test", "build" e "package:desktop"

Cenário: Gerar starter godot4-2d com cena e script 2D (RF-03)
  Dado um projeto GameForge inicializado
  Quando o usuário executa "gameforge scaffold godot4-2d"
  Então o sistema cria "project.godot", "scenes/Main.tscn", "scripts/player.gd" e "tests/test_smoke.gd"

Cenário: Proteger arquivos pré-existentes sem --force e suportar --dry-run (RF-05, RN-02)
  Dado um projeto onde "main.py" já foi criado pelo usuário
  Quando o usuário executa "gameforge scaffold pygame" sem "--force"
  Então nenhum arquivo é alterado ou criado e o comando retorna código de saída 1
  E quando executa "gameforge scaffold pygame --dry-run --json", nenhum arquivo é escrito e a lista planejada é retornada

Cenário: Bloquear scaffold sem engine selecionada ou para perfil custom (RF-04, RN-01)
  Dado um projeto recém-inicializado sem engine selecionada
  Quando o usuário executa "gameforge scaffold"
  Então o comando retorna código de saída 1 orientando rodar "gameforge engine select <perfil>"
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01, RF-02, RF-03 (Starters jogáveis e testáveis para `web-html5`, `pygame` e `godot4-2d`) | Must | Entrega o valor central da v1.1 de tirar o iniciante do zero para um protótipo rodando em segundos. |
| RF-04 e RF-05 (Inferência de `selected_engine`, proteção contra sobrescrita e `--dry-run`) | Must | Garante segurança non-destructive e simplicidade de uso no terminal. |

## 9. Esclarecimentos

> Nenhuma dúvida `[DÚVIDA]` aberta; todos os contratos estão alinhados com os adendos vigentes dos Módulos 1 a 5.

## 10. Lacunas

Nenhuma lacuna ou `[DÚVIDA]` pendente.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-17 | Versão inicial gerada por `/reversa-requirements` para a feature v1.1 `starter-scaffolding` | reversa |
