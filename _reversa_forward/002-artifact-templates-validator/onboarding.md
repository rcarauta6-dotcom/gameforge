# Onboarding: Como testar `artifact-templates-validator`

> Identificador: `002-artifact-templates-validator`
> Data: `2026-12-17`

## 1. Executar toda a suíte de testes (Módulo 1 + Módulo 2)

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## 2. Testar templates, validação e digest em um projeto temporário

```bash
mkdir -p /tmp/teste-templates
cd /tmp/teste-templates

PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge init meu-jogo
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge template list
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge template init game-brief
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge validate docs/game/game-brief.md --type game-brief
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge digest build
```
