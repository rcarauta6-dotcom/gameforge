# Brief inicial, /reversa-new

> Selo 🟡 PLANEJADO. Documento de entrada do time Code New Project Agents.

**Data:** 2026-12-17T21:49:56-03:00
**Usuário:** Reanto

## Ideia original
# PROMPT: Criar o GameForge — Orquestrador de Desenvolvimento de Jogos

## 1. Contexto e Papel
Você é um arquiteto de software sênior especializado em **orquestração de agentes de IA** e **pipelines de desenvolvimento de jogos**. Sua tarefa é projetar e implementar o **GameForge**, um sistema que guia um desenvolvedor (ou uma equipe) na criação de um jogo profissional, do conceito ao lançamento, passo a passo.

O GameForge deve ser inspirado no framework **Reversa** (sandeco/reversa), que coordena agentes especializados em fases com checkpoints e especificações executáveis. Porém, em vez de engenharia reversa, o foco é o **desenvolvimento greenfield de jogos**.

## 2. Objetivo do Sistema
Criar um orquestrador que:
- Conduza o usuário por um **pipeline de desenvolvimento de jogos** dividido em fases claras.
- Coordene **agentes especializados** (Diretor Criativo, Game Designer, Programador, Artista, Sound Designer, QA, etc.).
- Gere **artefatos** em cada fase: documento de conceito, GDD (Game Design Document), protótipos, código, assets, planos de teste, etc.
- Permita **checkpoints** para que o progresso seja salvo e retomado.
- Seja **modular**, para que o código possa ser gerado em partes (módulos/arquivos separados), reduzindo o consumo de tokens.

## 3. Arquitetura de Agentes (inspirada em estúdios de jogos)
Organize os agentes em uma hierarquia semelhante à de um estúdio real (como no projeto Claude-Code-Game-Studios):

### Tier 1 — Diretores (decisões estratégicas)
- **Creative Director**: visão criativa, resolução de conflitos de design.
- **Technical Director**: arquitetura técnica, escolha de engine, padrões de código.
- **Producer**: cronograma, coordenação, riscos.

### Tier 2 — Líderes de Departamento (donos do domínio)
- **Game Designer**: mecânicas, sistemas, balanceamento, GDD.
- **Lead Programmer**: implementação, revisão de código, integração.
- **Art Director**: direção de arte, pipeline de assets, estilo visual.
- **Audio Director**: trilha sonora, efeitos sonoros, mixagem.
- **Narrative Director**: história, diálogos, worldbuilding.
- **QA Lead**: plano de testes, critérios de aceitação, bugs.
- **Release Manager**: build, empacotamento, distribuição.

### Tier 3 — Especialistas (execução)
- **Gameplay Programmer**, **Engine Programmer**, **AI Programmer**, **UI/UX Designer**, **3D/2D Artist**, **Animator**, **Sound Designer**, **Composer**, **QA Tester**, etc.

## 4. Pipeline de Fases (o “caminho do jogo”)
O orquestrador deve conduzir o usuário por estas fases sequenciais (com checkpoints entre elas):

1. **Ideação & Conceito**
   - Agente: Creative Director + Game Designer.
   - Artefato: `game-brief.md` (documento de uma página: visão, gênero, plataforma, pilares).
   - Comando: `/start` (pergunta ao usuário o nível de clareza da ideia e o direciona).

2. **Design (GDD)**
   - Agentes: Game Designer, Narrative Director, Art Director.
   - Artefato: `gdd.md` (mecânicas, sistemas, narrativa, direção de arte, áudio).
   - Comando: `/design-gdd`.

3. **Prototipagem**
   - Agentes: Lead Programmer, Gameplay Programmer.
   - Artefato: protótipo jogável (código mínimo + placeholder art).
   - Comando: `/prototype`.

4. **Produção de Arte & Áudio**
   - Agentes: Art Director, 3D/2D Artist, Sound Designer.
   - Artefato: assets (conceitos, sprites, modelos, sons), pipeline de importação.
   - Comando: `/art-pipeline`.

5. **Implementação (Produção)**
   - Agentes: Lead Programmer + especialistas.
   - Artefato: código do jogo, integração de assets, builds.
   - Comando: `/implement-feature <nome>` (uma feature por vez, como no Reversa).

6. **QA & Testes**
   - Agentes: QA Lead, QA Tester.
   - Artefato: plano de testes, relatório de bugs, critérios de aceitação.
   - Comando: `/qa-run`.

7. **Polimento & Lançamento**
   - Agentes: Producer, Release Manager.
   - Artefato: build final, checklist de lançamento, documentação pós-lançamento.
   - Comando: `/polish-release`.

## 5. Requisitos Técnicos do Código
- Linguagem: **Python 3.10+** (ou outra que você preferir; indique claramente).
- Estrutura de pastas modular

---
Gerado por /reversa-new em 2026-12-17T21:49:56-03:00
