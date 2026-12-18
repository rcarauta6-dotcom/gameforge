"""Testes unitários do orquestrador de pipeline das 7 fases (T003)."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from gameforge.checkpoints import save_checkpoint
from gameforge.engine_advisor import select_engine
from gameforge.errors import FeatureQueueError, InvalidPhaseError
from gameforge.pipeline import (
    add_feature,
    can_enter_phase,
    complete_feature,
    get_start_guide,
    list_features,
    pause_feature,
    recommend_next_action,
    reopen_phase,
    show_pipeline,
    start_feature,
)
from gameforge.state import init_project, load_state
from tests.test_validator import VALID_BRIEF, VALID_GDD

VALID_PROTOTYPE = """# Relatório de Protótipo
## 1. Objetivo do Protótipo
Validar movimentacao responsiva de plataforma 2D em uma fase teste curta.
## 2. Engine e Execução
Web HTML5 executada localmente com gameforge run.
## 3. O que foi Testado
Pulo, colisao de chao, coleta de moeda e reinicio ao cair.
## 4. Validação de Diversão
O pulo ficou divertido e o controle responde bem no teclado.
## 5. Próximos Ajustes
Adicionar sprites finais e efeitos sonoros na Fase 4.
"""

VALID_ART_AUDIO = """# Plano de Arte e Áudio
## 1. Estilo Visual
Minimalista geometrico em alto contraste 2D com paleta de 4 cores.
## 2. Lista de Assets 2D
N/A — Justificativa: jogo 2D minimalista geometrico desenhado proceduralmente via codigo.
## 3. Lista de Áudio e Trilha
N/A — Justificativa: efeitos sintetizados simples definidos na implementacao.
## 4. Pipeline de Importação
Assets futuros armazenados em assets/ organizados por pasta.
"""

QA_WITH_BLOCKER = """# Relatório de QA
## 1. Plano de Testes
Testar fases, pausa e salvamento.
## 2. Critérios de Aceitação Verificados
- Menu inicial abre sem erro.
## 3. Relatório de Bugs
| ID | Descrição | Severidade | Status |
|----|-----------|------------|--------|
| BUG-01 | Crash na tela final | blocker | open |
"""

VALID_RELEASE = """# Checklist de Lançamento
## 1. Build Executável
- [x] Build final gerada e testada em pasta limpa
## 2. Telas Essenciais e Game Feel
- [x] Menus, opcoes e save/load verificados
## 3. Pacote de Publicação em Loja
- [x] Capa, screenshots e sinopse prontos
## 4. Pós-Lançamento
- [x] Notas da versao v1.0 publicadas
"""


class TestPipelineOrchestrator(unittest.TestCase):
    def test_show_pipeline_returns_7_phases_with_agents_and_fast_latency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "aventura-2d")

            t0 = time.perf_counter()
            view = show_pipeline(root)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            self.assertLess(elapsed_ms, 300.0)
            self.assertEqual(len(view["phases"]), 7)
            self.assertEqual(view["phases"][0]["command"], "/start")
            self.assertEqual(view["phases"][-1]["command"], "/polish-release")
            self.assertEqual([a["id"] for a in view["phases"][0]["agents"]], ["creative-director", "game-designer"])

    def test_can_enter_blocks_skipping_phases_and_guides_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "pulo-invalido")

            gate = can_enter_phase(root, "prototype")
            self.assertFalse(gate["allowed"])
            self.assertTrue(gate["missing_prerequisites"])
            self.assertEqual(gate["recommended_command"], "/start")

    def test_start_guide_adapts_to_clarity_levels(self) -> None:
        vague = get_start_guide("vague")
        clear = get_start_guide("clear")
        self.assertGreater(len(vague["questions"]), len(clear["questions"]))
        with self.assertRaises(InvalidPhaseError):
            get_start_guide("desconhecido")

    def test_feature_queue_enforces_one_feature_at_a_time_and_syncs_backlog(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "fila-2d")
            save_checkpoint(root, summary="Em implementacao", phase="implementation", phase_status="in_progress")

            f1 = add_feature(root, "movimento-jogador", "Movimento e pulo 2D")
            f2 = add_feature(root, "sistema-pontos", "Placar e moedas")
            self.assertEqual(f1["feature_id"], "F-01")
            self.assertEqual(f2["feature_id"], "F-02")
            self.assertTrue((root / "docs" / "features" / "backlog.md").is_file())

            # Feature inexistente retorna erro amigável (EC-02)
            with self.assertRaises(FeatureQueueError) as ctx_missing:
                start_feature(root, "voo-espacial")
            self.assertIn("feature add", ctx_missing.exception.format_human())

            # Inicia F-01 -> bloqueia F-02 concorrente (RN-03)
            start_feature(root, "movimento-jogador")
            self.assertEqual(load_state(root).active_feature, "movimento-jogador")
            with self.assertRaises(FeatureQueueError):
                start_feature(root, "sistema-pontos")

            # Pausar F-01 permite retomar ou iniciar outra
            pause_feature(root, summary="Limite diario de tokens")
            nxt = recommend_next_action(root)
            self.assertIn("movimento-jogador", nxt["recommended_command"])

            # Retoma e conclui F-01 -> libera F-02
            start_feature(root, "movimento-jogador")
            complete_feature(root, "movimento-jogador", summary="Movimento pronto e testado")
            start_feature(root, "sistema-pontos")
            self.assertEqual(load_state(root).active_feature, "sistema-pontos")
            self.assertEqual(len(list_features(root)), 2)

    def test_full_7_phase_journey_qa_blocker_gate_and_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "jornada-completa")

            # Fase 1 -> Fase 2
            (root / "docs" / "game" / "game-brief.md").write_text(VALID_BRIEF, encoding="utf-8")
            save_checkpoint(root, summary="Brief ok", phase="ideation", phase_status="completed", artifacts={"game-brief": "docs/game/game-brief.md"})
            self.assertTrue(can_enter_phase(root, "design")["allowed"])

            # Fase 2 -> Fase 3
            (root / "docs" / "game" / "gdd.md").write_text(VALID_GDD, encoding="utf-8")
            save_checkpoint(root, summary="GDD ok", phase="design", phase_status="completed", artifacts={"gdd": "docs/game/gdd.md"})
            self.assertTrue(can_enter_phase(root, "prototype")["allowed"])

            # Fase 3 -> Fase 4 (exige engine + tech-stack + prototype-report)
            select_engine(root, "web-html5", rationale="Simples e exporta desktop")
            (root / "docs" / "game" / "prototype-report.md").write_text(VALID_PROTOTYPE, encoding="utf-8")
            save_checkpoint(root, summary="Prototipo ok", phase="prototype", phase_status="completed", artifacts={"prototype-report": "docs/game/prototype-report.md"})
            self.assertTrue(can_enter_phase(root, "art_audio")["allowed"])

            # Reabertura controlada da Fase 2 marca Fase 3 em needs_revalidation (RF-07, RN-05)
            reopen_res = reopen_phase(root, "design", reason="Refinar controles no GDD")
            self.assertEqual(reopen_res["current_phase"], "design")
            self.assertIn("prototype", reopen_res["needs_revalidation"])
            # Reconclui Fase 2 e Fase 3 para seguir adiante
            save_checkpoint(root, summary="GDD refinado", phase="design", phase_status="completed")
            save_checkpoint(root, summary="Prototipo revalidado", phase="prototype", phase_status="completed")
            self.assertEqual(load_state(root).needs_revalidation, [])

            # Fase 4 -> Fase 5 exige art-audio-plan.md validado (RN-07)
            self.assertFalse(can_enter_phase(root, "implementation")["allowed"])
            (root / "docs" / "game" / "art-audio-plan.md").write_text(VALID_ART_AUDIO, encoding="utf-8")
            save_checkpoint(root, summary="Arte/audio minimalista validado", phase="art_audio", phase_status="completed", artifacts={"art-audio-plan": "docs/game/art-audio-plan.md"})
            self.assertTrue(can_enter_phase(root, "implementation")["allowed"])

            # Fase 5 -> Fase 6
            add_feature(root, "core-loop", "Loop principal")
            start_feature(root, "core-loop")
            complete_feature(root, "core-loop", summary="Core loop concluido")
            save_checkpoint(root, summary="Features concluidas", phase="implementation", phase_status="completed")
            self.assertTrue(can_enter_phase(root, "qa")["allowed"])

            # Fase 6 -> Fase 7 bloqueada por bug blocker aberto (RF-05, RN-04)
            qa_path = root / "docs" / "qa" / "qa-report.md"
            qa_path.write_text(QA_WITH_BLOCKER, encoding="utf-8")
            save_checkpoint(root, summary="QA rodado com 1 blocker", phase="qa", phase_status="in_progress", artifacts={"qa-report": "docs/qa/qa-report.md"})
            gate_rel = can_enter_phase(root, "release")
            self.assertFalse(gate_rel["allowed"])
            self.assertEqual(gate_rel["open_blockers"], 1)

            # Next detecta o blocker de QA
            nxt_qa = recommend_next_action(root)
            self.assertIn("blocker", nxt_qa["summary_lines"][-1].lower())

            # Fecha blocker e conclui Fase 6 -> Fase 7 liberada!
            qa_path.write_text(QA_WITH_BLOCKER.replace("| open |", "| closed |"), encoding="utf-8")
            save_checkpoint(root, summary="QA aprovado zero blockers", phase="qa", phase_status="completed")
            self.assertTrue(can_enter_phase(root, "release")["allowed"])

            # Fase 7 concluída
            (root / "docs" / "game" / "release-checklist.md").write_text(VALID_RELEASE, encoding="utf-8")
            save_checkpoint(root, summary="Lancamento v1 pronto", phase="release", phase_status="completed", artifacts={"release-checklist": "docs/game/release-checklist.md"})
            final_next = recommend_next_action(root)
            self.assertEqual(final_next["phase"], "completed")


if __name__ == "__main__":
    unittest.main()
