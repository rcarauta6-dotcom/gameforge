"""Testes ponta a ponta da CLI para template, validate e digest (T009)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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


class TestCLITemplatesValidator(unittest.TestCase):
    def test_template_list_init_validate_and_digest_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertEqual(run_cli("init", "aventura-2d", cwd=project).returncode, 0)

            # template list --json
            res_list = run_cli("template", "list", "--json", cwd=project)
            self.assertEqual(res_list.returncode, 0)
            self.assertEqual(json.loads(res_list.stdout)["total"], 8)

            # template init game-brief (cria com TODOs -> validate falha inicialmente)
            res_init = run_cli("template", "init", "game-brief", "--json", cwd=project)
            self.assertEqual(res_init.returncode, 0, msg=res_init.stderr)

            res_fail = run_cli("validate", "docs/game/game-brief.md", "--type", "game-brief", "--json", cwd=project)
            self.assertEqual(res_fail.returncode, 1)
            fail_payload = json.loads(res_fail.stdout)
            self.assertFalse(fail_payload["passed"])
            self.assertGreater(len(fail_payload["unfilled_placeholders"]), 0)

            # Preenche game-brief e gdd -> validate --all passa com score >= 80
            (project / "docs" / "game" / "game-brief.md").write_text(VALID_BRIEF, encoding="utf-8")
            self.assertEqual(run_cli("template", "init", "gdd", cwd=project).returncode, 0)
            (project / "docs" / "game" / "gdd.md").write_text(VALID_GDD, encoding="utf-8")

            res_all = run_cli("validate", "--all", "--json", cwd=project)
            self.assertEqual(res_all.returncode, 0, msg=res_all.stdout + res_all.stderr)
            all_payload = json.loads(res_all.stdout)
            self.assertTrue(all_payload["all_passed"])
            self.assertEqual(all_payload["total_validated"], 2)

            # digest build
            res_dig = run_cli("digest", "build", "--max-lines", "80", "--json", cwd=project)
            self.assertEqual(res_dig.returncode, 0, msg=res_dig.stderr)
            dig_payload = json.loads(res_dig.stdout)
            self.assertLessEqual(dig_payload["lines"], 80)
            self.assertTrue((project / dig_payload["path"]).is_file())

    def test_validate_invalid_utf8_returns_exit_code_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            bad = project / "docs" / "game" / "gdd.md"
            bad.parent.mkdir(parents=True, exist_ok=True)
            bad.write_bytes(b"\xff\xfe\x80\x81")

            res = run_cli("validate", "docs/game/gdd.md", "--type", "gdd", cwd=project)
            self.assertEqual(res.returncode, 2)
            self.assertNotIn("Traceback", res.stderr)
            self.assertIn("UTF-8", res.stderr)


if __name__ == "__main__":
    unittest.main()
