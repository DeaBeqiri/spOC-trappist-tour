"""Summarize feasible trajectories and write Pareto results."""

import json
import math

import numpy as np

from evaluator import evaluate

from planet_data import PLANET_IDS
from search import DV_REFERENCE, TIME_REFERENCE

ESA_CHALLENGE = "spoc-trappist-tour"
ESA_PROBLEM = "trappist-tour"
MAX_SUBMISSION_VECTORS = 100


def print_route(fitness, candidate, planets):
    delta_v, days, equality, inequality = fitness
    order = [PLANET_IDS[int(index)] for index in candidate[-len(PLANET_IDS):]]
    print(f"Visit order: {' -> '.join(order)}")
    print("Planet orbital periods (days): " + ", ".join(
        f"{letter}: {planets[letter]:.2f}" for letter in order
    ))
    print(f"Delta-v: {delta_v:.2f} m/s | Flight time: {days:.2f} days")
    print(f"Feasible: {equality == 0 and inequality <= 0}")


def pareto_front(feasible):
    """Return distinct nondominated objective pairs with their trajectories."""
    ordered = sorted(feasible, key=lambda entry: (entry[0][1], entry[0][0]))
    front = []
    best_delta_v = float("inf")
    for entry in ordered:
        if entry[0][0] < best_delta_v:
            front.append(entry)
            best_delta_v = entry[0][0]
    return front


def scores(fitness):
    return fitness[0] < DV_REFERENCE and fitness[1] < TIME_REFERENCE


def hypervolume(front):
    """Compute the area dominated by the scoring Pareto front."""
    previous_delta_v = DV_REFERENCE
    areas = []
    for fitness, _ in pareto_front(front):
        if scores(fitness):
            delta_v, days = fitness[:2]
            areas.append((previous_delta_v - delta_v) * (TIME_REFERENCE - days))
            previous_delta_v = delta_v
    return math.fsum(areas)


def verify_submission(path, udp):
    """Validate and evaluate every decision vector from an ESA submission."""
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, list) or len(document) != 1 or not isinstance(document[0], dict):
        raise ValueError("Expected one TRAPPIST Tour entry in the submission array.")
    entry = document[0]
    if entry.get("challenge") != ESA_CHALLENGE or entry.get("problem") != ESA_PROBLEM:
        raise ValueError("Unexpected ESA challenge or problem ID.")
    vectors = entry.get("decisionVector")
    if not isinstance(vectors, list) or not 1 <= len(vectors) <= MAX_SUBMISSION_VECTORS:
        raise ValueError(f"Expected between 1 and {MAX_SUBMISSION_VECTORS} decision vectors.")

    lower, upper = udp.get_bounds()
    planet_count = udp.get_nix()
    evaluated = []
    for number, vector in enumerate(vectors, start=1):
        if not isinstance(vector, list) or len(vector) != len(lower):
            raise ValueError(f"Vector {number} must contain {len(lower)} parameters.")
        values, order = vector[:-planet_count], vector[-planet_count:]
        if any(type(value) not in (int, float) or not lo <= value <= hi
               for value, lo, hi in zip(values, lower, upper)):
            raise ValueError(f"Vector {number} contains an invalid continuous parameter.")
        if any(type(index) is not int for index in order) or sorted(order) != list(range(planet_count)):
            raise ValueError(f"Vector {number} must visit each planet exactly once using integer IDs.")
        fitness = evaluate(udp, (np.array(values, dtype=float), np.array(order, dtype=int)))
        if fitness is None:
            raise ValueError(f"Vector {number} failed evaluation.")
        if fitness[2] != 0 or fitness[3] > 0:
            raise ValueError(f"Vector {number} violates the trajectory constraints.")
        evaluated.append((fitness, vector))
    return evaluated


def write_results(path, method, seed, budget, front):
    result = {
        "method": method,
        "seed": seed,
        "evaluations": budget,
        "pareto_front": [
            {"delta_v_m_s": f[0], "flight_days": f[1], "decision_vector": candidate}
            for f, candidate in front
        ],
    }
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def select_submission(candidates, limit=MAX_SUBMISSION_VECTORS):
    """Greedily remove the least HV contribution while preserving both extremes."""
    front = pareto_front(entry for entry in candidates if scores(entry[0]))
    if limit < 2:
        raise ValueError("The submission limit must allow both Pareto extremes.")
    while len(front) > limit:
        def contribution(i):
            dv, days = front[i][0][:2]
            return (front[i - 1][0][0] - dv) * (front[i + 1][0][1] - days)

        del front[min(range(1, len(front) - 1), key=contribution)]
    return front


def write_submission(path, front):
    """Write up to 100 scoring Pareto routes in the official ESA format."""
    scoring = [candidate for _, candidate in select_submission(front)]
    if not scoring:
        raise ValueError("No Pareto trajectory is inside both ESA scoring thresholds.")
    submission = [{
        "decisionVector": scoring,
        "problem": ESA_PROBLEM,
        "challenge": ESA_CHALLENGE,
    }]
    path.write_text(json.dumps(submission, indent=2) + "\n", encoding="utf-8")
    return len(scoring)
