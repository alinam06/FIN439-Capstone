"""Phase 1 instrumentation checks using synthetic transport only."""

from collections import Counter
import unittest

from copilot_bench.run import load_prompts, run


class MockedBenchmarkTests(unittest.TestCase):
    def test_prompt_and_live_subset_counts(self):
        questions = load_prompts()
        self.assertEqual(len(questions), 40)
        self.assertEqual(len({item["id"] for item in questions}), 40)
        live = [item for item in questions if item.get("live")]
        self.assertEqual(len(live), 15)
        self.assertFalse(any(item.get("local_market") for item in live))
        conversations = Counter(item["conversation"] for item in questions if "conversation" in item)
        self.assertGreaterEqual(sum(count >= 2 for count in conversations.values()), 6)

    def test_app_uses_mock_transport_and_logs_binding_without_mutation(self):
        result = run([item for item in load_prompts() if item["id"] in ("02", "09", "12", "13")], live=False)
        fenced, timeout, preview, outside_bounds = result["prompts"]
        self.assertTrue(fenced["passed"])
        self.assertIn("```json", fenced["provider"][0]["raw_provider_response"])
        self.assertEqual(timeout["provider"][0]["transport_error"], "TimeoutError")
        self.assertEqual(preview["tool_calls"][0]["parameters"]["delta"], .5)
        self.assertEqual(len(preview["provider"]), 1)
        self.assertTrue(preview["passed"])
        self.assertTrue(outside_bounds["passed"])
        self.assertIn("outside the permitted bounds", outside_bounds["visible_status"])
        self.assertEqual(outside_bounds["tool_calls"], [])
        self.assertTrue(all(row["active_case_unchanged"] and not row["application_exception"]
                            for row in result["prompts"]))
