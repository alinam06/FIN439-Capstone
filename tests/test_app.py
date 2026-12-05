"""Streamlit app-script checks. The scenario workflow uses a synthetic fixture."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.ai_review import prepare_evidence_packet
from src.integration import DEMO_POLICY, evaluate_overlay, historical_packet
from test_ai_review import scenario_fixture


APP = Path(__file__).resolve().parents[1] / "app.py"


class ApplicationTests(unittest.TestCase):
    @patch.dict("os.environ", {"GENAI_API_KEY": "", "GENAI_MODEL": ""})
    def test_offline_finance_and_invalid_trade(self):
        app = AppTest.from_file(str(APP)).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        text = " ".join(item.value for item in app.markdown)
        self.assertIn("Incremental structural stress loss budget", text)
        self.assertIn("Cleared weight 0.00%", text)
        self.assertIn("System approval is blocked", text)
        self.assertTrue(next(button for button in app.button if button.label == "Request Purdue research").disabled)
        app.number_input[0].set_value(60.0)
        next(button for button in app.button if button.label == "Evaluate hypothetical position").click().run()
        self.assertFalse(app.exception)
        self.assertIn("cannot fund", app.error[0].value)
        self.assertFalse(any("Cleared weight" in item.value for item in app.markdown))

    @patch.dict("os.environ", {"GENAI_API_KEY": "", "GENAI_MODEL": ""})
    def test_manual_review_approval_and_invalidation(self):
        app = AppTest.from_file(str(APP), default_timeout=10).run()
        packet = historical_packet()
        evidence = prepare_evidence_packet(packet, DEMO_POLICY, evaluate_overlay(packet, DEMO_POLICY))
        app.selectbox[0].set_value("propose_scenario").run()
        app.text_input[0].set_value("Synthetic Streamlit fixture")
        app.text_area[0].set_value(json.dumps(scenario_fixture(evidence)))
        app.checkbox[0].check()
        next(button for button in app.button if button.label == "Validate manual response").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["research_records"][0].disposition, "pending")
        self.assertFalse(any(button.label == "Approve and run this scenario" for button in app.button))
        app.selectbox[-1].set_value("accepted")
        app.text_area[-1].set_value("Synthetic assertion of an independent filing check.")
        app.checkbox[-1].check()
        next(button for button in app.button if button.label == "Record analyst review").click().run()
        self.assertFalse(app.exception)
        next(button for button in app.button if button.label == "Approve and run this scenario").click().run()
        self.assertFalse(app.exception)
        self.assertIn("approved_scenario", app.session_state)
        self.assertEqual(app.session_state["research_events"][-1]["event"], "scenario_executed")
        self.assertTrue(any("System approval is blocked" in item.value for item in app.markdown))
        app.number_input[0].set_value(4.0)
        next(button for button in app.button if button.label == "Evaluate hypothetical position").click().run()
        self.assertFalse(app.exception)
        self.assertNotIn("approved_scenario", app.session_state)
        self.assertTrue(any("prior case" in item.value for item in app.warning))
