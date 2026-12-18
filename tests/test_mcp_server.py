"""Testes unitários dos servidores MCP (Unity e Unreal Engine 5.9) e configs (Feature 010)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from gameforge.errors import UnknownEngineProfileError
from gameforge.mcp_server import (
    GameForgeMcpServer,
    get_mcp_status,
    init_mcp_config,
    list_mcp_engines,
)
from gameforge.scaffolder import scaffold_project
from gameforge.state import init_project, load_state


class TestMcpServer(unittest.TestCase):
    def test_list_init_and_status_mcp_for_all_supported_engines(self) -> None:
        engines = list_mcp_engines()
        self.assertEqual({e["engine"] for e in engines}, {"unity", "unreal-5.9", "godot4-2d", "gamemaker", "blender"})

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "fps-arena")

            res_u = init_mcp_config(root, engine="unity", client="all")
            self.assertEqual(res_u["server_name"], "gameforge-unity")
            self.assertIn("PYTHONPATH", res_u["server_entry"]["env"])
            self.assertTrue((root / ".gameforge" / "mcp" / "mcp-config.json").is_file())
            self.assertTrue((root / ".mcp.json").is_file())
            self.assertTrue((root / ".gameforge" / "mcp" / "unity-bridge" / "inbox").is_dir())

            # Inicializar Unreal 5.9 e GameMaker mescla mantendo Unity no mesmo config
            res_ue = init_mcp_config(root, engine="unreal-5.9", client="all")
            self.assertEqual(res_ue["server_name"], "gameforge-unreal-5.9")
            res_gm = init_mcp_config(root, engine="gamemaker", client="all")
            self.assertEqual(res_gm["server_name"], "gameforge-gamemaker")

            status = get_mcp_status(root)
            self.assertTrue(status["config_exists"])
            self.assertTrue(status["root_mcp_exists"])
            self.assertEqual(
                set(status["configured_servers"]),
                {"gameforge-unity", "gameforge-unreal-5.9", "gameforge-gamemaker"},
            )
            self.assertTrue(status["bridges"]["unity"]["ready"])
            self.assertTrue(status["bridges"]["unreal-5.9"]["ready"])
            self.assertTrue(status["bridges"]["gamemaker"]["ready"])

            state = load_state(root)
            self.assertIn("unity", state.mcp_servers)
            self.assertIn("unreal-5.9", state.mcp_servers)
            self.assertIn("gamemaker", state.mcp_servers)

            with self.assertRaises(UnknownEngineProfileError):
                init_mcp_config(root, engine="desconhecida")

    def test_unity_mcp_server_jsonrpc_resources_tools_and_security(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "unity-rpg")
            scaffold_project(root, profile="unity")
            server = GameForgeMcpServer(root, engine="unity")

            # initialize
            init_resp = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            assert init_resp is not None
            self.assertEqual(init_resp["result"]["serverInfo"]["name"], "gameforge-unity-mcp")

            # notification não retorna resposta
            self.assertIsNone(server.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"}))

            # tools/list
            tools_resp = server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            assert tools_resp is not None
            tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
            self.assertIn("unity_inspect_project", tool_names)
            self.assertIn("unity_create_script", tool_names)
            self.assertIn("unity_queue_editor_command", tool_names)
            self.assertIn("gameforge_create_doc", tool_names)
            self.assertIn("gameforge_resume_session", tool_names)

            # unity_inspect_project
            insp = server.handle_request(
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "unity_inspect_project", "arguments": {}}}
            )
            assert insp is not None
            self.assertFalse(insp["result"]["isError"])
            insp_data = json.loads(insp["result"]["content"][0]["text"])
            self.assertTrue(insp_data["bridge_script_present"])

            # unity_create_script
            create_resp = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "unity_create_script",
                        "arguments": {
                            "class_name": "EnemyShooter",
                            "subfolder": "Enemies",
                            "base_class": "MonoBehaviour",
                            "summary": "Inimigo que atira projéteis",
                        },
                    },
                }
            )
            assert create_resp is not None
            self.assertFalse(create_resp["result"]["isError"])
            self.assertTrue((root / "Assets" / "Scripts" / "Enemies" / "EnemyShooter.cs").is_file())

            # Path traversal bloqueado com isError=True
            bad_resp = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "unity_create_script",
                        "arguments": {"class_name": "Evil", "subfolder": "../../../etc"},
                    },
                }
            )
            assert bad_resp is not None
            self.assertTrue(bad_resp["result"]["isError"])

            # unity_queue_editor_command
            q_resp = server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {
                        "name": "unity_queue_editor_command",
                        "arguments": {"action": "refresh_assets", "params": {}},
                    },
                }
            )
            assert q_resp is not None
            q_data = json.loads(q_resp["result"]["content"][0]["text"])
            self.assertTrue(q_data["queued"])
            self.assertTrue((root / q_data["inbox_path"]).is_file())

    def test_unreal_5_9_mcp_server_cpp_python_docs_and_stdio_loop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "arena-unreal")
            scaffold_project(root, profile="unreal-5.9")
            server = GameForgeMcpServer(root, engine="unreal-5.9")

            # Simula cliente MCP real enviando múltiplas linhas JSON-RPC 2.0 por stdio
            requests = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "unreal_inspect_project", "arguments": {}}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "unreal_create_cpp_class",
                        "arguments": {
                            "class_name": "EnemyTurret",
                            "base_class": "AActor",
                            "summary": "Torreta inimiga com disparo periódico",
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "unreal_create_editor_python_script",
                        "arguments": {"script_name": "setup_arena_lights", "summary": "Configura iluminação da arena"},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "gameforge_create_doc",
                        "arguments": {
                            "category": "enemy",
                            "slug": "enemy-turret",
                            "title": "Torreta Inimiga",
                            "active": True,
                        },
                    },
                },
                {"jsonrpc": "2.0", "id": 6, "method": "resources/list"},
                {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "gameforge://index"}},
                {
                    "jsonrpc": "2.0",
                    "id": 8,
                    "method": "tools/call",
                    "params": {"name": "unreal_queue_editor_command", "arguments": {"action": "list_assets"}},
                },
            ]

            in_buf = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
            out_buf = io.StringIO()
            rc = server.serve_stdio(input_stream=in_buf, output_stream=out_buf)
            self.assertEqual(rc, 0)

            responses = [json.loads(line) for line in out_buf.getvalue().splitlines() if line.strip()]
            # 8 respostas (notification não responde)
            self.assertEqual(len(responses), 8)
            by_id = {r["id"]: r["result"] for r in responses}

            self.assertEqual(by_id[1]["serverInfo"]["engine"], "unreal-5.9")
            insp = json.loads(by_id[2]["content"][0]["text"])
            self.assertTrue(insp["is_unreal_5_9"])
            self.assertEqual(insp["engine_association"], "5.9")

            cpp_res = json.loads(by_id[3]["content"][0]["text"])
            self.assertEqual(cpp_res["class_name"], "AEnemyTurret")
            self.assertTrue((root / cpp_res["header_path"]).is_file())
            self.assertTrue((root / cpp_res["source_path"]).is_file())
            self.assertIn("Unreal Engine 5.9", (root / cpp_res["header_path"]).read_text(encoding="utf-8"))

            py_res = json.loads(by_id[4]["content"][0]["text"])
            self.assertTrue((root / py_res["path"]).is_file())

            res_uris = {r["uri"] for r in by_id[6]["resources"]}
            self.assertIn("gameforge://index", res_uris)
            self.assertIn("gameforge://doc/enemy/enemy-turret", res_uris)

            index_text = by_id[7]["contents"][0]["text"]
            self.assertIn("enemy-turret", index_text)

            q_res = json.loads(by_id[8]["content"][0]["text"])
            self.assertTrue(q_res["queued"])
            self.assertTrue((root / q_res["inbox_path"]).is_file())

    def test_gamemaker_and_godot_mcp_servers_tools_and_yyp_registration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gm_root = Path(tmp) / "gm"
            gm_root.mkdir()
            init_project(gm_root, "dungeon-gm")
            scaffold_project(gm_root, profile="gamemaker")
            gm_server = GameForgeMcpServer(gm_root, engine="gamemaker")

            insp = gm_server.handle_request(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "gamemaker_inspect_project", "arguments": {}}}
            )
            assert insp is not None
            insp_data = json.loads(insp["result"]["content"][0]["text"])
            self.assertEqual(insp_data["yyp_path"], "DungeonGm.yyp")
            self.assertGreaterEqual(insp_data["resources_count"], 3)

            scr = gm_server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "gamemaker_create_script",
                        "arguments": {"script_name": "scr_damage", "summary": "Calcula dano", "body": "return 10;"},
                    },
                }
            )
            assert scr is not None
            self.assertFalse(scr["result"]["isError"])
            scr_data = json.loads(scr["result"]["content"][0]["text"])
            self.assertTrue(scr_data["registered_in_yyp"])
            self.assertTrue((gm_root / scr_data["gml_path"]).is_file())

            obj = gm_server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "gamemaker_create_object",
                        "arguments": {"object_name": "obj_slime", "summary": "Inimigo slime 2D"},
                    },
                }
            )
            assert obj is not None
            self.assertFalse(obj["result"]["isError"])
            obj_data = json.loads(obj["result"]["content"][0]["text"])
            self.assertTrue(obj_data["registered_in_yyp"])
            self.assertTrue((gm_root / obj_data["create_path"]).is_file())

            yyp_data = json.loads((gm_root / "DungeonGm.yyp").read_text(encoding="utf-8"))
            names = {r["id"]["name"] for r in yyp_data["resources"]}
            self.assertIn("scr_damage", names)
            self.assertIn("obj_slime", names)

            # Godot 4 MCP
            gd_root = Path(tmp) / "gd"
            gd_root.mkdir()
            init_project(gd_root, "forest-gd")
            scaffold_project(gd_root, profile="godot4-2d")
            gd_server = GameForgeMcpServer(gd_root, engine="godot4-2d")

            gd_insp = gd_server.handle_request(
                {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "godot_inspect_project", "arguments": {}}}
            )
            assert gd_insp is not None
            gd_data = json.loads(gd_insp["result"]["content"][0]["text"])
            self.assertTrue(gd_data["project_godot_present"])
            self.assertIn("scenes/Main.tscn", gd_data["scenes"])

            gd_scr = gd_server.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 11,
                    "method": "tools/call",
                    "params": {
                        "name": "godot_create_script",
                        "arguments": {"script_name": "enemy_patrol", "base_class": "CharacterBody2D"},
                    },
                }
            )
            assert gd_scr is not None
            self.assertFalse(gd_scr["result"]["isError"])
            self.assertTrue((gd_root / "scripts" / "enemy_patrol.gd").is_file())


if __name__ == "__main__":
    unittest.main()
