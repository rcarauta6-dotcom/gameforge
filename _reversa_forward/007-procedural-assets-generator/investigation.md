# Investigation: `procedural-assets-generator`

> Identificador: `007-procedural-assets-generator`
> Data: `2026-12-17`

## 1. Catálogo de Sprites 2D (matrizes 16x16 escaláveis `1..16`, RGBA)
- `player` — personagem herói 2D (capacete/cabelo, olhos, corpo, botas)
- `enemy` — inimigo slime/monstro 2D com expressão contrastante
- `collectible` — moeda/estrela brilhante com destaque especular
- `tile` — bloco de plataforma/terreno 2D com borda superior e textura
- `heart` — coração de vida/HUD
- `portal` — portal circular de fim de fase com núcleo luminoso

## 2. Paletas Coesas (4)
- `retro` (azul clássico, amarelo ouro, vermelho vibrante, cinza pedra)
- `neon` (ciano elétrico, magenta, amarelo ácido, roxo escuro)
- `forest` (verde folha, marrom terra, dourado sol, vermelho fruta)
- `dungeon` (aço claro, carmesim, âmbar tocha, pedra escura)

## 3. Catálogo de Efeitos Sonoros WAV (16-bit PCM mono, 22050 Hz)
- `jump` — sweep ascendente de frequência (220 Hz → 660 Hz, 0.18s)
- `coin` — arpejo duplo brilhante (B5 → E6, 0.20s)
- `hit` — ruído filtrado + queda grave (180 Hz → 60 Hz, 0.16s)
- `victory` — fanfarra ascendente de 4 notas (C5-E5-G5-C6, 0.45s)
- `click` — pulso curto de interface (900 Hz, 0.05s)
- `laser` — sweep descendente rápido de onda quadrada (1100 Hz → 220 Hz, 0.15s)
