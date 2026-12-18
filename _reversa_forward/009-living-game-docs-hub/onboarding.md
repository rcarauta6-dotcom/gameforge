# Onboarding: Como usar o Hub Vivo de Documentação (`009-living-game-docs-hub`)

> Identificador: `009-living-game-docs-hub`
> Data: `2026-12-18`

```bash
# 1. Inicializar projeto (cria docs/GAME_INDEX.md e docs/story/historia.md automaticamente)
PYTHONPATH=src python3 -m gameforge init meu-jogo

# 2. Registrar ideias/decisões na história viva
PYTHONPATH=src python3 -m gameforge story note "Protagonista explora estação espacial" --summary "Ação sci-fi"

# 3. Criar MDs modulares com perguntas guiadas de alinhamento
PYTHONPATH=src python3 -m gameforge hub create mechanic andar --title "Movimento e Corrida" --active
PYTHONPATH=src python3 -m gameforge hub create enemy inimigo-tiro --title "Inimigo Atirador" --active
PYTHONPATH=src python3 -m gameforge hub create world estacao-01 --title "Cenário Estação 01"

# 4. Documentar o que está certo, feito e o que falta
PYTHONPATH=src python3 -m gameforge hub update enemy inimigo-tiro \
  --status in_progress \
  --approved "Mira e linha de visão ok" \
  --done "Prefab base criado" \
  --todo "Adicionar som e recarga de tiro"

# 5. Fechar o prompt e retomar imediatamente em nova sessão
PYTHONPATH=src python3 -m gameforge resume
```
