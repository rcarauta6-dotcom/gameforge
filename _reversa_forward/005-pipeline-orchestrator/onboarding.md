# Onboarding: Como testar `pipeline-orchestrator`

> Identificador: `005-pipeline-orchestrator`
> Data: `2026-12-17`

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v

mkdir -p /tmp/teste-pipeline && cd /tmp/teste-pipeline
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge init meu-jogo
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge next
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge pipeline show
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge phase start-guide --clarity vague
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge phase can-enter prototype
```
