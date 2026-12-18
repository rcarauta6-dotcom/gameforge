"""Testes unitários do catálogo de 21 agentes (2D e 3D) em 3 Tiers."""

from __future__ import annotations

import unittest

from gameforge.agents import (
    agents_for_phase,
    get_agent,
    list_agents,
    render_agent_markdown,
    render_agents_help,
)
from gameforge.errors import InvalidPhaseError


class TestAgentsRegistry(unittest.TestCase):
    def test_catalog_contains_21_agents_across_3_tiers(self) -> None:
        all_agents = list_agents()
        self.assertEqual(len(all_agents), 21)

        tier1 = list_agents(tier=1)
        tier2 = list_agents(tier=2)
        tier3 = list_agents(tier=3)
        self.assertEqual(len(tier1), 3)
        self.assertEqual(len(tier2), 7)
        self.assertEqual(len(tier3), 11)
        tier3_ids = {a["id"] for a in tier3}
        self.assertIn("3d-modeler", tier3_ids)
        self.assertIn("3d-rigger", tier3_ids)

        for agent in all_agents:
            self.assertTrue(agent["id"])
            self.assertTrue(agent["display_name"])
            self.assertTrue(agent["phases"])
            self.assertTrue(agent["summary_ptbr"])
            if agent["tier"] in (2, 3):
                self.assertIsNotNone(agent["reports_to"])
                self.assertIn(agent["escalation_director"], {"creative-director", "technical-director", "producer"})

    def test_agents_for_phase_ideation_returns_creative_director_and_game_designer(self) -> None:
        ideation_agents = agents_for_phase("ideation")
        ids = [a["id"] for a in ideation_agents]
        self.assertEqual(ids, ["creative-director", "game-designer"])

    def test_agents_for_invalid_phase_raises_error(self) -> None:
        with self.assertRaises(InvalidPhaseError):
            agents_for_phase("fase-inexistente")

    def test_rendered_agent_markdown_has_escalation_and_under_250_lines(self) -> None:
        for item in list_agents():
            agent = get_agent(item["id"])
            md = render_agent_markdown(agent)
            self.assertLessEqual(len(md.splitlines()), 250)
            if agent.tier in (2, 3):
                self.assertIn("Escalonamento", md)
                self.assertIn(agent.escalation_director, md)

    def test_render_agents_help_is_accessible_in_portuguese(self) -> None:
        help_text = render_agents_help()
        self.assertIn("Tier 1", help_text)
        self.assertIn("Tier 2", help_text)
        self.assertIn("Tier 3", help_text)
        self.assertIn("Creative Director", help_text)
        self.assertIn("QA Tester", help_text)


if __name__ == "__main__":
    unittest.main()
