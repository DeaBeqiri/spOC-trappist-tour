"""Summarize feasible trajectories and write Pareto results."""

import json

from planet_data import PLANET_IDS
from search import DV_REFERENCE, TIME_REFERENCE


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


def write_submission(path, front):
    """Write up to 100 scoring Pareto routes in the official ESA format."""
    scoring = [candidate for fitness, candidate in front
               if fitness[0] < DV_REFERENCE and fitness[1] < TIME_REFERENCE]
    if not scoring:
        raise ValueError("No Pareto trajectory is inside both ESA scoring thresholds.")
    if len(scoring) > 100:
        # Keep both extremes and sample the front evenly by flight-time rank.
        scoring = [scoring[i * (len(scoring) - 1) // 99] for i in range(100)]
    submission = [{
        "decisionVector": scoring,
        "problem": "trappist-tour",
        "challenge": "spoc-trappist-tour",
    }]
    path.write_text(json.dumps(submission, indent=2) + "\n", encoding="utf-8")
    return len(scoring)
