"""Testes unitários da orquestração Blender, documentação docs/assets/, bridge segura e MCP Blender."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gameforge.blender_pipeline import (
    configure_blender,
    generate_blender_model_script,
    get_asset_orchestration_plan,
    get_blender_status,
    import_asset_to_engine,
    install_blender_bridge,
    run_blender_script,
)
from gameforge.docs_hub import GAME_INDEX_REL_PATH, get_discovery_questions, list_hub_docs
from gameforge.engine_advisor import select_engine
from gameforge.mcp_server import GameForgeMcpServer, init_mcp_config
from gameforge.state import init_project


def _create_fake_blender_in_dir(folder: Path) -> Path:
    """Cria um executável `blender` simulado numa pasta para testar detecção por pasta e execução headless."""
    folder.mkdir(parents=True, exist_ok=True)
    exe = folder / "blender"
    script = f"""#!{sys.executable}
import sys
from pathlib import Path

args = sys.argv[1:]
if "--version" in args:
    print("Blender 4.3.2")
    sys.exit(0)
if "--python" in args:
    idx = args.index("--python")
    py_file = Path(args[idx + 1])
    # Simula geração de .blend e export .glb/.png com base no nome do script
    slug = py_file.stem
    project_root = py_file.resolve().parents[3]
    (project_root / "assets" / "blender").mkdir(parents=True, exist_ok=True)
    (project_root / "assets" / "blender" / "exports").mkdir(parents=True, exist_ok=True)
    (project_root / "assets" / "blender" / f"{{slug}}.blend").write_bytes(b"BLENDER_FAKE")
    ext = ".png" if "png_sprite" in py_file.read_text(encoding="utf-8") else ".glb"
    (project_root / "assets" / "blender" / "exports" / f"{{slug}}{{ext}}").write_bytes(b"EXPORT_OK")
    print(f"FAKE_BLENDER_OK {{slug}}{{ext}}")
    sys.exit(0)
