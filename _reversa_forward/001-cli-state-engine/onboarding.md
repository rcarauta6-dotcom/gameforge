# Onboarding: Como testar `cli-state-engine` pela primeira vez

> Identificador: `001-cli-state-engine`
> Data: `2026-12-17`

## Pré-requisitos

- Python 3.10 ou superior instalado (`python3 --version`).

## 1. Executar a suíte de testes automatizados

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Resultado esperado: todos os testes passam com status `OK` (0 falhas, 0 erros).

## 2. Testar o fluxo completo do usuário iniciante em uma pasta temporária

```bash
mkdir -p /tmp/teste-meu-jogo
cd /tmp/teste-meu-jogo

# 1. Inicializar o projeto
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src \
  python3 -m gameforge init aventura-2d

# 2. Ver status amigável em português e em JSON
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src \
  python3 -m gameforge status
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src \
  python3 -m gameforge status --json

# 3. Salvar um checkpoint após concluir uma etapa
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src \
  python3 -m gameforge checkpoint save --phase ideation --status completed --summary "Brief inicial aprovado"

# 4. Consultar manifesto mínimo de contexto
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src \
  python3 -m gameforge context --json

# 5. Listar checkpoints e testar rollback seguro (cria backup automático)
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src \
  python3 -m gameforge checkpoint list
```

## 3. Instalação editável opcional (para usar o comando `gameforge` direto)

```bash
pip install -e . --no-build-isolation
gameforge --help
```
