"""Reproduce the seeded comparison and regenerate the ESA submission."""

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter

from evaluator import load_evaluator
from memetic import memetic_search
from refinement import refine_example
from results import hypervolume, pareto_front, scores, select_submission, verify_submission, write_submission
from search import search

ROOT = Path(__file__).resolve().parents[1]
METHODS = ("random", "genetic", "memetic", "refine")
SEEDS = range(42, 47)


def run_experiment(udp, budget):
    """Record equally budgeted runs and pool each method's Pareto fronts."""
    if budget < 2:
        raise ValueError("Use at least two evaluations per method.")
    rows = []
    pooled = {method: [] for method in METHODS}
    for seed in SEEDS:
        for method in METHODS:
            started = perf_counter()
            if method == "refine":
                before, _, feasible, failures = refine_example(udp, budget - 1, seed)
                fitness, vector = before
                feasible.append((fitness, vector[:-7] + [int(i) for i in vector[-7:]]))
            elif method == "memetic":
                feasible, failures = memetic_search(udp, budget, seed)
            else:
                feasible, failures = search(udp, budget, seed, method)
            elapsed = perf_counter() - started
            front = pareto_front(feasible)
            pooled[method].extend(front)
            rows.append((seed, method, len(feasible), sum(scores(f) for f, _ in feasible),
                         failures, hypervolume(front), elapsed))
    return rows, {method: pareto_front(points) for method, points in pooled.items()}


def print_comparison(rows, fronts):
    print("Seed  Method    Feasible  Scoring  Failed   Hypervolume  Seconds")
    for seed, method, feasible, scoring, failures, hv, elapsed in rows:
        print(f"{seed:4}  {method:8} {feasible:8} {scoring:8} {failures:7} {hv:13,.2f} {elapsed:8.2f}")
    for method, front in fronts.items():
        scoring = [f for f, _ in front if scores(f)]
        if scoring:
            print(f"{method}: pooled HV {hypervolume(front):,.2f}, "
                  f"lowest DV {min(f[0] for f in scoring):,.2f} m/s, "
                  f"scoring time range {scoring[0][1]:,.2f}–{scoring[-1][1]:,.2f} days")
        else:
            print(f"{method}: pooled HV 0; no scoring trajectories")


def build_submission(path, udp, fronts):
    candidates = [entry for front in fronts.values() for entry in front]
    selected = select_submission(candidates)
    write_submission(path, selected)
    verified = verify_submission(path, udp)
    if not all(scores(fitness) for fitness, _ in verified):
        raise ValueError("A submitted trajectory is outside the scoring region.")
    source = {}
    for method, front in fronts.items():
        for _, vector in front:
            source.setdefault(tuple(vector), method)

    fitnesses = [fitness for fitness, _ in verified]
    provenance = Counter(source[tuple(vector)] for _, vector in verified)
    print(f"Submission: {len(verified)} vectors, HV {hypervolume(verified):,.2f}")
    print(f"Lowest DV {min(f[0] for f in fitnesses):,.2f} m/s; "
          f"time range {min(f[1] for f in fitnesses):,.2f}–{max(f[1] for f in fitnesses):,.2f} days")
    print("Sources:", dict(provenance))
    print("Visit orders:", dict(Counter(tuple(vector[-7:]) for _, vector in verified)))
    return verified


def plot_fronts(fronts, submission):
    import matplotlib.pyplot as plt

    figure, (full, scoring) = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    for method, front in fronts.items():
        if not front:
            continue
        color = full.plot([f[1] for f, _ in front], [f[0] for f, _ in front],
                          ".-", label=method)[0].get_color()
        points = [f for f, _ in front if scores(f)]
        if points:
            scoring.plot([f[1] for f in points], [f[0] for f in points],
                         ".-", color=color, label=method)
    scoring.scatter([f[1] for f, _ in submission], [f[0] for f, _ in submission],
                    s=24, facecolors="none", edgecolors="black", label="Verified submission")
    full.set(title="Feasible Pareto fronts", yscale="log")
    scoring.set(title="ESA scoring region")
    for axis in (full, scoring):
        axis.set(xlabel="Mission time (days)", ylabel="Delta-v (m/s)")
        axis.grid(alpha=0.25)
        axis.legend()
    return figure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, default=1000, help="Evaluator calls per method and seed")
    parser.add_argument("--evaluator", type=Path, default=ROOT / "data" / "esa_trappist_tour.py")
    parser.add_argument("--submission", type=Path, default=ROOT / "results" / "submission.json")
    parser.add_argument("--plot", type=Path, default=ROOT / "results" / "pareto-front.svg")
    args = parser.parse_args()
    udp = load_evaluator(args.evaluator)
    rows, fronts = run_experiment(udp, args.budget)
    print_comparison(rows, fronts)
    verified = build_submission(args.submission, udp, fronts)
    figure = plot_fronts(fronts, verified)
    figure.savefig(args.plot, metadata={"Date": None} if args.plot.suffix == ".svg" else None)


if __name__ == "__main__":
    main()
