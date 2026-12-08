"""Seeded random and genetic searches for the ESA TRAPPIST Tour UDP."""

import numpy as np

from evaluator import evaluate

DV_REFERENCE = 2500
TIME_REFERENCE = 4000
SAFE_STAR_DISTANCE = 834_840_000


def random_candidate(rng, lower, upper, planet_count):
    return rng.uniform(lower, upper), rng.permutation(planet_count)


def offspring(first, second, rng, lower, upper):
    first_values, first_order = first
    second_values, second_order = second
    weight = rng.random(len(lower))
    values = weight * first_values + (1 - weight) * second_values
    index = rng.integers(len(values))
    values[index] += rng.normal(0, 0.05) * (upper[index] - lower[index])
    values = np.clip(values, lower, upper)

    planet_count = len(first_order)
    cut = rng.integers(1, planet_count)
    prefix = first_order[:cut].tolist()
    order = np.array(prefix + [planet for planet in second_order if planet not in prefix])
    if rng.random() < 0.2:
        i, j = rng.choice(planet_count, size=2, replace=False)
        order[i], order[j] = order[j], order[i]
    return values, order


def constraint_key(fitness):
    """Rank feasible, infeasible and failed evaluations by constraint violation."""
    if fitness is None:
        return (2, float("inf"))
    _, _, equality, inequality = fitness
    violation = abs(equality) + max(0, inequality) / SAFE_STAR_DISTANCE
    return (int(violation > 0), violation)


def selection_key(fitness):
    objective = (fitness[0] / DV_REFERENCE + fitness[1] / TIME_REFERENCE
                 if fitness is not None else float("inf"))
    return (*constraint_key(fitness), objective)


def search(udp, budget, seed, method):
    """Evaluate exactly budget candidates and retain feasible decision vectors."""
    rng = np.random.default_rng(seed)
    planet_count = udp.get_nix()
    lower, upper = (np.asarray(bound[:-planet_count]) for bound in udp.get_bounds())
    population_size = min(20, budget)
    population = []
    feasible = []
    failures = 0

    def select_parent():
        indices = rng.choice(len(population), size=3, replace=False)
        return min((population[i] for i in indices), key=lambda entry: selection_key(entry[1]))[0]

    for index in range(budget):
        if method == "genetic" and index >= population_size:
            candidate = offspring(select_parent(), select_parent(), rng, lower, upper)
        else:
            candidate = random_candidate(rng, lower, upper, planet_count)

        fitness = evaluate(udp, candidate)
        if fitness is None:
            failures += 1
        elif fitness[2] == 0 and fitness[3] <= 0:
            values, order = candidate
            feasible.append((fitness, values.tolist() + order.tolist()))

        if method == "genetic":
            population.append((candidate, fitness))
            if len(population) > population_size:
                population.sort(key=lambda entry: selection_key(entry[1]))
                population.pop()

    return feasible, failures


def seeded_genetic(udp, budget, seed):
    """Use the baseline GA's tournaments and survival with a local, seeded population."""
    rng = np.random.default_rng(seed)
    count = udp.get_nix()
    lower, upper = (np.asarray(bound[:-count]) for bound in udp.get_bounds())
    span = upper - lower
    example = udp.example()
    center = np.clip((np.asarray(example[:-count]) - lower) / span, 0, 1)
    initial_order = np.asarray(example[-count:], dtype=int)
    size = min(20, budget)
    population, feasible = [], []
    failures = 0

    def parent():
        tournament = rng.choice(len(population), size=3, replace=False)
        return min((population[i] for i in tournament), key=lambda entry: selection_key(entry[1]))[0]

    for iteration in range(budget):
        if iteration < size:
            values = center.copy()
            order = initial_order.copy()
        else:
            left, order = parent()
            right, other_order = parent()
            weight = rng.random(len(left))
            values = weight * left + (1 - weight) * right
            cut = rng.integers(1, count)
            prefix = order[:cut].tolist()
            order = np.array(prefix + [i for i in other_order if i not in prefix])

        if iteration:
            index = rng.integers(len(values))
            values[index] = np.clip(values[index] + rng.normal(0, 0.004), 0, 1)
            if iteration >= size and rng.random() < 0.2:
                first, second = rng.choice(count, 2, replace=False)
                order[first], order[second] = order[second], order[first]

        physical = np.clip(lower + values * span, lower, upper)
        fitness = evaluate(udp, (physical, order))
        if fitness is None:
            failures += 1
        elif constraint_key(fitness) == (0, 0):
            feasible.append((fitness, physical.tolist() + order.tolist()))
        population.append(((values, order), fitness))
        if len(population) > size:
            population.sort(key=lambda entry: selection_key(entry[1]))
            population.pop()

    return feasible, failures
