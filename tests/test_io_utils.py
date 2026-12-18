"""Testes unitários para utilitários de E/S atômica e segurança de caminhos (T004)."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gameforge.errors import GameForgeIOError, PathSecurityError
from gameforge.io_utils import atomic_write_json, atomic_write_text, safe_resolve_relative


class TestIOUtils(unittest.TestCase):
    def test_atomic_write_text_utf8_no_bom_lf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.md"
            atomic_write_text(target, "Olá GameForge\r\nLinha 2\n")
            raw = target.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(raw.decode("utf-8"), "Olá GameForge\nLinha 2\n")

    def test_atomic_write_json_creates_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sub" / "state.json"
            atomic_write_json(target, {"project_name": "Aventura 2D", "ok": True})
            content = target.read_text(encoding="utf-8")
            self.assertIn('"project_name": "Aventura 2D"', content)
            self.assertTrue(content.endswith("\n"))

    def test_atomic_write_cleans_temp_file_on_replace_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "state.json"
            atomic_write_text(target, "original\n")

            with mock.patch("os.replace", side_effect=PermissionError("acesso negado")):
                with self.assertRaises(GameForgeIOError) as ctx:
                    atomic_write_text(target, "novo\n")

            self.assertEqual(ctx.exception.exit_code, 2)
            self.assertEqual(target.read_text(encoding="utf-8"), "original\n")
            leftovers = [p for p in root.iterdir() if p.name != "state.json"]
            self.assertEqual(leftovers, [])

    def test_atomic_write_readonly_directory_raises_io_error(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("Root ignora permissão chmod somente-leitura")
        with tempfile.TemporaryDirectory() as tmp:
            locked = Path(tmp) / "locked"
            locked.mkdir()
            os.chmod(locked, stat.S_IRUSR | stat.S_IXUSR)
            try:
                with self.assertRaises(GameForgeIOError) as ctx:
                    atomic_write_text(locked / "state.json", "{}\n")
                self.assertEqual(ctx.exception.exit_code, 2)
            finally:
                os.chmod(locked, stat.S_IRWXU)

    def test_safe_resolve_relative_allows_internal_and_blocks_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resolved = safe_resolve_relative(root, "docs/game/gdd.md")
            self.assertEqual(resolved, (root / "docs" / "game" / "gdd.md").resolve())

            with self.assertRaises(PathSecurityError):
                safe_resolve_relative(root, "../fora.txt")

            with self.assertRaises(PathSecurityError):
                safe_resolve_relative(root, "/etc/passwd")


if __name__ == "__main__":
    unittest.main()
