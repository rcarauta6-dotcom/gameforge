"""Testes unitários do validador determinístico, score 0–100 e regras de QA/Release (T003)."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from gameforge.errors import GameForgeIOError
from gameforge.state import init_project
from gameforge.templates import init_template
from gameforge.validator import validate_all_artifacts, validate_artifact


VALID_BRIEF = """# Game Brief: Aventura 2D

## 1. Visao e Conceito
Um jogo de plataforma 2D single-player em pixel art onde uma exploradora atravessa ruinas antigas coletando reliquias luminosas.

## 2. Genero e Plataforma
Plataforma 2D de precisao single-player voltado para PC (Linux e Windows) e Web (itch.io), jogavel com teclado ou controle.

## 3. Pilares do Jogo
- Movimentacao responsiva com pulo duplo e dash curto de controle exato.
- Fases curtas com segredos opcionais que recompensam exploracao cuidadosa.
- Visual limpo de alto contraste para leitura instantanea de perigos e plataformas.

## 4. Publico e Referencias
Jogadores casuais e fas de plataformas 2D classicos como Celeste e Shovel Knight, buscando sessoes rapidas de 15 minutos.

## 5. Escopo da v1
Incluir 3 biomas com 5 fases cada, 1 chefe final, tela de titulo, pausa, configuracoes de som e salvamento local automatico.
"""

VALID_GDD = """# GDD: Aventura 2D

## 1. Loop Principal
O jogador explora a fase, supera obstaculos de plataforma, coleta fragmentos de luz, ativa checkpoints internos e alcanca o portal de saida.

## 2. Mecanicas e Controles
Mover esquerda/direita com setas ou WASD, pular com Espaco (altura variavel), dash curto com Shift e pausa com Esc.

## 3. Sistemas e Progressao
Desbloqueio sequencial de fases por bioma, contagem de tempo e colecionaveis salvos em arquivo JSON local automaticamente ao concluir cada fase.

## 4. Narrativa e Mundo
N/A — Justificativa: jogo de plataforma arcade focado em precisao sem dialogos longos.

## 5. Direcao de Arte
Pixel art 16x16 com paleta quente para plataformas seguras e tons vermelhos brilhantes para espinhos, inimigos e projeteis.

## 6. Direcao de Audio
Trilha chiptune calma por bioma com efeitos curtos e distintos para pulo, dash, coleta de reliquia, dano e vitoria de fase.
"""


class TestValidator(unittest.TestCase):
    def test_valid_game_brief_with_unaccented_headings_passes_with_high_score(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brief = root / "docs" / "game" / "game-brief.md"
            brief.parent.mkdir(parents=True, exist_ok=True)
            brief.write_text(VALID_BRIEF, encoding="utf-8")

            report = validate_artifact(root, "docs/game/game-brief.md", "game-brief")
            self.assertTrue(report["passed"], msg=report)
            self.assertIsNotNone(report["score"])
            self.assertGreaterEqual(report["score"], 80)
            self.assertEqual(report["missing_sections"], [])
            self.assertEqual(report["unfilled_placeholders"], [])

    def test_game_brief_with_missing_section_and_todo_fails_with_line_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            content = """# Game Brief

## 1. Visão e Conceito
Jogo 2D simples de nave espacial com fases curtas e pontuacao arcade.

## 2. Gênero e Plataforma
TODO: definir plataforma alvo

## 4. Público e Referências
Fas de jogos arcade retro em sessoes curtas.

## 5. Escopo da v1
Cinco fases completas com tela de titulo e ranking local.
"""
            brief = root / "docs" / "game" / "game-brief.md"
            brief.parent.mkdir(parents=True, exist_ok=True)
            brief.write_text(content, encoding="utf-8")

            report = validate_artifact(root, "docs/game/game-brief.md", "game-brief")
            self.assertFalse(report["passed"])
            self.assertIn("Pilares do Jogo", report["missing_sections"])
            self.assertTrue(any(p["line"] == 7 for p in report["unfilled_placeholders"]))

    def test_gdd_accepts_na_with_justification_and_scores_above_80(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gdd = root / "docs" / "game" / "gdd.md"
            gdd.parent.mkdir(parents=True, exist_ok=True)
            gdd.write_text(VALID_GDD, encoding="utf-8")

            report = validate_artifact(root, "docs/game/gdd.md", "gdd")
            self.assertTrue(report["passed"], msg=report)
            self.assertGreaterEqual(report["score"], 80)

    def test_gdd_with_super_short_low_density_content_fails_score_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shallow = """# GDD
