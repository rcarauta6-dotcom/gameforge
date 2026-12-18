# Onboarding: Como testar `procedural-assets-generator`

> Identificador: `007-procedural-assets-generator`
> Data: `2026-12-17`

```bash
mkdir -p /tmp/teste-assets && cd /tmp/teste-assets
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge init pixel-2d
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge assets list
PYTHONPATH=/home/renato/Downloads/desenvolvimento/projetos/gemini/src python3 -m gameforge assets generate-pack --palette neon --scale 4
```
