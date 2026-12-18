# Onboarding: Como testar `starter-scaffolding`

> Identificador: `006-starter-scaffolding`
> Data: `2026-12-17`

```bash
mkdir -p /tmp/teste-scaffold && cd /tmp/teste-scaffold
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge init aventura-2d
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge engine select pygame
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge scaffold
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge test
```
