"""Checks for candidate encoding, Pareto filtering, and published trajectories."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evaluator import load_evaluator
from results import hypervolume, pareto_front, verify_submission, write_submission
from search import offspring, random_candidate


class PlannerTests(unittest.TestCase):
    def test_generated_candidates_have_bounds_and_permutation(self):
        rng = np.random.default_rng(42)
        lower = np.zeros(27)
        upper = np.ones(27)
        parents = [random_candidate(rng, lower, upper, 7) for _ in range(2)]
        for values, order in [*parents, offspring(*parents, rng, lower, upper)]:
            self.assertEqual(len(values), 27)
            self.assertEqual(sorted(order.tolist()), list(range(7)))
            self.assertTrue(((lower <= values) & (values <= upper)).all())

    def test_pareto_removes_dominated_points_and_keeps_tradeoffs(self):
        candidates = [((1900, 3100, 0, -1), [1]), ((2000, 3100, 0, -1), [2]),
                      ((1800, 3200, 0, -1), [3]), ((2100, 3300, 0, -1), [4])]
        self.assertEqual(pareto_front(candidates), [candidates[0], candidates[2]])

    def test_submission_filters_and_caps_candidates(self):
        candidates = [((2501 - i, 3000 + i, 0, -1), [i]) for i in range(103)]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "submission.json"
            self.assertEqual(write_submission(output, candidates), 100)
            entry, = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(entry["problem"], "trappist-tour")
            self.assertEqual(entry["challenge"], "spoc-trappist-tour")
            self.assertEqual(entry["decisionVector"][0], [2])
            self.assertEqual(entry["decisionVector"][-1], [102])

    def test_published_trajectories_with_official_evaluator(self):
        evaluator = Path(os.environ.get("ESA_EVALUATOR", ROOT / "data" / "esa_trappist_tour.py"))
        if not evaluator.is_file():
            self.skipTest("Download the official evaluator to data/ or set ESA_EVALUATOR.")
        udp = load_evaluator(evaluator)
        lower, upper = udp.get_bounds()
        entry, = json.loads((ROOT / "results" / "submission.json").read_text(encoding="utf-8"))
        self.assertGreater(len(entry["decisionVector"]), 0)
        self.assertLessEqual(len(entry["decisionVector"]), 100)
        verified = verify_submission(ROOT / "results" / "submission.json", udp)
        self.assertEqual(len(verified), len(entry["decisionVector"]))
        self.assertEqual(len(pareto_front(verified)), len(verified))
        self.assertEqual(round(hypervolume(verified), 2), 723444.79)

        # Python booleans compare equal to 0 and 1 but cannot encode planet IDs.
        invalid = entry["decisionVector"][0].copy()
        invalid[-7] = bool(invalid[-7])
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "invalid.json"
            output.write_text(json.dumps([{**entry, "decisionVector": [invalid]}]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "integer IDs"):
                verify_submission(output, udp)

        for vector in entry["decisionVector"]:
            with self.subTest(vector=vector):
                self.assertEqual(len(vector), 34)
                self.assertTrue(all(type(index) is int for index in vector[-7:]))
                self.assertEqual(sorted(vector[-7:]), list(range(7)))
                self.assertTrue(all(lo <= x <= hi for lo, x, hi in zip(lower, vector, upper)))
                dv, days, equality, inequality = udp.fitness(vector)
                self.assertEqual(equality, 0)
                self.assertLessEqual(inequality, 0)
                self.assertLess(dv, 2500)
                self.assertLess(days, 4000)
