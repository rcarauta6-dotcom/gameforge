# Regression Watch: `003-studio-agents-registry`

> Identificador da feature: `003-studio-agents-registry`
> Data: `2026-12-17`
> Cenário: greenfield (âncora em `_reversa_sdd/prd.md` + `_reversa_sdd/sdd/studio-agents-registry.md`)

## Watch principal (regras 🟢)

| ID | Origem (arquivo, seção) | Regra esperada após mudança | Tipo de verificação | Sinal de violação |
|----|-------------------------|-----------------------------|---------------------|-------------------|

_Watch principal vazio: cenário greenfield sem extração `/reversa` prévia._

## Observações (itens 🟡 das specs SDD, sem peso de regressão)

| ID | Origem (arquivo, seção) | Requisito / Regra implementada | Verificação sugerida |
|----|-------------------------|--------------------------------|----------------------|
| W001 | `_reversa_sdd/sdd/studio-agents-registry.md#61` | `RF-01` / `RN-01`: 19 agentes em 3 Tiers (3 Diretores, 7 Líderes, 9 Especialistas 2D). | Confirmar contagens 3/7/9 e campos preenchidos. |
| W002 | `_reversa_sdd/sdd/studio-agents-registry.md#61` | `RF-02` / `RN-02` / `RN-04`: frontmatter YAML válido, prefixo `gameforge`, `<= 250` linhas e escalonamento para Tier 1. | Rodar `audit_skill_bundle()` em testes automatizados. |
| W003 | `_reversa_sdd/sdd/studio-agents-registry.md#61` | `RF-03`: `agents for-phase ideation` retorna exatamente `creative-director` e `game-designer`. | Confirmar filtro por fase. |
| W004 | `_reversa_sdd/sdd/studio-agents-registry.md#61` | `RF-04` / `RN-05` / `RN-07`: instalação de 8 skills raiz + 19 agentes com detecção de conflito SHA-256 e rollback em erro de I/O. | Confirmar bloqueio sem `--force` e zero parcial em erro. |
| W005 | `_reversa_sdd/sdd/studio-agents-registry.md#61` | `RF-05`: `uninstall-skills` remove apenas arquivos do manifesto preservando skills de terceiros (ex.: Reversa). | Confirmar sobrevivência de `.agents/skills/reversa/SKILL.md`. |
| W006 | `_reversa_sdd/sdd/studio-agents-registry.md#61` | `RF-06`: `agents help` exibe guia acessível em português simples. | Confirmar saída legível dos 3 Tiers. |

## Histórico de re-extrações

_Aguardando futura execução de `/reversa`._

## Arquivadas

_Nenhum item arquivado._
