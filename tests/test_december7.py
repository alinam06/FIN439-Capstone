"""Known-answer and boundary tests for calculation-first Copilot."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.ai_review import ProviderError, system_review_ready
from src.financial_answers import complete_answer, financial_results, prepare_answer, workflow
from src.workspace import calculate_case

APP = Path(__file__).resolve().parents[1] / "app.py"


class FinancialAnswersTests(unittest.TestCase):
    def setUp(self):
        self.case = calculate_case()

    def test_workflows_calculate_material_answers(self):
        for question, kind, checks in (
            ("Why aren’t we investing in Netflix?", "decision", {
                "Reference stress loss (USD)": 300000, "Stress budget excess (USD)": 83613.40,
                "Approved investment (USD)": 0, "Price that would meet the valuation hurdle (USD/share)": 43.52,
            }),
            ("Analyze operating margin and operating cash flow", "company", {
                "Reported operating margin (%)": 29.49, "Operating cash flow margin (%)": 22.46,
                "PP&E capex (USD millions)": 688.22, "Debt carrying value (USD millions)": 14462.836,
            }),
            ("What is the downside of the proposed position?", "portfolio", {
                "Proposed stress loss (USD)": 483613.40, "Funding sale (USD)": 250500.50,
                "Proposed direct Netflix (%)": 5.0005,
            }),
        ):
            with self.subTest(kind=kind):
                self.assertEqual(workflow(question), kind)
                values, _ = financial_results(kind, self.case.evidence)
                for key, expected in checks.items():
                    self.assertAlmostEqual(values[key], expected, places=2)

    def test_provider_failure_and_bad_interpretation_keep_result(self):
        values, sources = financial_results("decision", self.case.evidence)
        row = prepare_answer(self.case.evidence, "Why not buy Netflix?", "decision", values, sources)
        with patch("src.financial_answers.call_purdue", side_effect=ProviderError("Provider unavailable")):
            failed = complete_answer(row)
        self.assertIn("Provider unavailable", failed.guard_result)
        self.assertEqual(failed.tool_trace["results"], values)
        for edits in ({"case_version": "prior"}, {"answer": "The margin was 55%."},
                      {"source_ids": ["UNKNOWN"]}, {"answer": "The committee authorized the trade."}):
            reply = {"case_version": self.case.version, "answer": "The proposal exceeds the risk budget.",
                     "source_ids": ["PORTFOLIO"], **edits}
            checked = complete_answer(row, raw=json.dumps(reply), model="mock")
            self.assertIsNone(checked.finding)
            self.assertEqual(checked.tool_trace["results"], values)
        self.assertFalse(system_review_ready([failed], self.case.version))

    @patch.dict("os.environ", {"GENAI_API_KEY": "test-key"})
    @patch("src.financial_answers.call_purdue")
    def test_market_requires_permission_and_january_turns_exclude_updated_market(self, provider):
        market = ({"VT/LQD annualized volatility (%)": 8.7},
                  {"ALPHA": {"period": "example period", "source": "https://www.alphavantage.co"}})
        with patch("src.workspace_views.market_research_context", return_value=market):
            app = AppTest.from_file(str(APP)).run()
            app.session_state["market_research_selection"] = (36, .0015)
            app.radio(key="workspace_page").set_value("AI Research Copilot").run()
            app.chat_input[0].set_value("Compare the historical returns").run()
            self.assertFalse(app.exception)
            provider.assert_not_called()
            market_record = app.session_state["research_records"][-1]
            self.assertEqual(market_record.tool_trace["workflow"], "market")
            self.assertNotIn("SEC-FY", market_record.prompt)
            provider.return_value = (json.dumps({"case_version": self.case.version, "source_ids": ["ALPHA"],
                                                  "answer": "These figures describe realized variation."}), "test-model")
            next(widget for widget in app.checkbox if widget.label.startswith("I have permission")).check().run()
            app.chat_input[0].set_value("Compare the historical risk").run()
            provider.assert_called_once()
            self.assertTrue(app.session_state["research_records"][-1].finding)
            next(button for button in app.button if button.label == "Return to January decision research").click().run()
            app.chat_input[0].set_value("Why aren’t we investing in Netflix?").run()
            self.assertNotIn("example period", provider.call_args.args[0])
