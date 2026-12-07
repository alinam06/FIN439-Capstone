"""Provider selection and fair benchmark inputs without live requests."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.ai_review import available_models, call_purdue
from src.workspace import calculate_case
from tools.benchmark_purdue import benchmark_cases

APP = Path(__file__).resolve().parents[1] / "app.py"


class ModelSelectionTests(unittest.TestCase):
    @patch.dict("os.environ", {"GENAI_API_KEY": "fixture-secret", "GENAI_MODEL": "configured"})
    @patch("src.ai_review._request")
    def test_catalog_and_served_model(self, request):
        request.return_value = {"data": [{"id": "model-a"}, {"id": "model-a"},
                                         {"id": "fixture-secret"}, {"id": None}, {}]}
        self.assertEqual(available_models(), ("model-a",))
        request.return_value = {"model": "served-a", "choices": [{"message": {"content": "answer"}}]}
        self.assertEqual(call_purdue("prompt", selected_model="model-a"), ("answer", "served-a"))
        self.assertEqual(request.call_args.args[1]["model"], "model-a")
        request.return_value.pop("model")
        self.assertIn("provider did not report", call_purdue("prompt")[1])

    @patch.dict("os.environ", {"GENAI_API_KEY": "fixture-secret"})
    @patch("src.review_view.available_models", return_value=("model-a", "model-b"))
    @patch("src.financial_answers.call_purdue")
    def test_selector_sends_authenticated_choice_and_records_served_model(self, complete, _list):
        case = calculate_case()
        complete.return_value = (json.dumps({"case_version": case.version, "source_ids": ["SEC-FY"],
                                             "answer": "Revenue and cash generation describe different measures."}), "served-b")
        app = AppTest.from_file(str(APP)).run()
        app.radio(key="workspace_page").set_value("AI Research Copilot").run()
        self.assertFalse(any(item.label == "Purdue model" for item in app.selectbox))
        next(item for item in app.button if item.label.startswith("Check Purdue connection")).click().run()
        app.selectbox(key="copilot_model").set_value("model-b").run()
        app.chat_input[0].set_value("Explain operating cash flow").run()
        self.assertFalse(app.exception)
        self.assertEqual(complete.call_args.kwargs, {"selected_model": "model-b"})
        self.assertEqual(app.session_state["research_records"][-1].model, "served-b")

    def test_benchmark_has_fixed_inputs_and_no_market_research(self):
        case = calculate_case()
        first, second = list(benchmark_cases(case)), list(benchmark_cases(case))
        self.assertEqual(len(first), 5)
        self.assertEqual([item[3] for item in first], [item[3] for item in second])
        self.assertIn("previous_validated_answer", first[3][3])
        self.assertNotIn("provider", first[3][3].split('"previous_validated_answer": ')[1].split('",')[0])
        self.assertNotIn('"ALPHA":', " ".join(item[3] for item in first))
