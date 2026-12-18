"""Testes ponta a ponta via subprocesso para hub, story e resume (Feature 009)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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


class TestCLIDocsHub(unittest.TestCase):
    def test_end_to_end_init_hub_story_and_instant_resume(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)

            # 1. init já cria índice mestre e história
            res_init = run_cli("init", "aventura-viva", cwd=project)
            self.assertEqual(res_init.returncode, 0, msg=res_init.stderr)
            self.assertTrue((project / "docs" / "GAME_INDEX.md").is_file())
            self.assertTrue((project / "docs" / "story" / "historia.md").is_file())

            # 2. story note
            res_story = run_cli(
                "story",
                "note",
                "Definimos protagonista robo em estação abandonada",
                "--summary",
                "Sci-fi de exploração em estação orbital",
                "--json",
                cwd=project,
            )
            self.assertEqual(res_story.returncode, 0, msg=res_story.stderr)
            self.assertEqual(json.loads(res_story.stdout)["story_summary"], "Sci-fi de exploração em estação orbital")

            # 3. hub questions
            res_q = run_cli("hub", "questions", "enemy", "--title", "Torreta Laser", "--json", cwd=project)
            self.assertEqual(res_q.returncode, 0, msg=res_q.stderr)
            self.assertGreaterEqual(len(json.loads(res_q.stdout)["questions"]), 4)

            # 4. hub create + update
            res_create = run_cli(
                "hub",
                "create",
                "enemy",
                "torreta-laser",
                "--title",
                "Torreta Laser",
                "--active",
                "--json",
                cwd=project,
            )
            self.assertEqual(res_create.returncode, 0, msg=res_create.stderr)
            self.assertEqual(json.loads(res_create.stdout)["path"], "docs/enemies/torreta-laser.md")

            res_upd = run_cli(
                "hub",
                "update",
                "enemy",
                "torreta-laser",
                "--status",
                "in_progress",
                "--approved",
                "Rotação acompanhando jogador aprovada",
                "--done",
                "RayCast de detecção implementado",
                "--todo",
                "Adicionar som de carregamento antes do tiro",
                "--note",
                "Sessão pausada antes do áudio",
                "--json",
                cwd=project,
            )
            self.assertEqual(res_upd.returncode, 0, msg=res_upd.stderr)
            upd_data = json.loads(res_upd.stdout)
            self.assertEqual(upd_data["progress"]["approved_count"], 1)

            # 5. hub list + hub sync
            res_list = run_cli("hub", "list", "--json", cwd=project)
            self.assertEqual(res_list.returncode, 0)
            self.assertEqual(json.loads(res_list.stdout)["total"], 1)

            res_sync = run_cli("hub", "sync", "--json", cwd=project)
            self.assertEqual(res_sync.returncode, 0)
            self.assertLessEqual(json.loads(res_sync.stdout)["lines"], 120)

            # 6. resume (simula reabrir prompt em nova sessão)
            res_resume = run_cli("resume", "--json", cwd=project)
            self.assertEqual(res_resume.returncode, 0, msg=res_resume.stderr)
            resume_data = json.loads(res_resume.stdout)
            self.assertEqual(resume_data["index_path"], "docs/GAME_INDEX.md")
            self.assertEqual(resume_data["active_doc"]["slug"], "torreta-laser")
            self.assertEqual(
                resume_data["recommended_read_order"],
                ["docs/GAME_INDEX.md", "docs/enemies/torreta-laser.md"],
            )


if __name__ == "__main__":
    unittest.main()
