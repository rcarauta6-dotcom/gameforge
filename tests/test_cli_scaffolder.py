"""Testes ponta a ponta via subprocesso para `gameforge scaffold` (T006)."""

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


class TestCLIScaffolder(unittest.TestCase):
    def test_init_select_pygame_scaffold_and_run_real_gameforge_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertEqual(run_cli("init", "estrela-2d", cwd=project).returncode, 0)
            self.assertEqual(run_cli("engine", "select", "pygame", cwd=project).returncode, 0)

            # dry-run não escreve arquivos
            res_dry = run_cli("scaffold", "--dry-run", "--json", cwd=project)
            self.assertEqual(res_dry.returncode, 0, msg=res_dry.stderr)
            self.assertTrue(json.loads(res_dry.stdout)["dry_run"])
            self.assertFalse((project / "main.py").exists())

            # scaffold real infere pygame e cria os 4 arquivos
            res_scaf = run_cli("scaffold", "--json", cwd=project)
            self.assertEqual(res_scaf.returncode, 0, msg=res_scaf.stderr)
            payload = json.loads(res_scaf.stdout)
            self.assertEqual(payload["profile"], "pygame")
            self.assertEqual(len(payload["created_files"]), 4)

            # Repetir sem --force retorna código 1 sem traceback
            res_dup = run_cli("scaffold", cwd=project)
            self.assertEqual(res_dup.returncode, 1)
            self.assertNotIn("Traceback", res_dup.stderr)

            # `gameforge test` executa a suíte do jogo gerado e passa com código 0!
            res_test = run_cli("test", cwd=project)
            self.assertEqual(res_test.returncode, 0, msg=res_test.stdout + res_test.stderr)


if __name__ == "__main__":
    unittest.main()