sys.exit(0)
"""
    exe.write_text(script, encoding="utf-8")
    os.chmod(exe, stat.S_IRWXU)
    return exe


class TestBlenderPipeline(unittest.TestCase):
    def test_asset_category_questions_and_docs_assets_folder(self) -> None:
        q = get_discovery_questions("asset", title="Cavaleiro 3D")
        self.assertEqual(q["category"], "asset")
        self.assertEqual(q["folder"], "docs/assets")
        self.assertGreaterEqual(len(q["questions"]), 5)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "jogo-com-blender")
            self.assertTrue((root / "docs" / "assets").is_dir())
            index_txt = (root / GAME_INDEX_REL_PATH).read_text(encoding="utf-8")
            self.assertIn("docs/assets/", index_txt)
            self.assertIn("Blender", index_txt)

    def test_configure_blender_by_folder_create_run_and_import_to_unity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            blender_dir = base / "blender-4.3"
            _create_fake_blender_in_dir(blender_dir)

            root = base / "meu-jogo-unity"
            root.mkdir()
            init_project(root, "meu-jogo-unity")
            select_engine(root, "unity")

            # Antes de configurar, orquestração pede a pasta do Blender (caso não esteja no PATH)
            st_before = get_blender_status(root)
            if not st_before["available"]:
                plan0 = get_asset_orchestration_plan(root)
                self.assertEqual(plan0["stage"], "configure_blender_path")
                self.assertIn("pasta", plan0["question_for_user_ptbr"].lower())

            # Configura passando a PASTA onde o Blender está
            cfg = configure_blender(root, blender_path=str(blender_dir), export_format="glb")
            self.assertTrue(cfg["ready"], msg=cfg)
            self.assertEqual(cfg["blender_config"]["version"], "Blender 4.3.2")
            self.assertEqual(cfg["blender_config"]["engine_import_dir"], "Assets/Models")

            # Próximo passo agora é perguntar o primeiro modelo
            plan1 = get_asset_orchestration_plan(root)
            self.assertEqual(plan1["stage"], "plan_first_asset")

            # Gera script bpy + documenta automaticamente em docs/assets/heroi.md
            sc = generate_blender_model_script(
                root,
                "heroi",
                title="Herói Principal",
                preset="character",
                primary_color="#339af0",
                accent_color="#fcc419",
            )
            self.assertTrue((root / sc["script_path"]).is_file())
            self.assertTrue((root / "docs" / "assets" / "heroi.md").is_file())
            self.assertIn("Principled BSDF", (root / sc["script_path"]).read_text(encoding="utf-8"))

            # Executa no Blender configurado (fake executável)
            run_res = run_blender_script(root, sc["script_path"])
            self.assertTrue(run_res["success"], msg=run_res)
            self.assertTrue((root / "assets" / "blender" / "heroi.blend").is_file())
            self.assertTrue((root / "assets" / "blender" / "exports" / "heroi.glb").is_file())

            # Importa para Unity (`Assets/Models/heroi.glb`) + dispara refresh_assets na bridge
            imp = import_asset_to_engine(root, "heroi")
            self.assertEqual(imp["imported_path"], "Assets/Models/heroi.glb")
            self.assertTrue((root / "Assets" / "Models" / "heroi.glb").is_file())
            self.assertIsNotNone(imp["unity_refresh_command_id"])
            inbox_files = list((root / ".gameforge" / "mcp" / "unity-bridge" / "inbox").glob("*.json"))
            self.assertEqual(len(inbox_files), 1)
            self.assertEqual(json.loads(inbox_files[0].read_text(encoding="utf-8"))["action"], "refresh_assets")

            # Verifica documentação atualizada em docs/assets/heroi.md e docs/GAME_INDEX.md
            assets_docs = list_hub_docs(root, category="asset")
            self.assertEqual(len(assets_docs), 1)
            self.assertGreaterEqual(assets_docs[0]["done_count"], 2)
            self.assertIn("assets/heroi.md", (root / GAME_INDEX_REL_PATH).read_text(encoding="utf-8"))

    def test_unity_install_bridge_preserves_existing_manifest_and_project_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Simula projeto criado no Unity Hub com Packages/manifest.json real
            (root / "Packages").mkdir(parents=True)
            manifest_path = root / "Packages" / "manifest.json"
            manifest_path.write_text('{"dependencies":{"com.unity.feature.2d":"2.0.1"}}\n', encoding="utf-8")

            init_project(root, "unity-2d-hub")
            select_engine(root, "unity")
            res = init_mcp_config(root, engine="unity", client="all", install_bridge=True)

            self.assertEqual(res["installed_bridge_path"], "Assets/Editor/GameForgeMcpBridge.cs")
            self.assertTrue((root / "Assets" / "Editor" / "GameForgeMcpBridge.cs").is_file())
            # Garante que manifest.json real do Unity Hub NÃO foi tocado!
            self.assertIn("com.unity.feature.2d", manifest_path.read_text(encoding="utf-8"))

    def test_blender_mcp_server_end_to_end_jsonrpc_and_2d_sprite_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            blender_dir = base / "blender-dir"
            _create_fake_blender_in_dir(blender_dir)

            root = base / "jogo-2d-gm"
            root.mkdir()
            init_project(root, "jogo-2d-gm")
            select_engine(root, "gamemaker")
            install_blender_bridge(root)

            server = GameForgeMcpServer(root, engine="blender")

            # 1. blender_configure_path com png_sprite
            r_cfg = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "blender_configure_path",
                        "arguments": {"blender_path": str(blender_dir), "export_format": "png_sprite"},
                    },
                }
            )
            assert r_cfg is not None
            self.assertFalse(r_cfg["result"]["isError"])
            cfg_data = json.loads(r_cfg["result"]["content"][0]["text"])
            self.assertTrue(cfg_data["ready"])
            self.assertEqual(cfg_data["blender_config"]["engine_import_dir"], "sprites/blender")

            # 2. blender_create_model_script
            r_sc = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "blender_create_model_script",
                        "arguments": {"slug": "slime-verde", "title": "Slime Verde", "preset": "enemy"},
                    },
                }
            )
            assert r_sc is not None
            self.assertFalse(r_sc["result"]["isError"])
            sc_data = json.loads(r_sc["result"]["content"][0]["text"])
            self.assertEqual(sc_data["export_path"], "assets/blender/exports/slime-verde.png")

            # 3. blender_run_script
            r_run = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "blender_run_script", "arguments": {"script_path": sc_data["script_path"]}},
                }
            )
            assert r_run is not None
            self.assertFalse(r_run["result"]["isError"])

            # 4. blender_import_to_engine -> sprites/blender/slime-verde.png
            r_imp = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "blender_import_to_engine", "arguments": {"slug": "slime-verde"}},
                }
            )
            assert r_imp is not None
            self.assertFalse(r_imp["result"]["isError"])
            imp_data = json.loads(r_imp["result"]["content"][0]["text"])
            self.assertEqual(imp_data["imported_path"], "sprites/blender/slime-verde.png")
            self.assertTrue((root / "sprites" / "blender" / "slime-verde.png").is_file())

            # 5. blender_queue_editor_command
            r_q = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {"name": "blender_queue_editor_command", "arguments": {"action": "list_objects"}},
                }
            )
            assert r_q is not None
            self.assertFalse(r_q["result"]["isError"])
            q_data = json.loads(r_q["result"]["content"][0]["text"])
            self.assertTrue((root / q_data["inbox_path"]).is_file())


if __name__ == "__main__":
    unittest.main()
