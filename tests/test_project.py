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
from memetic import memetic_search
from order_search import explore_orders, synodic_durations
from results import hypervolume, pareto_front, select_submission, verify_submission, write_submission
from search import constraint_key, offspring, random_candidate, seeded_genetic


class RecordingEvaluator:
    def __init__(self):
        self.vectors = []

    def get_nix(self):
        return 7

    def get_bounds(self):
        return [0] * 34, [1] * 27 + [6] * 7

    def example(self):
        return [0.5] * 27 + list(range(7))

    def fitness(self, vector):
        self.vectors.append(vector)
        return 1000 + sum(vector[:27]), 3200, 0, -1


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

    def test_hypervolume_against_rectangles(self):
        entries = [
            ((2300, 3300, 0, -1), [1]),
            ((2400, 3100, 0, -1), [2]),
            ((2450, 3500, 0, -1), [3]),
            ((2000, 4000, 0, -1), [4]),
        ]
        self.assertEqual(hypervolume(entries), 100 * 900 + 100 * 700)
        self.assertEqual(hypervolume([]), 0)

    def test_constraint_dominance(self):
        feasible = (3000, 3000, 0, -1)
        close = (100, 100, 0, 400)
        far = (100, 100, 0, 800)
        wrong_order = (100, 100, -1, 0)
        self.assertEqual(sorted([None, far, wrong_order, feasible, close], key=constraint_key),
                         [feasible, close, far, wrong_order, None])

    def test_memetic_search_preserves_encoding_and_budget(self):
        udp = RecordingEvaluator()
        feasible, failures = memetic_search(udp, 200, 42)
        self.assertEqual((len(feasible), failures, len(udp.vectors)), (200, 0, 200))
        for vector in udp.vectors:
            self.assertEqual(len(vector), 34)
            self.assertTrue(all(0 <= value <= 1 for value in vector[:27]))
            self.assertTrue(all(type(i) is int for i in vector[-7:]))
            self.assertEqual(sorted(vector[-7:]), list(range(7)))
        self.assertTrue(any(v[-7:] != list(range(7)) for v in udp.vectors))

    def test_seeded_genetic_preserves_bounds_permutations_and_budget(self):
        for budget in (1, 19, 200):
            with self.subTest(budget=budget):
                udp = RecordingEvaluator()
                feasible, failures = seeded_genetic(udp, budget, 42)
                self.assertEqual((len(feasible), failures, len(udp.vectors)), (budget, 0, budget))
                self.assertEqual(udp.vectors[0], udp.example())
                for vector in udp.vectors:
                    self.assertEqual(len(vector), 34)
                    self.assertTrue(all(0 <= value <= 1 for value in vector[:27]))
                    self.assertTrue(all(type(i) is int for i in vector[-7:]))
                    self.assertEqual(sorted(vector[-7:]), list(range(7)))

    def test_order_race_respects_budget_and_uses_valid_alternate_orders(self):
        for budget in (1, 103, 543):
            with self.subTest(budget=budget):
                udp = RecordingEvaluator()
                feasible, failures, trials = explore_orders(udp, budget, 42)
                self.assertEqual((len(feasible), failures, len(udp.vectors)), (budget, 0, budget))
                self.assertEqual(sum(trial.calls for trial in trials), budget)
                self.assertEqual(len({tuple(trial.order) for trial in trials}), 21)
                for vector in udp.vectors:
                    self.assertTrue(all(0 <= value <= 1 for value in vector[:27]))
                    self.assertTrue(all(type(i) is int for i in vector[-7:]))
                    self.assertEqual(sorted(vector[-7:]), list(range(7)))
                    self.assertNotEqual(vector[-7:], list(range(7)))

    def test_synodic_heuristic_is_bounded_and_changes_only_transfer_durations(self):
        values = np.full(27, 11.5)
        lower, upper = np.zeros(27), np.full(27, 15.0)
        periods = [2, 3, 4, 5, 6, 7, 8]
        order = np.arange(7)
        seeded = synodic_durations(values, order, periods, lower, upper)
        self.assertAlmostEqual(seeded[6], 12)
        self.assertAlmostEqual(seeded[10], 12)
        self.assertEqual(seeded[14], 15)
        self.assertTrue(np.all((lower <= seeded) & (seeded <= upper)))
        unchanged = [i for i in range(27) if i not in range(6, 27, 4)]
        np.testing.assert_array_equal(seeded[unchanged], values[unchanged])
        np.testing.assert_array_equal(values, np.full(27, 11.5))

    def test_hv_pruning_prefers_high_contribution_and_keeps_extremes(self):
        front = [
            ((2400, 3100, 0, -1), [0]),
            ((2399, 3101, 0, -1), [1]),
            ((2200, 3102, 0, -1), [2]),
            ((2100, 3500, 0, -1), [3]),
        ]
        selected = select_submission(front, limit=3)
        self.assertEqual(selected, [front[0], front[2], front[3]])
        self.assertGreater(hypervolume(selected), hypervolume([front[0], front[1], front[3]]))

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
