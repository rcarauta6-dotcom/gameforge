# Interface Contract: CLI `env`, `engine`, `run`, `test` e `build`

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`

## 1. `gameforge env check [--json]`
- Sonda `python3`, `node`, `npm`, `godot`, `love`, `git` (timeout `0.5s` cada) e retorna `os_name`, `python_version` e `detected_tools`. Código `0`.

## 2. `gameforge env verify [--project-dir <dir>] [--json]`
- Executa `engine_commands["verify"]` exibindo o comando antes de rodar; retorna `0` se `ready == true`, ou `1` com guia copiável de instalação para o SO detectado se falhar.

## 3. `gameforge engine profiles [--json]`
- Lista os 4 perfis (`web-html5`, `pygame`, `godot4-2d`, `custom`). Código `0`.

## 4. `gameforge engine recommend [--genre <genero>] [--json]`
- Executa `env check` internamente e retorna ranking de perfis recomendados com justificativa em PT-BR. Código `0`.

## 5. `gameforge engine select <perfil> [--rationale "..."] [--setup-cmd "..."] [--verify-cmd "..."] [--run-cmd "..."] [--test-cmd "..."] [--build-cmd "..."] [--project-dir <dir>] [--json]`
- Valida o perfil (para `custom`, exige `--verify-cmd`, `--run-cmd`, `--test-cmd` e `--build-cmd`), persiste em `.gameforge/state.json` e gera `docs/game/tech-stack.md`.

## 6. `gameforge run` / `gameforge test` / `gameforge build` (`[--project-dir <dir>]`)
- Exibe o comando configurado antes de executar no diretório do projeto e propaga o código de saída real.
- Se não houver engine selecionada: código `1` orientando `/prototype`.
- Se o comando estiver vazio/inválido: código `2` (`EC-04`).
- Se o executável não existir no PATH: código `1` sugerindo `gameforge env verify` sem alterar `state.json` (`EC-03`).
