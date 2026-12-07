"""Focused checks for chat-first research and automatic routing."""

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.review_view import infer_research_action

APP = Path(__file__).resolve().parents[1] / "app.py"


class SimplifiedResearchTests(unittest.TestCase):
    def test_route_is_clear_and_bounded(self):
        self.assertEqual(infer_research_action("Why is operating income different from cash flow?"), "challenge_assumptions")
        self.assertEqual(infer_research_action("Which evidence is missing?"), "missing_evidence")
        self.assertEqual(infer_research_action("What if revenue growth slows?"), "propose_scenario")
        self.assertEqual(infer_research_action("What if revenue growth slows?", scenario_allowed=False), "challenge_assumptions")

    @patch.dict("os.environ", {"GENAI_API_KEY": "", "GENAI_MODEL": ""})
    @patch("src.review_view.request_challenge")
    def test_chat_first_and_shortcut_prepares_manual_question_offline(self, request):
        app = AppTest.from_file(str(APP)).run()
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Research Copilot")
        self.assertEqual(len(app.chat_input), 1)
        self.assertFalse(any(item.label == "Research action" for item in app.selectbox))
        next(button for button in app.button if button.label == "Earnings quality").click().run()
        self.assertFalse(app.exception)
        self.assertIn("earnings quality", next(field.value for field in app.text_input
                      if field.label == "Question for manual research"))
        record = app.session_state["research_records"][0]
        self.assertEqual(record.route, "calculation_only")
        self.assertAlmostEqual(record.tool_trace["results"]["Reported operating margin (%)"], 29.4947, places=4)
        request.assert_not_called()
