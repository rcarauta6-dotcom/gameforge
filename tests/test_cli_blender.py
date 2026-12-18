"""Testes ponta a ponta via subprocesso para `gameforge blender` e MCP Blender."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"


def run_cli(*args: str, cwd: Path, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else str(SRC_DIR)
    return subprocess.run(
        [sys.executable, "-m", "gameforge", *args],
        cwd=str(cwd),
        env=env,
        input=input_text,
        capture_output=True,
        text=True,
        timeout=10,
    )


class TestCLIBlender(unittest.TestCase):
    def test_end_to_end_blender_configure_script_run_import_and_mcp_stdio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            blender_dir = base / "blender-inst"
            blender_dir.mkdir()
            fake_bin = blender_dir / "blender"
            fake_bin.write_text(
                f"""#!{sys.executable}
import sys
from pathlib import Path
args = sys.argv[1:]
if "--version" in args:
    print("Blender 4.2.0")
    sys.exit(0)
if "--python" in args:
    py_file = Path(args[args.index("--python") + 1])
    root = py_file.resolve().parents[3]
    (root / "assets" / "blender" / "exports").mkdir(parents=True, exist_ok=True)
    (root / "assets" / "blender" / f"{{py_file.stem}}.blend").write_bytes(b"BLEND")
    (root / "assets" / "blender" / "exports" / f"{{py_file.stem}}.glb").write_bytes(b"GLB")
    sys.exit(0)
""",
                encoding="utf-8",
            )
            os.chmod(fake_bin, stat.S_IRWXU)

            project = base / "unity-3d-test"
            project.mkdir()

            self.assertEqual(run_cli("init", "unity-3d-test", cwd=project).returncode, 0)
            self.assertEqual(run_cli("engine", "select", "unity", cwd=project).returncode, 0)

            res_cfg = run_cli("blender", "configure", "--path", str(blender_dir), "--export-format", "glb", "--json", cwd=project)
            self.assertEqual(res_cfg.returncode, 0, msg=res_cfg.stderr)
            self.assertTrue(json.loads(res_cfg.stdout)["ready"])

            res_ab = run_cli("blender", "art-bible", "--style", "stylized", "--workflow", "procedural", "--json", cwd=project)
            self.assertEqual(res_ab.returncode, 0, msg=res_ab.stderr)
            self.assertTrue((project / "docs" / "assets" / "ART_BIBLE.md").is_file())

            res_mcp = run_cli("mcp", "init", "--engine", "blender", "--client", "all", "--install-bridge", "--json", cwd=project)
            self.assertEqual(res_mcp.returncode, 0, msg=res_mcp.stderr)
            self.assertTrue((project / "assets" / "blender" / "gameforge_blender_bridge.py").is_file())

            res_sc = run_cli(
                "blender", "create-script", "espada-luz", "--title", "Espada de Luz", "--preset", "weapon",
                "--mode", "procedural", "--with-lods", "--with-collider", "--json", cwd=project
            )
            self.assertEqual(res_sc.returncode, 0, msg=res_sc.stderr)
            sc_data = json.loads(res_sc.stdout)
            self.assertTrue((project / sc_data["doc_path"]).is_file())
            self.assertEqual(sc_data["workflow_mode"], "procedural")

            res_run = run_cli("blender", "run-script", sc_data["script_path"], "--json", cwd=project)
            self.assertEqual(res_run.returncode, 0, msg=res_run.stderr)

            res_prev = run_cli("blender", "preview", "espada-luz", "--no-run", "--json", cwd=project)
            self.assertEqual(res_prev.returncode, 0, msg=res_prev.stderr)
            self.assertEqual(len(json.loads(res_prev.stdout)["expected_previews"]), 4)

            # Simula relatório QA gerado pelo Blender e valida via CLI `gameforge blender qa`
            qa_report = project / "assets" / "blender" / "reports" / "espada-luz_qa.json"
            qa_report.parent.mkdir(parents=True, exist_ok=True)
            qa_report.write_text(
                json.dumps(
                    {
                        "object_count": 5,
                        "triangle_count": 1400,
                        "vertex_count": 820,
                        "polygon_count": 700,
                        "ngon_count": 0,
                        "non_manifold_edges": 0,
                        "has_uv_map": True,
                        "unapplied_scale_objects": [],
                        "pivot_min_z": 0.0,
                        "pivot_at_ground_z0": True,
                        "dimensions_meters": {"x": 0.25, "y": 0.08, "z": 1.08},
                        "material_count": 4,
                        "poly_budget": 4000,
                    }
                ),
                encoding="utf-8",
            )
            res_qa = run_cli("blender", "qa", "espada-luz", "--preset", "weapon", "--json", cwd=project)
            self.assertEqual(res_qa.returncode, 0, msg=res_qa.stderr)
            self.assertTrue(json.loads(res_qa.stdout)["passed"])

            res_imp = run_cli("blender", "import", "espada-luz", "--json", cwd=project)
            self.assertEqual(res_imp.returncode, 0, msg=res_imp.stderr)
            imp_data = json.loads(res_imp.stdout)
            self.assertEqual(imp_data["imported_path"], "Assets/Models/espada-luz.glb")
            self.assertTrue((project / "Assets" / "Models" / "espada-luz.glb").is_file())

            res_next = run_cli("blender", "next", "--json", cwd=project)
            self.assertEqual(res_next.returncode, 0, msg=res_next.stderr)
            self.assertEqual(json.loads(res_next.stdout)["stage"], "build_or_review_asset")

            rpc = json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "blender_inspect_workspace", "arguments": {}}}
            ) + "\n"
            res_serve = run_cli("mcp", "serve", "--engine", "blender", cwd=project, input_text=rpc)
            self.assertEqual(res_serve.returncode, 0, msg=res_serve.stderr)
            out = json.loads(res_serve.stdout.splitlines()[0])
            ws = json.loads(out["result"]["content"][0]["text"])
            self.assertTrue(ws["available"])
            self.assertEqual(ws["asset_docs_count"], 1)


if __name__ == "__main__":
    unittest.main()
