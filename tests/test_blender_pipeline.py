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
    ART_BIBLE_REL_PATH,
    configure_blender,
    evaluate_mesh_qa_report,
    generate_blender_model_script,
    generate_turnaround_preview,
    get_asset_orchestration_plan,
    get_blender_status,
    import_asset_to_engine,
    init_art_bible,
    inspect_asset_qa,
    install_blender_bridge,
    run_blender_script,
)
from gameforge.errors import InvalidPhaseError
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

    def test_art_bible_workflow_modes_turnaround_and_mesh_qa_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            blender_dir = base / "blender-4.4"
            _create_fake_blender_in_dir(blender_dir)

            root = base / "rpg-3d-pro"
            root.mkdir()
            init_project(root, "rpg-3d-pro")
            select_engine(root, "unreal-5.9")
            configure_blender(root, blender_path=str(blender_dir), export_format="glb")

            # 1. Art Bible criada e registrada sem poluir contagem de asset_docs
            ab = init_art_bible(
                root,
                style="stylized",
                camera="3rd-person",
                default_workflow="hybrid",
                primary_color="#3b82f6",
                accent_color="#f59e0b",
            )
            self.assertEqual(ab["path"], ART_BIBLE_REL_PATH)
            self.assertTrue((root / ART_BIBLE_REL_PATH).is_file())
            self.assertIn("UCX_", (root / ART_BIBLE_REL_PATH).read_text(encoding="utf-8"))
            st = get_blender_status(root)
            self.assertTrue(st["art_bible_present"])
            self.assertEqual(st["asset_docs_count"], 0)

            # 2. Modo procedural avançado (bmesh + PBR + UV + LODs + UCX collider + turnaround + QA)
            sc_proc = generate_blender_model_script(
                root,
                "espada-runica",
                title="Espada Rúnica",
                preset="weapon",
                workflow_mode="procedural",
                with_lods=True,
                with_collider=True,
                poly_budget=3500,
            )
            proc_code = (root / sc_proc["script_path"]).read_text(encoding="utf-8")
            self.assertIn("import bmesh", proc_code)
            self.assertIn("make_pbr_material", proc_code)
            self.assertIn("ensure_uv_unwrap", proc_code)
            self.assertIn("generate_lods_and_collider", proc_code)
            self.assertIn('COLLIDER_PREFIX = "UCX_"', proc_code)
            self.assertIn("render_turnaround_views", proc_code)
            self.assertIn("write_mesh_qa_report", proc_code)

            # 3. Modo hybrid exige --source-mesh e gera script de limpeza/decimate/normalização
            with self.assertRaises(InvalidPhaseError):
                generate_blender_model_script(root, "chefe-falha", workflow_mode="hybrid")

            sc_hyb = generate_blender_model_script(
                root,
                "chefe-dragao",
                title="Chefe Dragão",
                preset="enemy",
                workflow_mode="hybrid",
                source_mesh="assets/blender/references/dragao_raw.glb",
                target_height=3.2,
                poly_budget=12000,
                with_lods=True,
            )
            hyb_code = (root / sc_hyb["script_path"]).read_text(encoding="utf-8")
            self.assertIn("remove_doubles", hyb_code)
            self.assertIn("GF_AutoBudgetDecimate", hyb_code)
            self.assertIn("dragao_raw.glb", hyb_code)

            # 4. Modo copilot gera gaiola de proporção e referências Front/Side
            sc_cop = generate_blender_model_script(
                root,
                "armadura-real",
                title="Armadura Real",
                preset="character",
                workflow_mode="copilot",
                reference_front="assets/blender/references/armadura_front.png",
                reference_side="assets/blender/references/armadura_side.png",
                target_height=1.85,
            )
            cop_code = (root / sc_cop["script_path"]).read_text(encoding="utf-8")
            self.assertIn("GF_ReferenceCage_1.85m", cop_code)
            self.assertIn("Ref_Front", cop_code)
            self.assertIn("Ref_Side", cop_code)

            # 5. Preview turnaround gera script de 4 vistas
            prev = generate_turnaround_preview(root, "espada-runica", run_now=False)
            self.assertTrue((root / prev["preview_script_path"]).is_file())
            self.assertEqual(len(prev["expected_previews"]), 4)

            # 6. Avaliação determinística de QA técnico (PASS e FAIL)
            qa_pass = evaluate_mesh_qa_report(
                {
                    "object_count": 3,
                    "triangle_count": 1850,
                    "vertex_count": 1020,
                    "polygon_count": 920,
                    "ngon_count": 0,
                    "non_manifold_edges": 0,
                    "has_uv_map": True,
                    "unapplied_scale_objects": [],
                    "pivot_min_z": 0.0,
                    "pivot_at_ground_z0": True,
                    "dimensions_meters": {"x": 0.3, "y": 0.1, "z": 1.05},
                    "material_count": 3,
                    "poly_budget": 3500,
                }
            )
            self.assertTrue(qa_pass["passed"])
            self.assertEqual(qa_pass["score"], 100)

            qa_fail = evaluate_mesh_qa_report(
                {
                    "object_count": 1,
                    "triangle_count": 45000,
                    "vertex_count": 25000,
                    "polygon_count": 22000,
                    "ngon_count": 3000,
                    "non_manifold_edges": 12,
                    "has_uv_map": False,
                    "unapplied_scale_objects": ["Sword_Bad"],
                    "pivot_min_z": -0.45,
                    "pivot_at_ground_z0": False,
                    "material_count": 0,
                    "poly_budget": 4000,
                }
            )
            self.assertFalse(qa_fail["passed"])
            codes = {i["code"] for i in qa_fail["issues"]}
            self.assertEqual(codes, {"OVER_POLY_BUDGET", "MISSING_UV", "UNAPPLIED_SCALE", "PIVOT_NOT_AT_Z0"})

            # 7. inspect_asset_qa lê JSON gravado e atualiza docs/assets/<slug>.md
            report_abs = root / "assets" / "blender" / "reports" / "espada-runica_qa.json"
            report_abs.parent.mkdir(parents=True, exist_ok=True)
            report_abs.write_text(
                json.dumps(
                    {
                        "object_count": 4,
                        "triangle_count": 2100,
                        "vertex_count": 1150,
                        "polygon_count": 1050,
                        "ngon_count": 0,
                        "non_manifold_edges": 0,
                        "has_uv_map": True,
                        "unapplied_scale_objects": [],
                        "pivot_min_z": 0.0,
                        "pivot_at_ground_z0": True,
                        "dimensions_meters": {"x": 0.32, "y": 0.09, "z": 1.05},
                        "material_count": 4,
                        "poly_budget": 3500,
                    }
                ),
                encoding="utf-8",
            )
            qa_insp = inspect_asset_qa(root, "espada-runica", preset="weapon")
            self.assertTrue(qa_insp["passed"])
            self.assertIn("QA técnico aprovado", (root / "docs" / "assets" / "espada-runica.md").read_text(encoding="utf-8"))

            # 8. Novas tools MCP: blender_init_art_bible, blender_render_turnaround, blender_inspect_asset_qa
            server = GameForgeMcpServer(root, engine="blender")
            r_qa = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "tools/call",
                    "params": {"name": "blender_inspect_asset_qa", "arguments": {"slug": "espada-runica", "preset": "weapon"}},
                }
            )
            assert r_qa is not None
            self.assertFalse(r_qa["result"]["isError"])
            self.assertTrue(json.loads(r_qa["result"]["content"][0]["text"])["passed"])

    def test_all_generated_blender_scripts_parse_as_valid_python(self) -> None:
        import ast
        from gameforge.blender_pipeline import (
            MODEL_PRESETS,
            SUPPORTED_EXPORT_FORMATS,
            build_blender_bridge_script,
        )

        # Bridge script deve ser Python sintaticamente válido
        ast.parse(build_blender_bridge_script())

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "syntax-check-3d")
            select_engine(root, "unity")

            # Testa todos os presets em modo procedural + todos os formatos de exportação
            for idx, preset in enumerate(MODEL_PRESETS):
                fmt = SUPPORTED_EXPORT_FORMATS[idx % len(SUPPORTED_EXPORT_FORMATS)]
                sc = generate_blender_model_script(
                    root,
                    f"asset-{preset}",
                    preset=preset,
                    workflow_mode="procedural",
                    export_format=fmt,
                    with_lods=True,
                    with_collider=True,
                )
                ast.parse((root / sc["script_path"]).read_text(encoding="utf-8"))

            # Testa hybrid e copilot + preview script
            sc_h = generate_blender_model_script(
                root,
                "asset-hybrid",
                preset="character",
                workflow_mode="hybrid",
                source_mesh="assets/blender/references/base.glb",
            )
            ast.parse((root / sc_h["script_path"]).read_text(encoding="utf-8"))

            sc_c = generate_blender_model_script(
                root,
                "asset-copilot",
                preset="character",
                workflow_mode="copilot",
                reference_front="assets/blender/references/f.png",
                reference_side="assets/blender/references/s.png",
            )
            ast.parse((root / sc_c["script_path"]).read_text(encoding="utf-8"))

            prev = generate_turnaround_preview(root, "asset-character", run_now=False)
            ast.parse((root / prev["preview_script_path"]).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
