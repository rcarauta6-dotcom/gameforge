"""Testes ponta a ponta via subprocesso para pipeline, phase, feature e next (T007)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_pipeline import QA_WITH_BLOCKER, VALID_ART_AUDIO, VALID_PROTOTYPE, VALID_RELEASE
from tests.test_validator import VALID_BRIEF, VALID_GDD

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"


def run_cli(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else str(SRC_DIR)
    return subprocess.run(
        [sys.executable, "-m", "gameforge", *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )


class TestCLIPipeline(unittest.TestCase):
    def test_end_to_end_pipeline_gates_features_and_next(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertEqual(run_cli("init", "meu-primeiro-jogo", cwd=project).returncode, 0)

            # next inicial sugere /start
            res_next = run_cli("next", "--json", cwd=project)
            self.assertEqual(res_next.returncode, 0, msg=res_next.stderr)
            self.assertEqual(json.loads(res_next.stdout)["recommended_command"], "/start")

            # start-guide --clarity vague
            res_sg = run_cli("phase", "start-guide", "--clarity", "vague", "--json", cwd=project)
            self.assertEqual(res_sg.returncode, 0)
            self.assertGreaterEqual(len(json.loads(res_sg.stdout)["questions"]), 4)

            # pipeline show --json
            res_show = run_cli("pipeline", "show", "--json", cwd=project)
            self.assertEqual(res_show.returncode, 0)
            self.assertEqual(len(json.loads(res_show.stdout)["phases"]), 7)

            # Tentar pular para prototype retorna código 1
            res_skip = run_cli("phase", "can-enter", "prototype", "--json", cwd=project)
            self.assertEqual(res_skip.returncode, 1)
            self.assertFalse(json.loads(res_skip.stdout)["allowed"])

            # Avança Fases 1 -> 4
            (project / "docs" / "game" / "game-brief.md").write_text(VALID_BRIEF, encoding="utf-8")
            self.assertEqual(
                run_cli("checkpoint", "save", "--phase", "ideation", "--status", "completed", "--summary", "F1", "--artifact", "game-brief=docs/game/game-brief.md", cwd=project).returncode,
                0,
            )
            (project / "docs" / "game" / "gdd.md").write_text(VALID_GDD, encoding="utf-8")
            self.assertEqual(
                run_cli("checkpoint", "save", "--phase", "design", "--status", "completed", "--summary", "F2", "--artifact", "gdd=docs/game/gdd.md", cwd=project).returncode,
                0,
            )
            self.assertEqual(run_cli("engine", "select", "web-html5", cwd=project).returncode, 0)
            (project / "docs" / "game" / "prototype-report.md").write_text(VALID_PROTOTYPE, encoding="utf-8")
            self.assertEqual(
                run_cli("checkpoint", "save", "--phase", "prototype", "--status", "completed", "--summary", "F3", "--artifact", "prototype-report=docs/game/prototype-report.md", cwd=project).returncode,
                0,
            )
            (project / "docs" / "game" / "art-audio-plan.md").write_text(VALID_ART_AUDIO, encoding="utf-8")
            self.assertEqual(
                run_cli("checkpoint", "save", "--phase", "art_audio", "--status", "completed", "--summary", "F4", "--artifact", "art-audio-plan=docs/game/art-audio-plan.md", cwd=project).returncode,
                0,
            )

            # Fase 5 liberada: fila de 1 feature por vez
            self.assertEqual(run_cli("phase", "can-enter", "implementation", cwd=project).returncode, 0)
            self.assertEqual(run_cli("feature", "add", "pulo-duplo", "--title", "Pulo duplo", cwd=project).returncode, 0)
            self.assertEqual(run_cli("feature", "start", "pulo-duplo", cwd=project).returncode, 0)
            self.assertEqual(run_cli("feature", "pause", "--summary", "Acabaram os tokens", cwd=project).returncode, 0)

            res_next_p = run_cli("next", "--json", cwd=project)
            self.assertEqual(json.loads(res_next_p.stdout)["recommended_command"], "/implement-feature pulo-duplo")

            self.assertEqual(run_cli("feature", "start", "pulo-duplo", cwd=project).returncode, 0)
            self.assertEqual(run_cli("feature", "done", "pulo-duplo", cwd=project).returncode, 0)
            self.assertEqual(run_cli("checkpoint", "save", "--phase", "implementation", "--status", "completed", "--summary", "F5", cwd=project).returncode, 0)

            # Fase 6: blocker impede Fase 7 até ser fechado
            qa_path = project / "docs" / "qa" / "qa-report.md"
            qa_path.write_text(QA_WITH_BLOCKER, encoding="utf-8")
            self.assertEqual(run_cli("checkpoint", "save", "--phase", "qa", "--status", "in_progress", "--summary", "QA 1", "--artifact", "qa-report=docs/qa/qa-report.md", cwd=project).returncode, 0)
            self.assertEqual(run_cli("phase", "can-enter", "release", cwd=project).returncode, 1)

            qa_path.write_text(QA_WITH_BLOCKER.replace("| open |", "| closed |"), encoding="utf-8")
            self.assertEqual(run_cli("checkpoint", "save", "--phase", "qa", "--status", "completed", "--summary", "QA ok", cwd=project).returncode, 0)
            self.assertEqual(run_cli("phase", "can-enter", "release", cwd=project).returncode, 0)

            # Fase 7 concluída
            (project / "docs" / "game" / "release-checklist.md").write_text(VALID_RELEASE, encoding="utf-8")
            self.assertEqual(run_cli("checkpoint", "save", "--phase", "release", "--status", "completed", "--summary", "v1 pronta", "--artifact", "release-checklist=docs/game/release-checklist.md", cwd=project).returncode, 0)

            res_final = run_cli("next", "--json", cwd=project)
            self.assertEqual(res_final.returncode, 0)
            self.assertEqual(json.loads(res_final.stdout)["phase"], "completed")


if __name__ == "__main__":
    unittest.main()
