# Onboarding: Como testar `engine-adapter-advisor`

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v

mkdir -p /tmp/teste-engine && cd /tmp/teste-engine
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge init meu-jogo
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge env check
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge engine profiles
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge engine recommend --genre plataforma
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge engine select web-html5 --rationale "Exporta Web e Desktop"
```
