# Onboarding: Como testar `studio-agents-registry`

> Identificador: `003-studio-agents-registry`
> Data: `2026-12-17`

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v

mkdir -p /tmp/teste-skills && cd /tmp/teste-skills
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge init meu-jogo
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge agents list
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge agents help
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge install-skills --target antigravity
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge uninstall-skills
```