## 1. Loop Principal
Jogar.
## 2. Mecânicas e Controles
Pular.
## 3. Sistemas e Progressão
A definir.
## 4. Narrativa e Mundo
Em breve.
## 5. Direção de Arte
Bonito.
## 6. Direção de Áudio
Legal.
"""
            gdd = root / "docs" / "game" / "gdd.md"
            gdd.parent.mkdir(parents=True, exist_ok=True)
            gdd.write_text(shallow, encoding="utf-8")

            report = validate_artifact(root, "docs/game/gdd.md", "gdd")
            self.assertFalse(report["passed"])
            self.assertLess(report["score"], 80)

    def test_qa_report_counts_open_blockers_and_blocks_release(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            qa_md = """# QA Report

## 1. Plano de Testes
Executar todas as fases do inicio ao fim, testar pausa, reinicio e salvamento local.

## 2. Critérios de Aceitação Verificados
- Fase 1 a 5 completaveis sem travamento.
- Audio responde ao menu de configuracoes.

## 3. Relatório de Bugs
| ID | Descrição | Severidade | Status |
|----|-----------|------------|--------|
| BUG-01 | Jogador cai fora do mapa na fase 2 | blocker | open |
| BUG-02 | Crash ao abrir menu de pausa | blocker | open |
| BUG-03 | Alinhamento de texto no menu | minor | closed |
"""
            qa = root / "docs" / "qa" / "qa-report.md"
            qa.parent.mkdir(parents=True, exist_ok=True)
            qa.write_text(qa_md, encoding="utf-8")

            report = validate_artifact(root, "docs/qa/qa-report.md", "qa-report")
            self.assertFalse(report["passed"])
            self.assertEqual(report["metrics"]["open_blockers"], 2)
            self.assertEqual(report["metrics"]["closed_bugs"], 1)
            self.assertFalse(report["metrics"]["release_ready"])

            # Ao fechar os blockers, passa
            qa.write_text(qa_md.replace("| open |", "| closed |"), encoding="utf-8")
            report_ok = validate_artifact(root, "docs/qa/qa-report.md", "qa-report")
            self.assertTrue(report_ok["passed"], msg=report_ok)
            self.assertEqual(report_ok["metrics"]["open_blockers"], 0)
            self.assertTrue(report_ok["metrics"]["release_ready"])

    def test_release_checklist_counts_unchecked_items(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rel_md = """# Release Checklist

## 1. Build Executável
- [x] Build 2D gerada e testada em pasta limpa
- [ ] Verificar icone do executavel

## 2. Telas Essenciais e Game Feel
- [x] Menu inicial, pausa e configuracoes de som funcionando
- [ ] Testar save e load apos reiniciar o jogo

## 3. Pacote de Publicação em Loja
- [x] Sinopse e titulo final revisados
- [ ] Gerar 4 screenshots e capa principal da loja

## 4. Pós-Lançamento
- [x] Canal de feedback dos jogadores documentado
"""
            rel = root / "docs" / "game" / "release-checklist.md"
            rel.parent.mkdir(parents=True, exist_ok=True)
            rel.write_text(rel_md, encoding="utf-8")

            report = validate_artifact(root, "docs/game/release-checklist.md", "release-checklist")
            self.assertFalse(report["passed"])
            self.assertEqual(report["metrics"]["unchecked_items"], 3)
            self.assertEqual(report["metrics"]["checked_items"], 4)

            rel.write_text(rel_md.replace("- [ ]", "- [x]"), encoding="utf-8")
            report_ok = validate_artifact(root, "docs/game/release-checklist.md", "release-checklist")
            self.assertTrue(report_ok["passed"], msg=report_ok)
            self.assertEqual(report_ok["metrics"]["unchecked_items"], 0)

    def test_invalid_utf8_encoding_raises_io_error_code_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad = root / "docs" / "game" / "gdd.md"
            bad.parent.mkdir(parents=True, exist_ok=True)
            bad.write_bytes(b"\xff\xfe\x80\x81 invalid utf8")

            with self.assertRaises(GameForgeIOError) as ctx:
                validate_artifact(root, "docs/game/gdd.md", "gdd")
            self.assertEqual(ctx.exception.exit_code, 2)

    def test_validate_all_and_500kb_latency_under_250ms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "veloz-2d")
            init_template(root, "game-brief")
            big_brief = VALID_BRIEF + ("\nDetalhe complementar de design para testar escala de 500 KB.\n" * 8500)
            self.assertGreaterEqual(len(big_brief.encode("utf-8")), 500_000)
            (root / "docs" / "game" / "game-brief.md").write_text(big_brief, encoding="utf-8")

            t0 = time.perf_counter()
            report = validate_artifact(root, "docs/game/game-brief.md", "game-brief")
            elapsed_ms = (time.perf_counter() - t0) * 1000
            self.assertTrue(report["passed"], msg=report)
            self.assertLess(elapsed_ms, 250.0, msg=f"Validação levou {elapsed_ms:.1f}ms")

            summary = validate_all_artifacts(root)
            self.assertTrue(summary["all_passed"])
            self.assertEqual(summary["total_validated"], 1)


if __name__ == "__main__":
    unittest.main()
