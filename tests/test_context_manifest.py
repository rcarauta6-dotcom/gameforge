"""Testes do manifesto mínimo de contexto (T007)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameforge.checkpoints import save_checkpoint
from gameforge.context import build_context_manifest
from gameforge.state import init_project


class TestContextManifest(unittest.TestCase):
    def test_phase_5_manifest_limits_to_at_most_4_markdown_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "metroidvania-2d")

            (root / "docs" / "game" / "game-brief.md").write_text("# Brief\nVisão do jogo.\n", encoding="utf-8")
            (root / "docs" / "game" / "gdd.md").write_text("# GDD completo\n" + ("detalhe\n" * 200), encoding="utf-8")
            (root / "docs" / "game" / "context-digest.md").write_text("# Digest compacto\nResumo.\n", encoding="utf-8")
            (root / "docs" / "features" / "backlog.md").write_text("# Backlog\n- F-01..F-11\n", encoding="utf-8")

            # Cria 10 features concluídas + 1 feature ativa
            for i in range(1, 11):
                (root / "docs" / "features" / f"feature-{i:02d}.md").write_text(
                    f"# Feature {i}\nConcluída.\n", encoding="utf-8"
                )
            (root / "docs" / "features" / "movimento-jogador.md").write_text(
                "# Movimento do Jogador\nSpec ativa.\n", encoding="utf-8"
            )

            save_checkpoint(
                root,
                summary="Implementando movimento",
                phase="implementation",
                phase_status="in_progress",
                feature="movimento-jogador",
                artifacts={
                    "game-brief": "docs/game/game-brief.md",
                    "gdd": "docs/game/gdd.md",
                    "context-digest": "docs/game/context-digest.md",
                    "backlog": "docs/features/backlog.md",
                },
            )

            manifest = build_context_manifest(root)
            self.assertEqual(manifest["phase"], "implementation")
            self.assertEqual(manifest["active_feature"], "movimento-jogador")
            self.assertLessEqual(manifest["total_files"], 4)

            paths = [entry["path"] for entry in manifest["files"]]
            self.assertIn("docs/game/game-brief.md", paths)
            self.assertIn("docs/game/context-digest.md", paths)
            self.assertIn("docs/features/movimento-jogador.md", paths)
            self.assertNotIn("docs/features/feature-01.md", paths)
            self.assertNotIn("docs/features/feature-10.md", paths)
            self.assertGreater(manifest["total_chars"], 0)
            self.assertGreater(manifest["total_estimated_tokens"], 0)

    def test_missing_registered_artifact_is_reported_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "corrida-2d")
            (root / "docs" / "game" / "game-brief.md").write_text("# Brief\n", encoding="utf-8")
            gdd_path = root / "docs" / "game" / "gdd.md"
            gdd_path.write_text("# GDD\n", encoding="utf-8")

            save_checkpoint(
                root,
                summary="GDD gerado",
                phase="prototype",
                phase_status="in_progress",
                artifacts={
                    "game-brief": "docs/game/game-brief.md",
                    "gdd": "docs/game/gdd.md",
                },
            )
            # Remove manualmente o GDD do disco (EC-03)
            gdd_path.unlink()

            manifest = build_context_manifest(root)
            self.assertEqual(len(manifest["missing_files"]), 1)
            missing = manifest["missing_files"][0]
            self.assertEqual(missing["path"], "docs/game/gdd.md")
            self.assertEqual(missing["status"], "MISSING")
            self.assertEqual(missing["regenerate_command"], "/design-gdd")


if __name__ == "__main__":
    unittest.main()
