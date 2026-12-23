import json
import unittest
from pathlib import Path

from evaluator import evaluate_plant


class TestIndustrialTwinEval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parent.parent / "benchmarks" / "plants.json"
        cls.plants = {p["id"]: p for p in json.loads(path.read_text(encoding="utf-8"))}

    def test_clean_brew_line_passes(self):
        self.assertEqual(evaluate_plant(self.plants["brew-line-clean-01"]), [])

    def test_collision_head_and_telemetry_caught(self):
        rules = {v["rule"] for v in evaluate_plant(self.plants["brew-line-collision-and-head-02"])}
        self.assertIn("collision_clearance", rules)
        self.assertIn("gravity_elevation", rules)
        self.assertIn("telemetry_binding", rules)

    def test_mass_balance_and_phase_caught(self):
        rules = {v["rule"] for v in evaluate_plant(self.plants["forging-line-balance-phase-03"])}
        self.assertIn("mass_balance", rules)
        self.assertIn("phase_compatibility", rules)


if __name__ == "__main__":
    unittest.main()
