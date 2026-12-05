"""Streamlit app-script checks. The scenario workflow uses a synthetic fixture."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.ai_review import ProviderError, prepare_evidence_packet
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
        self.assertTrue(any("Incremental structural stress loss budget" in item.value for item in app.warning))
        self.assertIn("Cleared weight 0.00%", text)
        self.assertIn("$43.52 or lower", text)
        self.assertIn("$100,000 budget", text)
        self.assertIn("System approval is blocked", text)
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        self.assertTrue(next(button for button in app.button if button.label == "Request Purdue research").disabled)
        app.radio(key="workspace_page").set_value("Portfolio Intelligence").run()
        next(widget for widget in app.number_input if widget.label.startswith("NFLX purchase")).set_value(60.0)
        next(button for button in app.button if button.label == "Evaluate hypothetical position").click().run()
        self.assertFalse(app.exception)
        self.assertIn("cannot fund", app.error[0].value)
        self.assertEqual(app.session_state["workspace_inputs"].policy.proposed_weight, .05)
        app.radio(key="workspace_page").set_value("Executive Overview").run()
        self.assertTrue(any("Cleared weight 0.00%" in item.value for item in app.markdown))

    @patch.dict("os.environ", {"GENAI_API_KEY": "", "GENAI_MODEL": ""})
    def test_manual_review_approval_and_invalidation(self):
        app = AppTest.from_file(str(APP), default_timeout=10).run()
        packet = historical_packet()
        evidence = prepare_evidence_packet(packet, DEMO_POLICY, evaluate_overlay(packet, DEMO_POLICY))
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        app.selectbox[0].set_value("propose_scenario").run()
        next(field for field in app.text_input if field.label == "Provider and actual model ID").set_value("Synthetic Streamlit fixture")
        app.text_area[0].set_value(json.dumps(scenario_fixture(evidence)))
        next(box for box in app.checkbox if "genuine AI output" in box.label).check()
        next(button for button in app.button if button.label == "Validate manual response").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["research_records"][0].disposition, "pending")
        self.assertFalse(any(button.label == "Approve and run this scenario" for button in app.button))
        app.selectbox[-1].set_value("accepted")
        app.text_area[-1].set_value("Synthetic assertion of an independent filing check.")
        next(box for box in app.checkbox if box.label.startswith("I independently checked")).check()
        next(button for button in app.button if button.label == "Record analyst review").click().run()
        self.assertFalse(app.exception)
        next(button for button in app.button if button.label == "Approve and run this scenario").click().run()
        self.assertFalse(app.exception)
        self.assertIn("approved_scenario", app.session_state)
        self.assertEqual(app.session_state["research_events"][-1]["event"], "scenario_executed")
        app.radio(key="workspace_page").set_value("Executive Overview").run()
        self.assertTrue(any("System approval is blocked" in item.value for item in app.markdown))
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        original_scenario = app.session_state["approved_scenario"]
        original_records = list(app.session_state["research_records"])
        with (patch.dict("os.environ", {"GENAI_API_KEY": "mock-key", "GENAI_MODEL": "mock-model"}),
              patch("src.review_view.request_challenge", side_effect=ProviderError("Mock request timed out."))):
            app.run()
            next(button for button in app.button if button.label == "Request Purdue research").click().run()
        self.assertFalse(app.exception)
        self.assertIn("timed out", app.error[0].value)
        self.assertEqual(app.session_state["approved_scenario"], original_scenario)
        self.assertEqual(app.session_state["research_records"], original_records)
        app.radio(key="workspace_page").set_value("Risk & Scenarios").run()
        self.assertTrue(any("Approved structural sensitivity" in item.value for item in app.markdown))
        app.radio(key="workspace_page").set_value("Portfolio Intelligence").run()
        next(widget for widget in app.number_input if widget.label.startswith("NFLX purchase")).set_value(4.0)
        next(button for button in app.button if button.label == "Evaluate hypothetical position").click().run()
        self.assertFalse(app.exception)
        self.assertNotIn("approved_scenario", app.session_state)
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        self.assertTrue(any("prior case" in item.value for item in app.warning))
