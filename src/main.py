"""Read planet data and plan feasible trajectories using the official ESA UDP."""

import argparse
import csv
import importlib.util
import json
import math
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
PLANET_IDS = tuple("bcdefgh")
PERIOD_COLUMN = "Orbital Period (days)"


def read_planets(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        required = {"Host Name", "Letter", PERIOD_COLUMN}
        if not required.issubset(rows.fieldnames or ()):
            raise ValueError("Expected the TRAPPIST-1 CSV with planet letters and orbital periods.")
        planets = {}
        for row in rows:
            if row["Host Name"] != "TRAPPIST-1":
                continue
            letter = row["Letter"]
            if letter not in PLANET_IDS or letter in planets:
                raise ValueError(f"Unexpected or duplicate planet ID: {letter}")
            period = float(row[PERIOD_COLUMN] or "nan")
            if not math.isfinite(period) or period <= 0:
                raise ValueError(f"Invalid orbital period for planet {letter}.")
            planets[letter] = period

    if set(planets) != set(PLANET_IDS):
        raise ValueError("The dataset must include all seven planets, b through h.")
    return planets


def load_evaluator(path):
    if not path.is_file():
        raise ValueError(f"Official evaluator missing: {path}. See the README setup instructions.")
    spec = importlib.util.spec_from_file_location("esa_trappist_tour", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Expected the official ESA evaluator as a Python file: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.udp


def print_route(fitness, candidate, planets):
    delta_v, days, equality, inequality = fitness
    order = [PLANET_IDS[int(index)] for index in candidate[-len(PLANET_IDS):]]
    print(f"Visit order: {' -> '.join(order)}")
    print("Planet orbital periods (days): " + ", ".join(
        f"{letter}: {planets[letter]:.2f}" for letter in order
    ))
    print(f"Delta-v: {delta_v:.2f} m/s | Flight time: {days:.2f} days")
    print(f"Feasible: {equality == 0 and inequality <= 0}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data" / "dataset.csv")
    parser.add_argument("--evaluator", type=Path, default=ROOT / "data" / "esa_trappist_tour.py")
    parser.add_argument("--budget", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--method", choices=("random", "genetic", "refine"), default="genetic")
    parser.add_argument("--example", action="store_true", help="Evaluate the official ESA example.")
    parser.add_argument("--output", type=Path, help="Save the Pareto front and decision vectors as JSON.")
    args = parser.parse_args()
    if args.budget < 1 or args.seed < 0:
        parser.error("Use a positive evaluation budget and a non-negative seed.")

    try:
        planets = read_planets(args.dataset)
        udp = load_evaluator(args.evaluator)
        if args.example:
            if args.output:
                parser.error("--output is available for search runs.")
            candidate = udp.example()
            print_route(udp.fitness(candidate), candidate, planets)
            return

        from search import DV_REFERENCE, TIME_REFERENCE, pareto_front, refine_example, search

        started = perf_counter()
        if args.method == "refine":
            before, after, feasible, failures = refine_example(udp, args.budget, args.seed)
            print("Before refinement (official ESA example)")
            print_route(*before, planets)
            print("\nAfter refinement")
            print_route(*after, planets)
            print("\nSearch summary (excludes the starting example evaluation)")
        else:
            feasible, failures = search(udp, args.budget, args.seed, args.method)
        elapsed = perf_counter() - started
        frontier_candidates = feasible
        if args.method == "refine":
            frontier_candidates = [entry for entry in feasible if entry[1] != before[1]]
        front = pareto_front(frontier_candidates)
        print(f"Method: {args.method} | Seed: {args.seed} | Evaluations: {args.budget}")
        print(f"Feasible: {len(feasible)} | Evaluation failures: {failures} | Pareto routes: {len(front)}")
        scoring = sum(f[0] < DV_REFERENCE and f[1] < TIME_REFERENCE for f, _ in feasible)
        print(f"Within both ESA scoring thresholds: {scoring}")
        print(f"Elapsed time: {elapsed:.3f} s")
        if front:
            for label, (fitness, candidate) in (
                ("Shortest feasible trajectory", front[0]),
                ("Lowest delta-v feasible trajectory", front[-1]),
            ):
                print(f"\n{label}")
                print_route(fitness, candidate, planets)
        else:
            print("No feasible trajectory found in this run.")

        if args.output:
            result = {
                "method": args.method,
                "seed": args.seed,
                "evaluations": args.budget,
                "pareto_front": [
                    {"delta_v_m_s": f[0], "flight_days": f[1], "decision_vector": candidate}
                    for f, candidate in front
                ],
            }
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, ImportError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
