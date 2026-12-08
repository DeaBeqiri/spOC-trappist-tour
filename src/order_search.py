"""Screen nearby visit orders and race promising fixed-order searches."""

from itertools import combinations

import numpy as np

from evaluator import evaluate
from search import constraint_key, selection_key


def synodic_durations(values, order, periods, lower, upper):
    """Start each transfer at the nearest positive multiple of its synodic period."""
    seeded = values.copy()
    for leg, (left, right) in enumerate(zip(order, order[1:])):
        frequency = abs(1 / periods[left] - 1 / periods[right])
        if frequency:
            synodic = 1 / frequency
            index = 6 + 4 * leg
            cycles = max(1, round(values[index] / synodic))
            seeded[index] = np.clip(cycles * synodic, lower[index], upper[index])
    return seeded


def nearby_orders(base):
    """Try all single transpositions in a deterministic order."""
    for left, right in combinations(range(len(base)), 2):
        order = base.copy()
        order[left], order[right] = order[right], order[left]
        yield order


class OrderTrial:
    """A fixed permutation with a mutable trajectory and its evaluation record."""

    def __init__(self, order, start, rng):
        self.order, self.best, self.rng = order, start, rng
        self.fitness = None
        self.calls = self.failures = 0
        self.feasible = []

    def run(self, udp, calls, lower, upper):
        span = upper - lower
        for _ in range(calls):
            candidate = self.best.copy()
            if self.calls:
                index = self.rng.integers(len(candidate))
                # Mix small adjustments with occasional broader coordinate moves.
                scale = 0.006 if self.calls % 7 else 0.04
                candidate[index] = np.clip(
                    candidate[index] + self.rng.normal(0, scale) * span[index],
                    lower[index], upper[index],
                )
            fitness = evaluate(udp, (candidate, self.order))
            self.calls += 1
            if fitness is None:
                self.failures += 1
            elif constraint_key(fitness) == (0, 0):
                self.feasible.append((fitness, candidate.tolist() + self.order.tolist()))
            if selection_key(fitness) < selection_key(self.fitness):
                self.best, self.fitness = candidate, fitness


def explore_orders(udp, budget, seed, periods=None):
    """Spend exactly budget calls over screening, shortlist and finalist rounds."""
    count = udp.get_nix()
    lower, upper = (np.asarray(bound[:-count]) for bound in udp.get_bounds())
    example = udp.example()
    values = np.asarray(example[:-count], dtype=float)
    base = np.asarray(example[-count:], dtype=int)
    orders = list(nearby_orders(base))
    trials = []
    # Pair random streams by order across the two initialization strategies.
    streams = np.random.SeedSequence(seed).spawn(len(orders))
    for order, stream in zip(orders, streams):
        start = synodic_durations(values, order, periods, lower, upper) if periods else values
        trials.append(OrderTrial(order, start, np.random.default_rng(stream)))

    active = trials
    for allocation, survivors in ((budget // 5, 7), (2 * budget // 5, 3),
                                  (budget - budget // 5 - 2 * budget // 5, 3)):
        equal, remainder = divmod(allocation, len(active))
        for index, trial in enumerate(active):
            trial.run(udp, equal + int(index < remainder), lower, upper)
        active = sorted(active, key=lambda trial: selection_key(trial.fitness))[:survivors]

    feasible = [entry for trial in trials for entry in trial.feasible]
    return feasible, sum(trial.failures for trial in trials), trials
