"""Testes unitários do gerador, auditor e instalador transacional de Agent Skills (T003)."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gameforge.errors import GameForgeIOError, SkillInstallConflictError, UnknownTargetEngineError
from gameforge.skills_installer import (
    audit_skill_bundle,
    build_skill_bundle,
    install_skills,
    uninstall_skills,
)


class TestSkillsInstaller(unittest.TestCase):
    def test_bundle_passes_audit_with_11_root_skills_and_21_agents(self) -> None:
        bundle = build_skill_bundle()
        root_skills = [k for k in bundle if k.endswith("/SKILL.md")]
        agent_docs = [k for k in bundle if k.startswith("gameforge/agents/") and k.endswith(".md")]
        self.assertEqual(len(root_skills), 11)
        self.assertEqual(len(agent_docs), 21)
        self.assertIn("gameforge-docs-hub/SKILL.md", bundle)
        self.assertIn("gameforge-mcp-engines/SKILL.md", bundle)
        self.assertIn("gameforge-blender-assets/SKILL.md", bundle)
        self.assertIn("gameforge/agents/3d-modeler.md", bundle)
        self.assertIn("gameforge/agents/3d-rigger.md", bundle)
        self.assertIn("ART_BIBLE.md", bundle["gameforge-blender-assets/SKILL.md"])
        self.assertIn("gameforge blender qa", bundle["gameforge-blender-assets/SKILL.md"])

        audit = audit_skill_bundle()
        self.assertTrue(audit["passed"], msg=audit)
        self.assertEqual(audit["issues"], [])

    def test_install_antigravity_creates_manifest_and_detects_manual_edit_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = install_skills(root, target="antigravity")
            self.assertEqual(res["targets"], ["antigravity"])
            self.assertEqual(res["installed_count"], 32)
            self.assertTrue((root / ".agents" / "skills" / "gameforge" / "SKILL.md").is_file())
            self.assertTrue((root / ".agents" / "skills" / "gameforge-docs-hub" / "SKILL.md").is_file())
            self.assertTrue((root / ".agents" / "skills" / "gameforge-mcp-engines" / "SKILL.md").is_file())
            self.assertTrue((root / ".agents" / "skills" / "gameforge-blender-assets" / "SKILL.md").is_file())
            self.assertTrue((root / ".agents" / "skills" / "gameforge-start" / "SKILL.md").is_file())
            self.assertTrue((root / ".gameforge" / "skills-manifest.json").is_file())

            # Reinstalar sem edição manual é idempotente
            res2 = install_skills(root, target="antigravity")
            self.assertEqual(res2["installed_count"], 32)

            # Edita manualmente um skill -> sem --force deve bloquear (EC-01)
            edited = root / ".agents" / "skills" / "gameforge-start" / "SKILL.md"
            edited.write_text("# Edição manual do usuário\n", encoding="utf-8")

            with self.assertRaises(SkillInstallConflictError):
                install_skills(root, target="antigravity", force=False)
            self.assertEqual(edited.read_text(encoding="utf-8"), "# Edição manual do usuário\n")

            # Com --force sobrescreve normalmente
            install_skills(root, target="antigravity", force=True)
            self.assertIn("name: gameforge-start", edited.read_text(encoding="utf-8"))

    def test_uninstall_removes_only_gameforge_files_and_preserves_third_party_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reversa_skill = root / ".agents" / "skills" / "reversa" / "SKILL.md"
            reversa_skill.parent.mkdir(parents=True, exist_ok=True)
            reversa_skill.write_text("# Reversa skill preservado\n", encoding="utf-8")

            install_skills(root, target="antigravity")
            self.assertTrue((root / ".agents" / "skills" / "gameforge" / "SKILL.md").is_file())

            removed = uninstall_skills(root)
            self.assertEqual(removed["removed_count"], 32)
            self.assertFalse((root / ".agents" / "skills" / "gameforge" / "SKILL.md").exists())
            self.assertFalse((root / ".gameforge" / "skills-manifest.json").exists())
            # Skill de terceiro (Reversa) intacto
            self.assertTrue(reversa_skill.is_file())
            self.assertEqual(reversa_skill.read_text(encoding="utf-8"), "# Reversa skill preservado\n")

    def test_unknown_target_raises_error_before_creating_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(UnknownTargetEngineError):
                install_skills(root, target="engine-desconhecida")
            self.assertEqual(list(root.iterdir()), [])

    def test_io_failure_rolls_back_partial_installation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            call_count = 0
            real_write = __import__("gameforge.skills_installer", fromlist=["atomic_write_text"]).atomic_write_text

            def flaky_write(path: Path, content: str) -> None:
                nonlocal call_count
                call_count += 1
                if call_count == 5:
                    raise GameForgeIOError("Falha simulada de disco")
                real_write(path, content)

            with mock.patch("gameforge.skills_installer.atomic_write_text", side_effect=flaky_write):
                with self.assertRaises(GameForgeIOError) as ctx:
                    install_skills(root, target="antigravity")
                self.assertEqual(ctx.exception.exit_code, 2)

            # Nenhum arquivo parcial remanescente
            skills_root = root / ".agents" / "skills"
            leftover_files = list(skills_root.rglob("*.md")) if skills_root.exists() else []
            self.assertEqual(leftover_files, [])

    def test_readonly_custom_dest_returns_io_error_code_2(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("Root ignora permissão chmod somente-leitura")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            locked = root / "locked_skills"
            locked.mkdir()
            os.chmod(locked, stat.S_IRUSR | stat.S_IXUSR)
            try:
                with self.assertRaises(GameForgeIOError) as ctx:
                    install_skills(root, target="custom", dest=str(locked))
                self.assertEqual(ctx.exception.exit_code, 2)
            finally:
                os.chmod(locked, stat.S_IRWXU)


if __name__ == "__main__":
    unittest.main()
