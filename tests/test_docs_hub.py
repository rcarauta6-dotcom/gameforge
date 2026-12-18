"""Testes unitários do Hub Vivo de Documentação e Retomada Instantânea (Feature 009)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameforge.context import build_context_manifest
from gameforge.docs_hub import (
    GAME_INDEX_REL_PATH,
    STORY_REL_PATH,
    append_story_note,
    build_resume_brief,
    create_hub_doc,
    get_discovery_questions,
    list_hub_docs,
    parse_doc_progress,
    sync_game_index,
    update_hub_doc,
)
from gameforge.errors import ArtifactAlreadyExistsError, InvalidPhaseError
from gameforge.state import init_project, load_state


class TestDocsHub(unittest.TestCase):
    def test_init_project_creates_game_index_and_story_automatically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = init_project(root, "cronicas-espaciais")

            index_file = root / GAME_INDEX_REL_PATH
            story_file = root / STORY_REL_PATH
            self.assertTrue(index_file.is_file())
            self.assertTrue(story_file.is_file())
            self.assertTrue((root / "docs" / "mechanics").is_dir())
            self.assertTrue((root / "docs" / "enemies").is_dir())
            self.assertTrue((root / "docs" / "world").is_dir())
            self.assertTrue((root / "docs" / "systems").is_dir())

            index_text = index_file.read_text(encoding="utf-8")
            self.assertLessEqual(len(index_text.splitlines()), 120)
            self.assertIn("cronicas-espaciais", index_text)
            self.assertIn("docs/story/historia.md", index_text)
            self.assertEqual(state.artifacts["game-index"], GAME_INDEX_REL_PATH)
            self.assertEqual(state.artifacts["story"], STORY_REL_PATH)

    def test_create_and_update_mechanic_enemy_world_docs_and_sync_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "shooter-tatico")

            # Cria mecânica de andar
            m_res = create_hub_doc(
                root,
                "mechanic",
                "andar",
                "Mecânica de Andar e Correr",
                summary="Movimento em 8 direções com aceleração suave.",
                set_active=True,
            )
            self.assertEqual(m_res["path"], "docs/mechanics/andar.md")
            self.assertGreaterEqual(len(m_res["discovery_questions"]), 4)
            self.assertTrue((root / m_res["path"]).is_file())

            # Recusa sobrescrever sem --overwrite
            with self.assertRaises(ArtifactAlreadyExistsError):
                create_hub_doc(root, "mechanic", "andar", "Outro Título")

            # Cria inimigo de tiro e cenário
            e_res = create_hub_doc(
                root,
                "enemy",
                "inimigo-tiro",
                "Inimigo Atirador",
                set_active=True,
            )
            w_res = create_hub_doc(root, "world", "base-lunar", "Cenário Base Lunar")
            self.assertEqual(e_res["path"], "docs/enemies/inimigo-tiro.md")
            self.assertEqual(w_res["path"], "docs/world/base-lunar.md")

            # Atualiza o que está certo, o que foi feito e o que falta no inimigo
            upd = update_hub_doc(
                root,
                "enemy",
                "inimigo-tiro",
                status="in_progress",
                approved_items=["Detecção de linha de visão funcionando"],
                done_items=["Prefab base criado", "Alinhar requisitos e comportamento desejado com o criador"],
                todo_items=["Adicionar recarga de munição", "Ajustar som do disparo"],
                note="Testado com o usuário: mira ficou ótima, falta cadência e recarga.",
                set_active=True,
            )
            self.assertEqual(upd["status"], "in_progress")
            self.assertEqual(upd["progress"]["approved_count"], 1)
            self.assertGreaterEqual(upd["progress"]["done_count"], 2)
            self.assertIn("Adicionar recarga de munição", upd["progress"]["todo_items"])

            # Verifica que o índice mestre contém todos os apontadores e permanece <= 120 linhas
            index_text = (root / GAME_INDEX_REL_PATH).read_text(encoding="utf-8")
            self.assertLessEqual(len(index_text.splitlines()), 120)
            self.assertIn("mechanics/andar.md", index_text)
            self.assertIn("enemies/inimigo-tiro.md", index_text)
            self.assertIn("world/base-lunar.md", index_text)
            self.assertIn("**[ATIVO]**", index_text)

            # list_hub_docs lê verdade física do disco
            enemies = list_hub_docs(root, category="enemy")
            self.assertEqual(len(enemies), 1)
            self.assertEqual(enemies[0]["approved_count"], 1)
            self.assertTrue(enemies[0]["is_active"])

    def test_story_note_updates_historia_and_game_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "mundo-antigo")

            res = append_story_note(
                root,
                "Decidimos que o herói carrega uma lanterna mágica para revelar caminhos.",
                summary="Aventura de exploração em ruínas subterrâneas com lanterna mágica.",
            )
            self.assertEqual(res["story_path"], STORY_REL_PATH)
            story_text = (root / STORY_REL_PATH).read_text(encoding="utf-8")
            self.assertIn("lanterna mágica", story_text)
            self.assertIn("ruínas subterrâneas", story_text)

            index_text = (root / GAME_INDEX_REL_PATH).read_text(encoding="utf-8")
            self.assertIn("ruínas subterrâneas", index_text)

    def test_resume_brief_and_context_manifest_support_instant_continuation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "rpg-reino")
            create_hub_doc(root, "mechanic", "andar", "Andar", set_active=True)
            update_hub_doc(
                root,
                "mechanic",
                "andar",
                status="in_progress",
                approved_items=["Movimento WASD responsivo"],
                done_items=["Script de movimento base"],
                todo_items=["Adicionar animação de corrida"],
            )

            brief = build_resume_brief(root)
            self.assertEqual(brief["index_path"], GAME_INDEX_REL_PATH)
            self.assertEqual(brief["recommended_read_order"], [GAME_INDEX_REL_PATH, "docs/mechanics/andar.md"])
            self.assertIsNotNone(brief["active_doc"])
            self.assertEqual(brief["active_doc"]["slug"], "andar")
            self.assertIn("Adicionar animação de corrida", brief["active_doc"]["todo_items"])

            ctx = build_context_manifest(root)
            self.assertEqual(ctx["game_index"]["status"], "OK")
            self.assertEqual(ctx["game_index"]["path"], GAME_INDEX_REL_PATH)
            self.assertEqual(ctx["active_doc"], "mechanic:andar")

    def test_sync_game_index_enforces_strict_line_limit_even_with_many_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "mega-projeto")
            for idx in range(1, 45):
                create_hub_doc(root, "mechanic", f"mecanica-{idx:02d}", f"Mecânica {idx}")

            sync = sync_game_index(root, max_lines=60)
            self.assertLessEqual(sync["lines"], 60)
            self.assertLessEqual(len((root / GAME_INDEX_REL_PATH).read_text(encoding="utf-8").splitlines()), 60)

    def test_discovery_questions_and_invalid_category_or_status(self) -> None:
        q = get_discovery_questions("enemy", title="Drone Atirador")
        self.assertEqual(q["category"], "enemy")
        self.assertGreaterEqual(len(q["questions"]), 4)

        with self.assertRaises(InvalidPhaseError):
            get_discovery_questions("desconhecida")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "teste-erros")
            create_hub_doc(root, "mechanic", "pulo", "Pulo")
            with self.assertRaises(InvalidPhaseError):
                update_hub_doc(root, "mechanic", "pulo", status="invalido")

        parsed = parse_doc_progress("## 3. O que Está Certo\n- [x] Pulo ok\n## 5. O que Ainda Falta Fazer\n- [ ] Pulo duplo\n")
        self.assertEqual(parsed["approved_count"], 1)
        self.assertEqual(parsed["todo_count"], 1)


if __name__ == "__main__":
    unittest.main()
