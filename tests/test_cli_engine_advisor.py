"""Testes ponta a ponta via subprocesso para env, engine, run, test e build (T007)."""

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


class TestCLIEngineAdvisor(unittest.TestCase):
    def test_env_check_profiles_recommend_select_verify_and_wrappers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertEqual(run_cli("init", "espacial-2d", cwd=project).returncode, 0)

            # run antes de selecionar engine retorna código 1 amigável (EC-02)
            res_early = run_cli("run", cwd=project)
            self.assertEqual(res_early.returncode, 1)
            self.assertIn("/prototype", res_early.stderr)
            self.assertNotIn("Traceback", res_early.stderr)

            # env check --json
            res_env = run_cli("env", "check", "--json", cwd=project)
            self.assertEqual(res_env.returncode, 0, msg=res_env.stderr)
            env_data = json.loads(res_env.stdout)
            self.assertTrue(env_data["detected_tools"]["python3"]["available"])

            # engine profiles --json
            res_prof = run_cli("engine", "profiles", "--json", cwd=project)
            self.assertEqual(res_prof.returncode, 0)
            self.assertEqual(json.loads(res_prof.stdout)["total"], 7)

            # engine recommend --genre arcade --json
            res_rec = run_cli("engine", "recommend", "--genre", "arcade", "--json", cwd=project)
            self.assertEqual(res_rec.returncode, 0)
            self.assertEqual(len(json.loads(res_rec.stdout)["recommendations"]), 6)

            # engine select custom + env verify + run/test/build
            py = sys.executable
            res_sel = run_cli(
                "engine",
                "select",
                "custom",
                "--rationale",
                "Execucao de teste automatizado",
                "--verify-cmd",
                f'{py} -c "print(\'verify-ok\')"',
                "--run-cmd",
                f'{py} -c "print(\'rodando-jogo\')"',
                "--test-cmd",
                f'{py} -c "print(\'testes-ok\')"',
                "--build-cmd",
                f'{py} -c "print(\'build-ok\')"',
                "--json",
                cwd=project,
            )
            self.assertEqual(res_sel.returncode, 0, msg=res_sel.stderr)
            self.assertTrue((project / "docs" / "game" / "tech-stack.md").is_file())

            res_ver = run_cli("env", "verify", "--json", cwd=project)
            self.assertEqual(res_ver.returncode, 0, msg=res_ver.stdout + res_ver.stderr)
            self.assertTrue(json.loads(res_ver.stdout)["ready"])

            res_run = run_cli("run", cwd=project)
            self.assertEqual(res_run.returncode, 0, msg=res_run.stderr)
            self.assertIn("[GameForge run] Executando comando:", res_run.stdout)
            self.assertIn("rodando-jogo", res_run.stdout)

            res_test = run_cli("test", "--json", cwd=project)
            self.assertEqual(res_test.returncode, 0)
            self.assertIn("testes-ok", json.loads(res_test.stdout)["stdout"])

            res_build = run_cli("build", "--json", cwd=project)
            self.assertEqual(res_build.returncode, 0)
            self.assertIn("build-ok", json.loads(res_build.stdout)["stdout"])


if __name__ == "__main__":
    unittest.main()
