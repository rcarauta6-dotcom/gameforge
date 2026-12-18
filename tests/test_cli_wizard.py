"""Testes ponta a ponta via subprocesso para `gameforge wizard` (T004)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"


class TestCLIWizard(unittest.TestCase):
    def test_wizard_subprocess_onboarding_and_exit_via_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            env = os.environ.copy()
            existing = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else str(SRC_DIR)

            stdin_flow = "meu-jogo-wizard\n1\n1\n0\n"
            res = subprocess.run(
                [sys.executable, "-m", "gameforge", "wizard"],
                cwd=str(project),
                env=env,
                input=stdin_flow,
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("meu-jogo-wizard", res.stdout)
            self.assertIn("Agent Skills instalados", res.stdout)
            self.assertTrue((project / ".gameforge" / "state.json").is_file())
            self.assertTrue((project / ".agents" / "skills" / "gameforge" / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
