"""Testes de checkpoints, rotação (50 regulares + backups) e rollback (T006)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameforge.checkpoints import (
    MAX_REGULAR_CHECKPOINTS,
    list_checkpoints,
    rollback_to_checkpoint,
    save_checkpoint,
)
from gameforge.errors import CheckpointNotFoundError
from gameforge.state import init_project, load_state, state_file_path


class TestCheckpointsAndRollback(unittest.TestCase):
    def test_save_and_list_checkpoints_updates_state_and_advances_phase(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "plataforma-2d")

            cp1 = save_checkpoint(
                root,
                summary="Brief inicial concluído",
                phase="ideation",
                phase_status="completed",
                artifacts={"game-brief": "docs/game/game-brief.md"},
            )
            state = load_state(root)
            self.assertEqual(state.last_checkpoint_id, cp1.checkpoint_id)
            self.assertIn("ideation", state.completed_phases)
            self.assertEqual(state.current_phase, "design")
            self.assertEqual(state.artifacts["game-brief"], "docs/game/game-brief.md")

            listed = list_checkpoints(root)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0].checkpoint_id, cp1.checkpoint_id)
            self.assertEqual(listed[0].kind, "regular")

    def test_rollback_restores_previous_state_and_creates_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "rpg-2d")

            cp1 = save_checkpoint(root, summary="Checkpoint 1", phase="ideation", phase_status="in_progress")
            cp2 = save_checkpoint(root, summary="Checkpoint 2", phase="design", phase_status="in_progress")

            self.assertEqual(load_state(root).current_phase, "design")
            self.assertEqual(load_state(root).last_checkpoint_id, cp2.checkpoint_id)

            result = rollback_to_checkpoint(root, cp1.checkpoint_id)
            restored = load_state(root)
            self.assertEqual(restored.current_phase, "ideation")
            self.assertEqual(restored.last_checkpoint_id, cp1.checkpoint_id)
            self.assertIsNotNone(result["backup_checkpoint_id"])
            self.assertTrue(result["backup_checkpoint_id"].startswith("backup-"))

            all_cps = list_checkpoints(root)
            kinds = [c.kind for c in all_cps]
            self.assertIn("rollback_backup", kinds)

    def test_rollback_recovers_from_corrupted_state_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "puzzle-2d")
            cp1 = save_checkpoint(root, summary="Estado bom")

            state_file_path(root).write_text("{broken json", encoding="utf-8")
            result = rollback_to_checkpoint(root, cp1.checkpoint_id)

            self.assertIsNotNone(result["corrupted_backup_path"])
            self.assertTrue(Path(result["corrupted_backup_path"]).is_file())
            self.assertEqual(load_state(root).project_name, "puzzle-2d")

    def test_rollback_missing_checkpoint_raises_error_without_modifying_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "teste-2d")
            before = state_file_path(root).read_bytes()

            with self.assertRaises(CheckpointNotFoundError):
                rollback_to_checkpoint(root, "cp-inexistente")

            self.assertEqual(state_file_path(root).read_bytes(), before)

    def test_rotation_keeps_last_50_regular_and_preserves_all_rollback_backups(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "rotacao-2d")

            first_cp = save_checkpoint(root, summary="CP 1")
            second_cp = save_checkpoint(root, summary="CP 2")
            # Cria 2 backups de rollback antes de encher > 50 regulares
            rollback_to_checkpoint(root, first_cp.checkpoint_id)
            rollback_to_checkpoint(root, second_cp.checkpoint_id)

            for idx in range(3, MAX_REGULAR_CHECKPOINTS + 8):
                save_checkpoint(root, summary=f"CP {idx}")

            all_cps = list_checkpoints(root)
            regulars = [c for c in all_cps if c.kind == "regular"]
            backups = [c for c in all_cps if c.kind == "rollback_backup"]

            self.assertEqual(len(regulars), MAX_REGULAR_CHECKPOINTS)
            self.assertEqual(len(backups), 2)
            # O primeiro regular mais antigo deve ter sido rotacionado
            regular_ids = {c.checkpoint_id for c in regulars}
            self.assertNotIn(first_cp.checkpoint_id, regular_ids)


if __name__ == "__main__":
    unittest.main()
