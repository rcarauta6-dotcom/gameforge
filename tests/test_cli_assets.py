"""Testes ponta a ponta via subprocesso para `gameforge assets` (T007)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_assets_gen import verify_png_bytes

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


class TestCLIAssets(unittest.TestCase):
    def test_assets_list_sprite_sfx_and_generate_pack_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertEqual(run_cli("init", "pixel-aventura", cwd=project).returncode, 0)

            res_list = run_cli("assets", "list", "--json", cwd=project)
            self.assertEqual(res_list.returncode, 0, msg=res_list.stderr)
            catalog = json.loads(res_list.stdout)
            self.assertEqual(len(catalog["sprites"]), 6)
            self.assertEqual(len(catalog["sfx"]), 6)

            res_sp = run_cli("assets", "sprite", "player", "--palette", "dungeon", "--scale", "2", "--json", cwd=project)
            self.assertEqual(res_sp.returncode, 0, msg=res_sp.stderr)
            sp_data = json.loads(res_sp.stdout)
            self.assertEqual(verify_png_bytes((project / sp_data["path"]).read_bytes()), (32, 32))

            # Conflito sem --force retorna código 1 sem traceback
            res_conf = run_cli("assets", "sprite", "player", cwd=project)
            self.assertEqual(res_conf.returncode, 1)
            self.assertNotIn("Traceback", res_conf.stderr)

            res_sfx = run_cli("assets", "sfx", "victory", "--json", cwd=project)
            self.assertEqual(res_sfx.returncode, 0)
            self.assertTrue((project / json.loads(res_sfx.stdout)["path"]).is_file())

            res_pack = run_cli("assets", "generate-pack", "--palette", "neon", "--force", "--json", cwd=project)
            self.assertEqual(res_pack.returncode, 0, msg=res_pack.stderr)
            pack_data = json.loads(res_pack.stdout)
            self.assertEqual(len(pack_data["sprites"]), 6)
            self.assertEqual(len(pack_data["sfx"]), 6)
            self.assertTrue((project / pack_data["manifest_path"]).is_file())


if __name__ == "__main__":
    unittest.main()
