"""Testes unitários do gerador de starters jogáveis (T002)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from gameforge.engine_advisor import select_engine
from gameforge.errors import (
    EngineNotConfiguredError,
    GameForgeIOError,
    ScaffoldConflictError,
    UnknownEngineProfileError,
)
from gameforge.scaffolder import scaffold_project
from gameforge.state import init_project


class TestScaffolder(unittest.TestCase):
    def test_scaffold_web_html5_creates_6_files_and_valid_package_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "nave-2d")

            t0 = time.perf_counter()
            res = scaffold_project(root, profile="web-html5")
            elapsed_ms = (time.perf_counter() - t0) * 1000
            self.assertLess(elapsed_ms, 150.0)
            self.assertEqual(res["profile"], "web-html5")
            self.assertEqual(
                set(res["created_files"]),
                {
                    "package.json",
                    "index.html",
                    "src/game_logic.mjs",
                    "src/main.js",
                    "electron/main.cjs",
                    "tests/game_logic.test.mjs",
                },
            )
            pkg = json.loads((root / "package.json").read_text(encoding="utf-8"))
            for key in ("dev", "test", "build", "package:desktop"):
                self.assertIn(key, pkg["scripts"])

            if shutil.which("node"):
                proc = subprocess.run(["node", "--test"], cwd=str(root), capture_output=True, text=True, timeout=10)
                self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_scaffold_pygame_infers_selected_engine_and_passes_real_unittest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "salto-2d")
            select_engine(root, "pygame")

            # Sem argumento: infere selected_engine == "pygame"
            res = scaffold_project(root)
            self.assertEqual(res["profile"], "pygame")
            self.assertEqual(
                set(res["created_files"]),
                {"game_core.py", "main.py", "requirements.txt", "tests/test_game_core.py"},
            )
            self.assertIsNotNone(res["checkpoint_id"])

            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_scaffold_godot4_creates_valid_project_and_scene(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "caverna-2d")

            res = scaffold_project(root, profile="godot4-2d")
            self.assertEqual(
                set(res["created_files"]),
                {"project.godot", "scenes/Main.tscn", "scripts/player.gd", "tests/test_smoke.gd"},
            )
            proj_txt = (root / "project.godot").read_text(encoding="utf-8")
            self.assertIn("config_version=5", proj_txt)
            self.assertIn("caverna-2d", proj_txt)
            scene_txt = (root / "scenes" / "Main.tscn").read_text(encoding="utf-8")
            self.assertIn("CollisionShape2D", scene_txt)
            self.assertIn("ColorRect", scene_txt)

    def test_scaffold_gamemaker_creates_valid_yyp_gml_and_passing_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "pixel-hero")

            res = scaffold_project(root, profile="gamemaker")
            self.assertEqual(res["profile"], "gamemaker")
            self.assertIn("PixelHero.yyp", res["created_files"])
            self.assertIn("objects/obj_player/obj_player.yy", res["created_files"])
            self.assertIn("objects/obj_player/Step_0.gml", res["created_files"])
            self.assertIn("rooms/rm_main/rm_main.yy", res["created_files"])
            self.assertIn("scripts/scr_game_logic/scr_game_logic.gml", res["created_files"])

            yyp = json.loads((root / "PixelHero.yyp").read_text(encoding="utf-8"))
            self.assertEqual(yyp["resourceType"], "GMProject")

            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_scaffold_unity_creates_project_and_mcp_editor_bridge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "unity-shooter")

            res = scaffold_project(root, profile="unity")
            self.assertEqual(res["profile"], "unity")
            self.assertIn("Assets/Editor/GameForgeMcpBridge.cs", res["created_files"])
            self.assertIn("Assets/Editor/GameForgeBuild.cs", res["created_files"])
            self.assertIn("Assets/Scenes/Main.unity", res["created_files"])
            self.assertIn("Assets/Scripts/PlayerController.cs", res["created_files"])
            self.assertIn("Assets/Scripts/GameForge.UnityShooter.asmdef", res["created_files"])
            self.assertIn("Assets/Tests/EditMode/GameForge.UnityShooter.Tests.asmdef", res["created_files"])
            self.assertIn("ProjectSettings/ProjectVersion.txt", res["created_files"])
            bridge_txt = (root / "Assets" / "Editor" / "GameForgeMcpBridge.cs").read_text(encoding="utf-8")
            self.assertIn("save_scenes", bridge_txt)
            self.assertIn("unsupported_action", bridge_txt)

    def test_scaffold_unreal_5_9_creates_valid_uproject_bridge_and_passing_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "unreal-quest")

            res = scaffold_project(root, profile="unreal-5.9")
            self.assertEqual(res["profile"], "unreal-5.9")
            self.assertIn("UnrealQuest.uproject", res["created_files"])
            self.assertIn("Source/UnrealQuest.Target.cs", res["created_files"])
            self.assertIn("Source/UnrealQuestEditor.Target.cs", res["created_files"])
            self.assertIn("Source/UnrealQuest/Private/UnrealQuest.cpp", res["created_files"])
            self.assertIn("Content/Python/gameforge_mcp_bridge.py", res["created_files"])

            uproject = json.loads((root / "UnrealQuest.uproject").read_text(encoding="utf-8"))
            self.assertEqual(uproject["EngineAssociation"], "5.9")
            bridge_txt = (root / "Content" / "Python" / "gameforge_mcp_bridge.py").read_text(encoding="utf-8")
            self.assertIn("register_live_poller", bridge_txt)
            self.assertIn("save_all", bridge_txt)

            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "Tests", "-v"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_conflict_protection_dry_run_and_custom_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "protegido-2d")

            # Sem engine selecionada nem argumento -> erro amigável
            with self.assertRaises(EngineNotConfiguredError):
                scaffold_project(root)

            # custom não gera starter automático
            with self.assertRaises(UnknownEngineProfileError):
                scaffold_project(root, profile="custom")

            # dry-run não escreve nada em disco
            dry = scaffold_project(root, profile="pygame", dry_run=True)
            self.assertTrue(dry["dry_run"])
            self.assertFalse((root / "main.py").exists())

            # Conflito bloqueia sem --force e preserva conteúdo existente
            (root / "main.py").write_text("# meu codigo\n", encoding="utf-8")
            with self.assertRaises(ScaffoldConflictError):
                scaffold_project(root, profile="pygame", force=False)
            self.assertEqual((root / "main.py").read_text(encoding="utf-8"), "# meu codigo\n")
            self.assertFalse((root / "game_core.py").exists())

            # Com --force sobrescreve
            scaffold_project(root, profile="pygame", force=True)
            self.assertTrue((root / "game_core.py").is_file())

    def test_io_error_rolls_back_partially_created_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "rollback-2d")
            real_write = __import__("gameforge.scaffolder", fromlist=["atomic_write_text"]).atomic_write_text
            calls = 0

            def flaky_write(path: Path, content: str) -> None:
                nonlocal calls
                calls += 1
                if calls == 3:
                    raise GameForgeIOError("Disco cheio simulado")
                real_write(path, content)

            with mock.patch("gameforge.scaffolder.atomic_write_text", side_effect=flaky_write):
                with self.assertRaises(GameForgeIOError):
                    scaffold_project(root, profile="pygame")

            self.assertFalse((root / "game_core.py").exists())
            self.assertFalse((root / "main.py").exists())


if __name__ == "__main__":
    unittest.main()
