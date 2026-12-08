"""Reproduce the seeded comparison and regenerate the ESA submission."""

import argparse
import csv
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from evaluator import load_evaluator
from memetic import memetic_search
from order_search import explore_orders
from planet_data import PLANET_IDS, read_planets
from refinement import refine_example
from results import hypervolume, pareto_front, scores, select_submission, verify_submission, write_submission
from search import search, seeded_genetic

ROOT = Path(__file__).resolve().parents[1]
METHODS = ("random", "genetic", "memetic", "refine")
SEEDS = range(42, 47)
ABLATIONS = {
    "no-example": {"use_example": False},
    "single-weight": {"weights": (1,)},
    "fixed-step": {"shrink": False},
}
MIN_SUBMISSION_HV = 1_101_741.23


def run_experiment(udp, budget, *, study=False, periods=None):
    """Record equally budgeted runs and pool each method's Pareto fronts."""
    if budget < 2:
        raise ValueError("Use at least two evaluations per method.")
    rows = []
    methods = list(METHODS)
    if study:
        methods.extend(("seeded-genetic", "order-screen", *ABLATIONS))
        if periods is not None:
            methods.append("order-synodic")
    pooled = {method: [] for method in methods}
    evidence = []
    for seed in SEEDS:
        for method in methods:
            started = perf_counter()
            if method == "refine":
                before, _, feasible, failures = refine_example(udp, budget - 1, seed)
                fitness, vector = before
                feasible.append((fitness, vector[:-7] + [int(i) for i in vector[-7:]]))
            elif method == "memetic" or method in ABLATIONS:
                feasible, failures = memetic_search(udp, budget, seed, **ABLATIONS.get(method, {}))
            elif method == "seeded-genetic":
                feasible, failures = seeded_genetic(udp, budget, seed)
            elif method in ("order-screen", "order-synodic"):
                timing = periods if method == "order-synodic" else None
                feasible, failures, trials = explore_orders(udp, budget, seed, timing)
                evidence.extend(order_evidence(seed, method, trials))
            else:
                feasible, failures = search(udp, budget, seed, method)
            elapsed = perf_counter() - started
            front = pareto_front(feasible)
            pooled[method].extend(front)
            rows.append((seed, method, len(feasible), sum(scores(f) for f, _ in feasible),
                         failures, hypervolume(front), elapsed))
    fronts = {method: pareto_front(points) for method, points in pooled.items()}
    return rows, fronts, evidence


def order_evidence(seed, method, trials):
    """Report separate objective extremes for each order and its call allocation."""
    for trial in trials:
        available = [fitness for fitness, _ in trial.feasible]
        lowest_dv = min(available, key=lambda f: (f[0], f[1]), default=(None, None))
        shortest = min(available, key=lambda f: (f[1], f[0]), default=(None, None))
        yield (seed, method, "".join(PLANET_IDS[i] for i in trial.order),
               trial.calls, len(available), sum(scores(f) for f in available),
               *lowest_dv[:2], *shortest[:2])


def write_order_evidence(path, evidence):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("seed", "method", "order", "evaluations", "feasible", "scoring",
                         "lowest_dv_m_s", "time_at_lowest_dv_days",
                         "dv_at_shortest_time_m_s", "shortest_time_days"))
        writer.writerows(evidence)


def submission_fronts(fronts):
    """Ablations explain the method and do not participate in submission selection."""
    return {name: front for name, front in fronts.items() if name not in ABLATIONS}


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


def build_submission(path, udp, fronts, minimum_hv=0):
    candidates = [entry for front in fronts.values() for entry in front]
    selected = select_submission(candidates)
    # Verify the candidate file before replacing any existing result.
    with TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / "submission.json"
        write_submission(temporary, selected)
        verified = verify_submission(temporary, udp)
        if not all(scores(fitness) for fitness, _ in verified):
            raise ValueError("A submitted trajectory is outside the scoring region.")
        if hypervolume(verified) < minimum_hv:
            raise ValueError(f"Hypervolume below {minimum_hv:,.2f}; existing submission preserved.")
        temporary.replace(path)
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
    close = sum(abs(left[0][0] - right[0][0]) <= 1
                and abs(left[0][1] - right[0][1]) <= 0.1
                for left, right in zip(verified, verified[1:]))
    print(f"Adjacent pairs within 1 m/s and 0.1 days: {close}")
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
    parser.add_argument("--study", action="store_true", help="Run order exploration and ablations")
    parser.add_argument("--dataset", type=Path, help="CSV for the optional synodic-period comparison")
    parser.add_argument("--order-report", type=Path, help="Write detailed order screening results to CSV")
    parser.add_argument("--evaluator", type=Path, default=ROOT / "data" / "esa_trappist_tour.py")
    parser.add_argument("--submission", type=Path, default=ROOT / "results" / "submission.json")
    parser.add_argument("--plot", type=Path, default=ROOT / "results" / "pareto-front.svg")
    args = parser.parse_args()
    udp = load_evaluator(args.evaluator)
    periods = read_planets(args.dataset) if args.study and args.dataset else None
    indexed = [periods[letter] for letter in PLANET_IDS] if periods is not None else None
    rows, fronts, evidence = run_experiment(udp, args.budget, study=args.study, periods=indexed)
    print_comparison(rows, fronts)
    published = ROOT / "results" / "submission.json"
    minimum = MIN_SUBMISSION_HV if args.submission.resolve() == published else 0
    verified = build_submission(args.submission, udp, submission_fronts(fronts), minimum)
    if evidence:
        write_order_evidence(args.order_report or args.submission.with_name("order-screening.csv"), evidence)
    save_plot(args.plot, submission_fronts(fronts), verified)


def save_plot(path, fronts, verified):
    import matplotlib as mpl
    import matplotlib.pyplot as plt

    with mpl.rc_context({"svg.hashsalt": "trappist-tour"}):
        figure = plot_fronts(fronts, verified)
        figure.savefig(path, metadata={"Date": None} if path.suffix == ".svg" else None)
        plt.close(figure)
    if path.suffix == ".svg":
        path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()) + "\n",
                        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
