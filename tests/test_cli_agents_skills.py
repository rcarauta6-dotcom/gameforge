"""Testes ponta a ponta via subprocesso para agents, install-skills e uninstall-skills (T007)."""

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


class TestCLIAgentsSkills(unittest.TestCase):
    def test_agents_list_for_phase_help_and_install_uninstall_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)

            # agents list --json
            res_list = run_cli("agents", "list", "--json", cwd=project)
            self.assertEqual(res_list.returncode, 0, msg=res_list.stderr)
            self.assertEqual(json.loads(res_list.stdout)["total"], 21)

            # agents for-phase ideation --json
            res_phase = run_cli("agents", "for-phase", "ideation", "--json", cwd=project)
            self.assertEqual(res_phase.returncode, 0)
            ids = [a["id"] for a in json.loads(res_phase.stdout)["agents"]]
            self.assertEqual(ids, ["creative-director", "game-designer"])

            # agents help
            res_help = run_cli("agents", "help", cwd=project)
            self.assertEqual(res_help.returncode, 0)
            self.assertIn("Tier 1", res_help.stdout)
            self.assertIn("Creative Director", res_help.stdout)

            # install-skills --target antigravity
            res_inst = run_cli("install-skills", "--target", "antigravity", "--json", cwd=project)
            self.assertEqual(res_inst.returncode, 0, msg=res_inst.stderr)
            inst_payload = json.loads(res_inst.stdout)
            self.assertEqual(inst_payload["root_skills_count"], 11)
            self.assertEqual(inst_payload["agents_count"], 21)

            # target inválido retorna código 1 sem traceback
            res_bad = run_cli("install-skills", "--target", "desconhecido", cwd=project)
            self.assertEqual(res_bad.returncode, 1)
            self.assertNotIn("Traceback", res_bad.stderr)

            # uninstall-skills limpa tudo do GameForge
            res_uninst = run_cli("uninstall-skills", "--json", cwd=project)
            self.assertEqual(res_uninst.returncode, 0)
            self.assertEqual(json.loads(res_uninst.stdout)["removed_count"], 32)


if __name__ == "__main__":
    unittest.main()
