"""Testes unitários do gerador de context-digest.md (T004)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameforge.checkpoints import save_checkpoint
from gameforge.context import build_context_manifest
from gameforge.digest import DEFAULT_MAX_LINES, build_context_digest
from gameforge.state import init_project, load_state


class TestDigest(unittest.TestCase):
    def test_digest_respects_120_line_ceiling_and_integrates_with_context_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "metroid-2d")

            (root / "docs" / "game" / "game-brief.md").write_text(
                "# Game Brief\n\n## 1. Visão e Conceito\nExplorar cavernas 2D em pixel art.\n\n"
                "## 3. Pilares do Jogo\n- Exploracao\n- Combate rapido\n- Segredos\n",
                encoding="utf-8",
            )
            huge_gdd = (
                "# GDD\n\n## 1. Loop Principal\nExplorar, desbloquear habilidades e abrir novas rotas.\n\n"
                "## 2. Mecânicas e Controles\n" + "\n".join(f"- Mecanica detalhada {i}" for i in range(1, 250)) + "\n"
            )
            (root / "docs" / "game" / "gdd.md").write_text(huge_gdd, encoding="utf-8")
            (root / "docs" / "features" / "backlog.md").write_text(
                "# Backlog\n\n## 2. Lista de Features\n" + "\n".join(f"- [ ] F-{i:02d}: Feature {i}" for i in range(1, 60)) + "\n",
                encoding="utf-8",
            )
            (root / "docs" / "features" / "pulo-duplo.md").write_text("# Pulo Duplo\nSpec.\n", encoding="utf-8")

            save_checkpoint(
                root,
                summary="Entrando na producao",
                phase="implementation",
                phase_status="in_progress",
                feature="pulo-duplo",
                selected_engine="godot4-2d",
                artifacts={
                    "game-brief": "docs/game/game-brief.md",
                    "gdd": "docs/game/gdd.md",
                    "backlog": "docs/features/backlog.md",
                },
            )

            result = build_context_digest(root)
            digest_path = root / result["path"]
            self.assertTrue(digest_path.is_file())
            self.assertLessEqual(result["lines"], DEFAULT_MAX_LINES)
            self.assertEqual(load_state(root).artifacts["context-digest"], "docs/game/context-digest.md")

            digest_text = digest_path.read_text(encoding="utf-8")
            self.assertIn("metroid-2d", digest_text)
            self.assertIn("godot4-2d", digest_text)

            # Integração direta com o Módulo 1: `gameforge context` deve preferir context-digest.md sobre gdd.md
            manifest = build_context_manifest(root)
            paths = [entry["path"] for entry in manifest["files"]]
            self.assertIn("docs/game/context-digest.md", paths)
            self.assertNotIn("docs/game/gdd.md", paths)
            self.assertLessEqual(manifest["total_files"], 4)


if __name__ == "__main__":
    unittest.main()
