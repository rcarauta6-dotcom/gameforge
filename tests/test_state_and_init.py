"""Testes de inicialização, estado e recuperação de corrupção (T005)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gameforge.checkpoints import save_checkpoint
from gameforge.errors import (
    CorruptedStateError,
    ProjectAlreadyExistsError,
    ProjectNotFoundError,
)
from gameforge.state import (
    ProjectState,
    init_project,
    load_state,
    recommended_next_command,
    state_file_path,
)


class TestStateAndInit(unittest.TestCase):
    def test_init_project_creates_modular_structure_and_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = init_project(root, "aventura-2d")

            self.assertEqual(state.schema_version, "1.0")
            self.assertEqual(state.project_name, "aventura-2d")
            self.assertEqual(state.current_phase, "ideation")
            self.assertEqual(state.phase_status, "not_started")
            self.assertIsNone(state.active_feature)
            self.assertEqual(state.completed_phases, [])

            self.assertTrue(state_file_path(root).is_file())
            self.assertTrue((root / ".gameforge" / "checkpoints").is_dir())
            self.assertTrue((root / "docs" / "game").is_dir())
            self.assertTrue((root / "docs" / "features").is_dir())
            self.assertTrue((root / "docs" / "qa").is_dir())

            reloaded = load_state(root)
            self.assertEqual(reloaded.project_name, "aventura-2d")

    def test_init_project_refuses_overwrite_on_existing_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "jogo-original")
            original_bytes = state_file_path(root).read_bytes()

            with self.assertRaises(ProjectAlreadyExistsError):
                init_project(root, "jogo-novo")

            self.assertEqual(state_file_path(root).read_bytes(), original_bytes)

    def test_load_state_outside_project_raises_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ProjectNotFoundError):
                load_state(Path(tmp))

    def test_load_state_corrupted_json_detects_latest_valid_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "aventura-2d")
            cp = save_checkpoint(root, summary="Brief salvo")

            # Simula corrupção externa de state.json
            state_path = state_file_path(root)
            state_path.write_text("{corrompido!!!", encoding="utf-8")

            with self.assertRaises(CorruptedStateError) as ctx:
                load_state(root)

            self.assertEqual(ctx.exception.latest_valid_checkpoint, cp.checkpoint_id)
            self.assertIn(cp.checkpoint_id, ctx.exception.format_human())
            # Garante que o arquivo corrompido não foi sobrescrito silenciosamente
            self.assertEqual(state_path.read_text(encoding="utf-8"), "{corrompido!!!")

    def test_recommended_next_command_follows_phase_and_feature(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = init_project(root, "meu-jogo")
            self.assertEqual(recommended_next_command(state), "/start")

            state.current_phase = "design"
            self.assertEqual(recommended_next_command(state), "/design-gdd")

            state.current_phase = "implementation"
            state.active_feature = "movimento-jogador"
            self.assertEqual(recommended_next_command(state), "/implement-feature movimento-jogador")

            state.current_phase = "completed"
            self.assertIn("concluído", recommended_next_command(state).lower())


if __name__ == "__main__":
    unittest.main()
