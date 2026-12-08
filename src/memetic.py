"""An evolutionary search with local improvement and several objective weights."""

import numpy as np

from evaluator import evaluate
from search import DV_REFERENCE, TIME_REFERENCE, constraint_key, random_candidate


def mutate(values, order, rng, step):
    """Mutate normalized variables and occasionally swap two planets."""
    child = values.copy()
    index = rng.integers(len(child))
    child[index] = np.clip(child[index] + rng.normal(0, step), 0, 1)
    if rng.random() < 0.03:
        order = order.copy()
        first, second = rng.choice(len(order), 2, replace=False)
        order[first], order[second] = order[second], order[first]
    return child, order


# Low weights emphasize delta-v. High weights favor shorter missions.
TIME_WEIGHTS = (0.05, 0.25, 1, 4, 12, 30, 60, 120)


def memetic_search(udp, budget, seed, *, use_example=True, weights=TIME_WEIGHTS, shrink=True):
    """Evolve several weighted incumbents and retain all feasible evaluations."""
    rng = np.random.default_rng(seed)
    count = udp.get_nix()
    lower, upper = (np.asarray(bound[:-count]) for bound in udp.get_bounds())
    span = upper - lower
    if use_example:
        example = udp.example()
        start = (np.clip((np.asarray(example[:-count]) - lower) / span, 0, 1),
                 np.asarray(example[-count:], dtype=int))
    else:
        start = random_candidate(rng, np.zeros_like(lower), np.ones_like(upper), count)
    population = [start] * len(weights)
    fitnesses = [None] * len(weights)
    stagnation = [0] * len(weights)
    feasible, failures = [], 0

    def rank(fitness, weight):
        objective = (fitness[0] / DV_REFERENCE + weight * fitness[1] / TIME_REFERENCE
                     if fitness is not None else float("inf"))
        return (*constraint_key(fitness), objective)

    for iteration in range(budget):
        slot = iteration % len(weights)
        parent, order = population[slot]
        if iteration == 0:
            child = parent
        elif iteration % 31 == 0:
            # Random restarts test a different part of the search space.
            child, order = random_candidate(rng, np.zeros_like(lower), np.ones_like(upper), count)
        else:
            # Exchange one coordinate between compatible trajectories. For the
            # rest of the evaluations, improve one incumbent in place.
            partner, partner_order = population[rng.integers(len(weights))]
            if rng.random() < 0.12 and np.array_equal(order, partner_order):
                index = rng.integers(len(parent))
                parent = parent.copy()
                parent[index] = partner[index]
            # Try finer steps after a prolonged period without improvement.
            scale = 0.004 / (1 + stagnation[slot] / 80) if shrink else 0.004
            child, order = mutate(parent, order, rng, scale)
        values = np.clip(lower + child * span, lower, upper)
        fitness = evaluate(udp, (values, order))
        if fitness is None:
            failures += 1
        elif constraint_key(fitness) == (0, 0):
            feasible.append((fitness, values.tolist() + order.tolist()))

        stagnation[slot] += 1
        # A useful offspring can improve multiple scalarizations.
        for index, objective_weight in enumerate(weights):
            if rank(fitness, objective_weight) < rank(fitnesses[index], objective_weight):
                population[index] = (child, order)
                fitnesses[index] = fitness
                stagnation[index] = 0
    return feasible, failures
