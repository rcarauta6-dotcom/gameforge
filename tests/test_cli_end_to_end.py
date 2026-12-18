"""Testes ponta a ponta da CLI do GameForge via subprocesso (T013)."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import time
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


class TestCLIEndToEnd(unittest.TestCase):
    def test_full_happy_path_init_checkpoint_status_context_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)

            # 1. init
            t0 = time.perf_counter()
            res_init = run_cli("init", "aventura-2d", cwd=project)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            self.assertEqual(res_init.returncode, 0, msg=res_init.stderr)
            self.assertIn("aventura-2d", res_init.stdout)
            self.assertIn("/start", res_init.stdout)
            self.assertLess(elapsed_ms, 500)  # inclui startup de subprocesso Python

            # 2. init duplicado recusado (RN-03)
            res_dup = run_cli("init", "outro-nome", cwd=project)
            self.assertEqual(res_dup.returncode, 1)
            self.assertIn("gameforge status", res_dup.stderr)

            # 3. criar artefato e salvar checkpoint de conclusão da fase 1
            (project / "docs" / "game" / "game-brief.md").write_text("# Game Brief\nPlataforma 2D.\n", encoding="utf-8")
            res_cp = run_cli(
                "checkpoint",
                "save",
                "--phase",
                "ideation",
                "--status",
                "completed",
                "--summary",
                "Brief inicial aprovado",
                "--artifact",
                "game-brief=docs/game/game-brief.md",
                "--json",
                cwd=project,
            )
            self.assertEqual(res_cp.returncode, 0, msg=res_cp.stderr)
            cp_data = json.loads(res_cp.stdout)
            cp1_id = cp_data["checkpoint"]["checkpoint_id"]
            self.assertEqual(cp_data["state"]["current_phase"], "design")
            self.assertEqual(cp_data["next_command"], "/design-gdd")

            # 4. status humano e --json
            res_status = run_cli("status", cwd=project)
            self.assertEqual(res_status.returncode, 0)
            self.assertIn("1/7 fases concluídas", res_status.stdout)
            self.assertIn("/design-gdd", res_status.stdout)

            res_status_json = run_cli("status", "--json", cwd=project)
            self.assertEqual(res_status_json.returncode, 0)
            status_payload = json.loads(res_status_json.stdout)
            self.assertEqual(status_payload["completed_phases_count"], 1)
            self.assertEqual(status_payload["total_phases"], 7)

            # 5. context --json
            res_ctx = run_cli("context", "--json", cwd=project)
            self.assertEqual(res_ctx.returncode, 0)
            ctx_payload = json.loads(res_ctx.stdout)
            self.assertEqual(ctx_payload["total_files"], 1)
            self.assertEqual(ctx_payload["files"][0]["path"], "docs/game/game-brief.md")

            # 6. novo checkpoint na fase 2 e rollback para cp1
            res_cp2 = run_cli(
                "checkpoint",
                "save",
                "--phase",
                "design",
                "--status",
                "in_progress",
                "--summary",
                "Rascunho de GDD",
                cwd=project,
            )
            self.assertEqual(res_cp2.returncode, 0)

            res_rb = run_cli("rollback", cp1_id, "--json", cwd=project)
            self.assertEqual(res_rb.returncode, 0, msg=res_rb.stderr)
            rb_payload = json.loads(res_rb.stdout)
            self.assertEqual(rb_payload["restored_checkpoint_id"], cp1_id)
            self.assertTrue(rb_payload["backup_checkpoint_id"].startswith("backup-"))

            # 7. checkpoint list --json contém regulares + backup
            res_list = run_cli("checkpoint", "list", "--json", cwd=project)
            self.assertEqual(res_list.returncode, 0)
            list_payload = json.loads(res_list.stdout)
            kinds = {item["kind"] for item in list_payload["checkpoints"]}
            self.assertIn("regular", kinds)
            self.assertIn("rollback_backup", kinds)

    def test_status_outside_project_returns_friendly_error_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = run_cli("status", cwd=Path(tmp))
            self.assertEqual(res.returncode, 1)
            self.assertNotIn("Traceback", res.stderr)
            self.assertIn("gameforge init", res.stderr)

    def test_corrupted_state_json_guides_rollback_and_recovers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            run_cli("init", "corrupcao-2d", cwd=project)
            res_cp = run_cli("checkpoint", "save", "--summary", "Ponto seguro", "--json", cwd=project)
            cp_id = json.loads(res_cp.stdout)["checkpoint"]["checkpoint_id"]

            (project / ".gameforge" / "state.json").write_text("INVALID JSON {{{", encoding="utf-8")

            res_status = run_cli("status", cwd=project)
            self.assertEqual(res_status.returncode, 1)
            self.assertNotIn("Traceback", res_status.stderr)
            self.assertIn(f"gameforge rollback {cp_id}", res_status.stderr)

            res_rb = run_cli("rollback", cp_id, cwd=project)
            self.assertEqual(res_rb.returncode, 0, msg=res_rb.stderr)
            res_ok = run_cli("status", "--json", cwd=project)
            self.assertEqual(res_ok.returncode, 0)
            self.assertEqual(json.loads(res_ok.stdout)["project_name"], "corrupcao-2d")

    def test_readonly_directory_returns_exit_code_2(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("Root ignora permissão chmod somente-leitura")
        with tempfile.TemporaryDirectory() as tmp:
            locked = Path(tmp) / "readonly_dir"
            locked.mkdir()
            os.chmod(locked, stat.S_IRUSR | stat.S_IXUSR)
            try:
                res = run_cli("init", "bloqueado", cwd=locked)
                self.assertEqual(res.returncode, 2)
                self.assertNotIn("Traceback", res.stderr)
                self.assertIn("ERRO:", res.stderr)
            finally:
                os.chmod(locked, stat.S_IRWXU)


if __name__ == "__main__":
    unittest.main()
