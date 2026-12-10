"""Unit tests for the bayes skill calibration calculator."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from calculate_rightness import (  # noqa: E402
    calculate_bayesian_rightness,
)


class CalculateRightnessTest(unittest.TestCase):
    def test_default_profile_close_to_app_and_well_calibrated(self) -> None:
        res = calculate_bayesian_rightness(
            confidence=80, expertise=2, emotion=2, contra_evidence=2
        )
        self.assertEqual(res.legacy_linear_probability, 59)
        self.assertEqual(res.real_probability, 58)
        self.assertLess(res.gap, -20)
        self.assertEqual(res.verdict_tier, "MODERATE")

    def test_empirical_calibration_benchmarks(self) -> None:
        # Lichtenstein & Fischhoff (1977) / BIT (2018): general public at 100% -> ~80-86%
        gen_100 = calculate_bayesian_rightness(
            confidence=100, expertise=2, emotion=1, contra_evidence=1
        )
        self.assertTrue(80 <= gen_100.real_probability <= 87)

        # Lab cognitive tests (low emotion, intermediate knowledge)
        lab_90 = calculate_bayesian_rightness(
            confidence=90, expertise=2, emotion=0, contra_evidence=1
        )
        lab_80 = calculate_bayesian_rightness(
            confidence=80, expertise=2, emotion=0, contra_evidence=1
        )
        self.assertTrue(72 <= lab_90.real_probability <= 78)
        self.assertTrue(62 <= lab_80.real_probability <= 68)

        # Calibrated experts (e.g., weather forecasters) at 100% -> ~95-97%
        exp_100 = calculate_bayesian_rightness(
            confidence=100, expertise=4, emotion=0, contra_evidence=4
        )
        self.assertTrue(94 <= exp_100.real_probability <= 98)

    def test_hearsay_high_emotion_scenario(self) -> None:
        res = calculate_bayesian_rightness(
            confidence=85, expertise=0, emotion=3, contra_evidence=0
        )
        self.assertLess(res.real_probability, 45)
        self.assertEqual(res.verdict_tier, "LOW")
        bias_map = {b.name: b.level for b in res.biases}
        self.assertEqual(bias_map["Confirmation Bias"], "HIGH")
        self.assertEqual(bias_map["Motivated Reasoning"], "HIGH")
        self.assertEqual(bias_map["Overconfidence"], "HIGH")
        self.assertEqual(bias_map["Dunning-Kruger Effect"], "HIGH")

    def test_motivated_reasoning_tracks_emotion_dynamically(self) -> None:
        low = calculate_bayesian_rightness(80, 2, 0, 2)
        mid = calculate_bayesian_rightness(80, 2, 2, 2)
        high = calculate_bayesian_rightness(80, 2, 4, 2)

        def get_mr(res):
            return next(b.level for b in res.biases if b.name == "Motivated Reasoning")

        self.assertEqual(get_mr(low), "LOW")
        self.assertEqual(get_mr(mid), "MEDIUM")
        self.assertEqual(get_mr(high), "HIGH")

    def test_low_confidence_not_absurdly_clamped(self) -> None:
        res = calculate_bayesian_rightness(
            confidence=30, expertise=2, emotion=2, contra_evidence=2
        )
        self.assertEqual(res.legacy_linear_probability, 9)
        self.assertTrue(25 <= res.real_probability <= 35)

    def test_monotonicity_above_50_percent(self) -> None:
        for c in range(50, 101, 5):
            for x in range(5):
                for e in range(5):
                    for v in range(5):
                        p = calculate_bayesian_rightness(c, x, e, v).real_probability_exact
                        if c < 100:
                            self.assertGreater(
                                calculate_bayesian_rightness(c + 5, x, e, v).real_probability_exact,
                                p,
                            )
                        if x < 4:
                            self.assertGreater(
                                calculate_bayesian_rightness(c, x + 1, e, v).real_probability_exact,
                                p,
                            )
                        if e < 4:
                            self.assertLess(
                                calculate_bayesian_rightness(c, x, e + 1, v).real_probability_exact,
                                p,
                            )
                        if v < 4:
                            self.assertGreater(
                                calculate_bayesian_rightness(c, x, e, v + 1).real_probability_exact,
                                p,
                            )

    def test_custom_prior_shifts_posterior(self) -> None:
        neutral = calculate_bayesian_rightness(80, 2, 2, 2, prior=50)
        rare = calculate_bayesian_rightness(80, 2, 2, 2, prior=10)
        common = calculate_bayesian_rightness(80, 2, 2, 2, prior=80)
        self.assertLess(rare.real_probability_exact, neutral.real_probability_exact)
        self.assertGreater(common.real_probability_exact, neutral.real_probability_exact)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            calculate_bayesian_rightness(5, 2, 2, 2)
        with self.assertRaises(ValueError):
            calculate_bayesian_rightness(80, 5, 2, 2)
        with self.assertRaises(ValueError):
            calculate_bayesian_rightness(80, 2, -1, 2)
        with self.assertRaises(ValueError):
            calculate_bayesian_rightness(80, 2, 2, 2, prior=100)

    def test_cli_json_and_markdown_outputs(self) -> None:
        script = SCRIPT_DIR / "calculate_rightness.py"
        proc_json = subprocess.run(
            [
                sys.executable,
                str(script),
                "--confidence",
                "80",
                "--expertise",
                "2",
                "--emotion",
                "2",
                "--contra-evidence",
                "2",
                "--claim",
                "Sample decision hypothesis",
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc_json.stdout)
        self.assertEqual(data["real_probability"], 58)
        self.assertEqual(data["claim"], "Sample decision hypothesis")

        proc_md = subprocess.run(
            [
                sys.executable,
                str(script),
                "--confidence",
                "85",
                "--expertise",
                "0",
                "--emotion",
                "3",
                "--contra-evidence",
                "0",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("Estimated real probability of being right", proc_md.stdout)
        self.assertIn("Motivated Reasoning", proc_md.stdout)


if __name__ == "__main__":
    unittest.main()
