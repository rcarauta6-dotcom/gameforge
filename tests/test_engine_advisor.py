"""Testes unitários do consultor agnóstico de engine, diagnóstico e wrappers (T003)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from gameforge.engine_advisor import (
    check_environment,
    list_engine_profiles,
    recommend_engines,
    run_engine_command,
    select_engine,
    verify_environment,
)
from gameforge.errors import (
    EngineCommandError,
    EngineNotConfiguredError,
    UnknownEngineProfileError,
)
from gameforge.state import init_project, load_state, save_state


class TestEngineAdvisor(unittest.TestCase):
    def test_check_environment_completes_under_2s_and_detects_python(self) -> None:
        t0 = time.perf_counter()
        report = check_environment()
        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 2.0)
        self.assertIn(report["os_name"], ("linux", "windows", "darwin"))
        self.assertTrue(report["python_version"])
        self.assertEqual(
            set(report["detected_tools"].keys()),
            {"python3", "node", "npm", "godot", "gamemaker", "blender", "love", "git", "dotnet", "unity", "unreal-editor"},
        )
        self.assertTrue(report["detected_tools"]["python3"]["available"])

    def test_check_environment_handles_tool_timeout_gracefully(self) -> None:
        with mock.patch("shutil.which", side_effect=lambda name: f"/usr/bin/{name}" if name == "godot" else None):
            with mock.patch(
                "subprocess.run",
                side_effect=subprocess.TimeoutExpired(cmd=["godot", "--version"], timeout=0.5),
            ):
                report = check_environment(timeout_s=0.1)

        godot_info = report["detected_tools"]["godot"]
        self.assertFalse(godot_info["available"])
        self.assertEqual(godot_info["status"], "timeout")

    def test_profiles_include_web_html5_gamemaker_unity_unreal_5_9_and_custom(self) -> None:
        profiles = list_engine_profiles()
        by_id = {p["id"]: p for p in profiles}
        self.assertEqual(
            set(by_id.keys()),
            {"web-html5", "pygame", "godot4-2d", "gamemaker", "unity", "unreal-5.9", "custom"},
        )

        web = by_id["web-html5"]
        self.assertIn("windows", web["export_targets"])
        self.assertIn("linux", web["export_targets"])
        self.assertIn("package:desktop", web["default_commands"]["build"])
        self.assertIn("MCP", by_id["unity"]["display_name"])
        self.assertIn("MCP", by_id["gamemaker"]["display_name"])
        self.assertIn("5.9", by_id["unreal-5.9"]["display_name"])
        self.assertIn("res://tests/test_smoke.gd", by_id["godot4-2d"]["default_commands"]["test"])

    def test_recommend_engines_returns_ranked_profiles_with_rationale(self) -> None:
        fake_env = {
            "os_name": "linux",
            "python_version": "3.12.0",
            "detected_tools": {
                "python3": {"available": True, "status": "ok", "version": "3.12.0", "path": "/usr/bin/python3"},
                "node": {"available": True, "status": "ok", "version": "20.0.0", "path": "/usr/bin/node"},
                "npm": {"available": True, "status": "ok", "version": "10.0.0", "path": "/usr/bin/npm"},
                "godot": {"available": False, "status": "missing", "version": None, "path": None},
                "love": {"available": False, "status": "missing", "version": None, "path": None},
                "git": {"available": True, "status": "ok", "version": "2.40.0", "path": "/usr/bin/git"},
            },
        }
        ranked = recommend_engines(fake_env, genre="plataforma")
        self.assertEqual(len(ranked), 6)
        self.assertGreaterEqual(ranked[0]["fit_score"], ranked[-1]["fit_score"])
        self.assertTrue(ranked[0]["reason_ptbr"])

    def test_select_web_html5_persists_state_and_generates_tech_stack_with_desktop_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "corrida-2d")

            result = select_engine(root, "web-html5", rationale="Roda no navegador e empacota para desktop")
            state = load_state(root)
            self.assertEqual(state.selected_engine, "web-html5")
            self.assertIn("package:desktop", state.engine_commands["build"])
            self.assertEqual(state.artifacts["tech-stack"], "docs/game/tech-stack.md")

            tech_md = (root / result["tech_stack_path"]).read_text(encoding="utf-8")
            self.assertIn("Electron", tech_md)
            self.assertIn("Tauri", tech_md)

    def test_select_custom_requires_all_commands_and_works_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "custom-2d")

            with self.assertRaises(UnknownEngineProfileError):
                select_engine(root, "custom")

            py = sys.executable
            select_engine(
                root,
                "custom",
                rationale="Motor customizado de teste",
                verify_cmd=f'{py} -c "print(\'ok-verify\')"',
                run_cmd=f'{py} -c "print(\'ok-run\')"',
                test_cmd=f'{py} -c "print(\'ok-test\')"',
                build_cmd=f'{py} -c "print(\'ok-build\')"',
            )

            ver = verify_environment(root)
            self.assertTrue(ver["ready"], msg=ver)

            run_res = run_engine_command(root, "run")
            self.assertEqual(run_res["returncode"], 0)

    def test_run_before_engine_selection_and_empty_or_missing_binary_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "sem-engine")

            # EC-02: rodar antes de selecionar engine
            with self.assertRaises(EngineNotConfiguredError):
                run_engine_command(root, "run")

            # EC-04: comando vazio gravado no state.json
            state = load_state(root)
            state.selected_engine = "custom"
            state.engine_commands = {"run": "   "}
            save_state(root, state)
            with self.assertRaises(EngineCommandError) as ctx:
                run_engine_command(root, "run")
            self.assertEqual(ctx.exception.exit_code, 2)

            # EC-03: executável removido do PATH não corrompe state.json
            state.engine_commands = {"run": "binario_totalmente_inexistente_xyz123 --play"}
            save_state(root, state)
            before_bytes = (root / ".gameforge" / "state.json").read_bytes()
            with self.assertRaises(EngineNotConfiguredError) as ctx2:
                run_engine_command(root, "run")
            self.assertIn("gameforge env verify", ctx2.exception.format_human())
            self.assertEqual((root / ".gameforge" / "state.json").read_bytes(), before_bytes)


if __name__ == "__main__":
    unittest.main()
