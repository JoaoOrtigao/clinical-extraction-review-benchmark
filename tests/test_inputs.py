import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class BenchmarkInputs(unittest.TestCase):
    def test_inputs(self):
        cases = [json.loads(s) for s in (ROOT / "input/synthetic_cases.jsonl").read_text().splitlines()]
        self.assertEqual(len(cases), 112)
        self.assertEqual(len({x["case_id"] for x in cases}), 112)
        models = json.loads((ROOT / "input/models.json").read_text())
        self.assertEqual(len(models), 4)
        for arm in ("minimal", "detailed"):
            prompt = (ROOT / f"prompts/first_prompt_{arm}.txt").read_text()
            self.assertEqual(prompt.count("<case JSON>"), 1)
            self.assertIn("not_documented", prompt)
        detailed = (ROOT / "prompts/first_prompt_detailed.txt").read_text()
        self.assertIn("ResourceType/id", detailed)
        self.assertIn("Cite the patient and encounter IDs used to calculate age.", detailed)
        self.assertIn("Cite the supporting Condition/id", detailed)
