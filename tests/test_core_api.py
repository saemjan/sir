import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "build" / "saem_cli"


@unittest.skipUnless(CLI.exists(), "build the core before running API tests")
class CoreApiTests(unittest.TestCase):
    def call_sequence(self, requests):
        process = subprocess.run(
            [str(CLI)],
            input="".join(json.dumps(request) + "\n" for request in requests),
            capture_output=True,
            text=True,
            check=True,
        )
        return [json.loads(line) for line in process.stdout.splitlines()]

    def test_qcos_methods_share_the_cli_registry_and_state(self):
        answers = self.call_sequence([
            {"id": 1, "method": "qcos.latch",
             "args": {"key": "base", "value": 7}},
            {"id": 2, "method": "qcos.exec", "args": {
                "cir": {"steps": [
                    {"op": "latch", "key": "a", "value": 2},
                    {"op": "latch", "key": "b", "value": 3},
                    {"op": "add", "a": "a", "b": "b", "dst": "sum"},
                ]},
            }},
            {"id": 3, "method": "qcos.read", "args": {"key": "sum"}},
            {"id": 4, "method": "qcos.cost", "args": {
                "cir": {"steps": [1, 2, 3]},
            }},
            {"id": 5, "method": "core.methods", "args": {}},
        ])

        self.assertTrue(all(answer["ok"] for answer in answers))
        self.assertEqual(answers[1]["result"]["value"], 5)
        self.assertEqual(answers[2]["result"]["value"], 5)
        self.assertEqual(answers[3]["result"]["work"], 3)
        self.assertIn("qcos.exec", answers[4]["result"])

    def test_failed_execution_does_not_commit_partial_working_state(self):
        answers = self.call_sequence([
            {"id": 1, "method": "qcos.exec", "args": {
                "cir": {"steps": [
                    {"op": "latch", "key": "temporary", "value": 1},
                    {"op": "unsupported"},
                ]},
            }},
            {"id": 2, "method": "qcos.read", "args": {"key": "temporary"}},
        ])

        self.assertFalse(answers[0]["ok"])
        self.assertTrue(answers[1]["ok"])
        self.assertFalse(answers[1]["result"]["found"])

    def test_claim_lifecycle_rejects_duplicate_and_unclaimed_completion(self):
        answers = self.call_sequence([
            {"id": 1, "method": "qcos.claim", "args": {"id": 41}},
            {"id": 2, "method": "qcos.claim", "args": {"id": 41}},
            {"id": 3, "method": "qcos.complete",
             "args": {"id": 41, "status": 0}},
            {"id": 4, "method": "qcos.complete",
             "args": {"id": 41, "status": 0}},
        ])

        self.assertTrue(answers[0]["ok"])
        self.assertFalse(answers[1]["ok"])
        self.assertTrue(answers[2]["ok"])
        self.assertFalse(answers[3]["ok"])


if __name__ == "__main__":
    unittest.main()
