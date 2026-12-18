"""Testes unitários do catálogo e inicialização dos 8 templates oficiais (T002)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameforge.errors import ArtifactAlreadyExistsError, TemplateNotFoundError
from gameforge.state import init_project, load_state
from gameforge.templates import init_template, list_templates


class TestTemplates(unittest.TestCase):
    def test_list_templates_returns_all_8_official_templates(self) -> None:
        items = list_templates()
        self.assertEqual(len(items), 8)
        types = {item["type"] for item in items}
        self.assertEqual(
            types,
            {
                "game-brief",
                "gdd",
                "prototype-report",
                "art-audio-plan",
                "backlog",
                "feature-spec",
                "qa-report",
                "release-checklist",
            },
        )
        for item in items:
            self.assertTrue(item["phase"])
            self.assertTrue(item["default_path"])
            self.assertTrue(item["description"])

    def test_init_template_creates_utf8_no_bom_and_registers_in_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "aventura-2d")

            result = init_template(root, "gdd")
            target = root / result["path"]
            self.assertTrue(target.is_file())
            raw = target.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
            self.assertNotIn(b"\r\n", raw)
            self.assertIn("aventura-2d", raw.decode("utf-8"))

            state = load_state(root)
            self.assertEqual(state.artifacts["gdd"], "docs/game/gdd.md")

    def test_init_template_refuses_overwrite_without_flag_and_allows_with_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "plataforma-2d")

            init_template(root, "game-brief")
            brief_path = root / "docs" / "game" / "game-brief.md"
            brief_path.write_text("# Conteúdo personalizado\n", encoding="utf-8")

            with self.assertRaises(ArtifactAlreadyExistsError):
                init_template(root, "game-brief", overwrite=False)
            self.assertEqual(brief_path.read_text(encoding="utf-8"), "# Conteúdo personalizado\n")

            init_template(root, "game-brief", overwrite=True)
            self.assertIn("Pilares do Jogo", brief_path.read_text(encoding="utf-8"))

    def test_init_feature_spec_requires_slug_and_registers_feature_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "rpg-2d")

            with self.assertRaises(TemplateNotFoundError):
                init_template(root, "feature-spec")

            res = init_template(root, "feature-spec", feature_slug="movimento-jogador")
            self.assertEqual(res["path"], "docs/features/movimento-jogador.md")
            self.assertTrue((root / res["path"]).is_file())
            self.assertEqual(load_state(root).artifacts["feature:movimento-jogador"], res["path"])

    def test_unknown_template_raises_template_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(TemplateNotFoundError):
                init_template(Path(tmp), "inexistente")


if __name__ == "__main__":
    unittest.main()
