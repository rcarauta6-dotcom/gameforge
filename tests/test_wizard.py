"""Testes unitários do assistente interativo `gameforge wizard` (T001)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameforge.state import init_project, load_state
from gameforge.wizard import run_wizard


class ScriptedIO:
    def __init__(self, answers: list[str]) -> None:
        self._iter = iter(answers)
        self.lines: list[str] = []

    def ask(self, prompt: str = "") -> str:
        self.lines.append(prompt)
        try:
            return next(self._iter)
        except StopIteration as exc:
            raise EOFError from exc

    def say(self, text: str = "") -> None:
        self.lines.append(str(text))

    @property
    def transcript(self) -> str:
        return "\n".join(self.lines)


class TestWizard(unittest.TestCase):
    def test_onboarding_in_empty_folder_creates_project_and_installs_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            io = ScriptedIO(
                [
                    "aventura-pixel",  # nome do projeto
                    "1",               # Antigravity (.agents/skills)
                    "0",               # sair do menu principal
                ]
            )
            rc = run_wizard(root, input_fn=io.ask, output_fn=io.say)
            self.assertEqual(rc, 0)
            self.assertEqual(load_state(root).project_name, "aventura-pixel")
            self.assertTrue((root / ".agents" / "skills" / "gameforge" / "SKILL.md").is_file())

    def test_onboarding_cancel_with_empty_name_does_not_create_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            io = ScriptedIO([""])
            rc = run_wizard(root, input_fn=io.ask, output_fn=io.say)
            self.assertEqual(rc, 0)
            self.assertEqual(list(root.iterdir()), [])

    def test_wizard_navigates_docs_engine_scaffold_assets_features_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "jornada-wizard")

            io = ScriptedIO(
                [
                    "99",                   # opção inválida -> aviso amigável
                    "6", "1",               # tentar rodar jogo sem engine -> erro amigável sem quebrar
                    "1",                    # próximo passo e contexto mínimo
                    "2", "1", "1",          # Documentos -> criar template -> 1 (game-brief)
                    "2", "3",               # Documentos -> gerar context-digest
                    "3", "2", "2", "",      # Engine -> selecionar -> 2 (pygame), justificativa default
                    "3", "4",               # Engine -> gerar starter (scaffold)
                    "4", "1",               # Assets -> gerar pack paleta 1 (retro)
                    "5", "1", "pulo", "Pulo 2D",  # Features -> adicionar feature
                    "5", "2", "pulo",       # Features -> iniciar feature
                    "5", "3", "Pausa teste",  # Features -> pausar feature
                    "6", "2",               # Rodar testes do starter pygame!
                    "7", "1",               # Agentes -> ver guia dos 19 agentes
                    "0",                    # Sair
                ]
            )
            rc = run_wizard(root, input_fn=io.ask, output_fn=io.say)
            self.assertEqual(rc, 0, msg=io.transcript)
            self.assertIn("Opção inválida", io.transcript)
            self.assertIn("ERRO:", io.transcript)
            self.assertTrue((root / "docs" / "game" / "game-brief.md").is_file())
            self.assertTrue((root / "docs" / "game" / "context-digest.md").is_file())
            self.assertTrue((root / "docs" / "game" / "tech-stack.md").is_file())
            self.assertTrue((root / "main.py").is_file())
            self.assertTrue((root / "assets" / "assets-manifest.json").is_file())
            self.assertIn("Creative Director", io.transcript)

    def test_wizard_exits_cleanly_on_eof(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "eof-2d")
            io = ScriptedIO([])  # dispara EOF imediatamente no menu
            rc = run_wizard(root, input_fn=io.ask, output_fn=io.say)
            self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
