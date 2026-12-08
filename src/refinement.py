"""Bounded local search starting from the official ESA example."""

import numpy as np

from evaluator import evaluate
from search import selection_key


def refine_example(udp, budget, seed):
    """Improve the official example with bounded single-parameter mutations."""
    rng = np.random.default_rng(seed)
    planet_count = udp.get_nix()
    starting_vector = udp.example()
    example = np.asarray(starting_vector, dtype=float)
    values = example[:-planet_count].copy()
    order = example[-planet_count:].astype(int)
    lower, upper = (np.asarray(bound[:-planet_count]) for bound in udp.get_bounds())

    initial = evaluate(udp, (values, order))
    if initial is None or initial[2] != 0 or initial[3] > 0:
        raise ValueError("The official starting trajectory did not evaluate as feasible.")

    best_fitness = initial
    best_values = values
    feasible = []
    failures = 0
    for _ in range(budget):
        candidate = best_values.copy()
        index = rng.integers(len(candidate))
        step = rng.normal() * 0.002 * (upper[index] - lower[index])
        candidate[index] = np.clip(candidate[index] + step, lower[index], upper[index])

        fitness = evaluate(udp, (candidate, order))
        if fitness is None:
            failures += 1
        elif fitness[2] == 0 and fitness[3] <= 0:
            feasible.append((fitness, candidate.tolist() + order.tolist()))
            if selection_key(fitness) < selection_key(best_fitness):
                best_fitness, best_values = fitness, candidate

    before = (initial, starting_vector)
    after = (best_fitness, best_values.tolist() + order.tolist())
    return before, after, feasible, failures
