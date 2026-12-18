"""Testes ponta a ponta via subprocesso para `gameforge mcp` e Unreal 5.9 / Unity (Feature 010)."""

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


class TestCLIMcp(unittest.TestCase):
    def test_end_to_end_unreal_5_9_select_scaffold_mcp_init_and_stdio_serve(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)

            # 1. init + engine select unreal-5.9 + scaffold + test
            self.assertEqual(run_cli("init", "fps-ue59", cwd=project).returncode, 0)
            res_sel = run_cli("engine", "select", "unreal-5.9", "--json", cwd=project)
            self.assertEqual(res_sel.returncode, 0, msg=res_sel.stderr)
            self.assertIn("Unreal Engine 5.9", (project / "docs" / "game" / "tech-stack.md").read_text(encoding="utf-8"))

            res_scaf = run_cli("scaffold", "--json", cwd=project)
            self.assertEqual(res_scaf.returncode, 0, msg=res_scaf.stderr)
            self.assertTrue((project / "FpsUe59.uproject").is_file())

            # `gameforge test` executa teste estrutural do projeto UE 5.9
            res_test = run_cli("test", cwd=project)
            self.assertEqual(res_test.returncode, 0, msg=res_test.stdout + res_test.stderr)

            # 2. mcp list + mcp init + mcp status
            res_list = run_cli("mcp", "list", "--json", cwd=project)
            self.assertEqual(res_list.returncode, 0)
            self.assertEqual(json.loads(res_list.stdout)["total"], 5)

            res_init = run_cli("mcp", "init", "--engine", "unreal-5.9", "--client", "all", "--json", cwd=project)
            self.assertEqual(res_init.returncode, 0, msg=res_init.stderr)
            self.assertTrue((project / ".gameforge" / "mcp" / "mcp-config.json").is_file())
            self.assertTrue((project / ".mcp.json").is_file())

            res_status = run_cli("mcp", "status", "--json", cwd=project)
            self.assertEqual(res_status.returncode, 0)
            self.assertIn("gameforge-unreal-5.9", json.loads(res_status.stdout)["configured_servers"])

            # 3. mcp serve via subprocesso real JSON-RPC 2.0 sobre stdin/stdout
            rpc_stream = "\n".join(
                [
                    json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                    json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}),
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 3,
                            "method": "tools/call",
                            "params": {"name": "gameforge_resume_session", "arguments": {}},
                        }
                    ),
                ]
            ) + "\n"
            res_serve = run_cli("mcp", "serve", "--engine", "auto", cwd=project, input_text=rpc_stream)
            self.assertEqual(res_serve.returncode, 0, msg=res_serve.stderr)
            lines = [json.loads(ln) for ln in res_serve.stdout.splitlines() if ln.strip()]
            self.assertEqual(len(lines), 3)
            self.assertEqual(lines[0]["result"]["serverInfo"]["engine"], "unreal-5.9")
            resume_payload = json.loads(lines[2]["result"]["content"][0]["text"])
            self.assertEqual(resume_payload["index_path"], "docs/GAME_INDEX.md")

    def test_end_to_end_gamemaker_select_scaffold_test_and_mcp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)

            self.assertEqual(run_cli("init", "teste-gm", cwd=project).returncode, 0)
            res_sel = run_cli("engine", "select", "gamemaker", "--json", cwd=project)
            self.assertEqual(res_sel.returncode, 0, msg=res_sel.stderr)
            self.assertIn("GameMaker", (project / "docs" / "game" / "tech-stack.md").read_text(encoding="utf-8"))

            res_scaf = run_cli("scaffold", "--json", cwd=project)
            self.assertEqual(res_scaf.returncode, 0, msg=res_scaf.stderr)
            self.assertTrue((project / "TesteGm.yyp").is_file())

            res_test = run_cli("test", cwd=project)
            self.assertEqual(res_test.returncode, 0, msg=res_test.stdout + res_test.stderr)

            res_init = run_cli("mcp", "init", "--engine", "gamemaker", "--client", "all", "--json", cwd=project)
            self.assertEqual(res_init.returncode, 0, msg=res_init.stderr)
            cfg = json.loads((project / ".gameforge" / "mcp" / "mcp-config.json").read_text(encoding="utf-8"))
            self.assertIn("gameforge-gamemaker", cfg["mcpServers"])
            self.assertIn("PYTHONPATH", cfg["mcpServers"]["gameforge-gamemaker"]["env"])

            rpc_stream = json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "gamemaker_inspect_project", "arguments": {}}}
            ) + "\n"
            res_serve = run_cli("mcp", "serve", "--engine", "auto", cwd=project, input_text=rpc_stream)
            self.assertEqual(res_serve.returncode, 0, msg=res_serve.stderr)
            resp = json.loads(res_serve.stdout.splitlines()[0])
            insp = json.loads(resp["result"]["content"][0]["text"])
            self.assertEqual(insp["yyp_path"], "TesteGm.yyp")


if __name__ == "__main__":
    unittest.main()
