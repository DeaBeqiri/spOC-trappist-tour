"""Read planet data and plan feasible trajectories using the official ESA UDP."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

from evaluator import load_evaluator
from memetic import memetic_search
from planet_data import PLANET_IDS, read_planets
from refinement import refine_example
from results import (
    hypervolume,
    pareto_front,
    print_route,
    scores,
    verify_submission,
    write_results,
    write_submission,
)
from search import search, seeded_genetic

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data" / "dataset.csv")
    parser.add_argument("--evaluator", type=Path, default=ROOT / "data" / "esa_trappist_tour.py")
    parser.add_argument("--budget", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--method", choices=("random", "genetic", "refine", "memetic", "seeded-genetic"), default="genetic")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--example", action="store_true", help="Evaluate the official ESA example.")
    mode.add_argument("--verify", type=Path, help="Check an ESA submission and calculate its hypervolume.")
    parser.add_argument("--output", type=Path, help="Save the Pareto front and decision vectors as JSON.")
    parser.add_argument("--submission", type=Path, help="Export scoring Pareto routes in ESA format.")
    args = parser.parse_args(argv)
    if args.budget < 1 or args.seed < 0:
        parser.error("Use a positive evaluation budget and a non-negative seed.")

    if (args.example or args.verify) and (args.output or args.submission):
        parser.error("--output and --submission are available for search runs.")

    try:
        udp = load_evaluator(args.evaluator)
        if args.verify:
            evaluated = verify_submission(args.verify, udp)
            front = pareto_front(evaluated)
            print(f"Feasible decision vectors: {len(evaluated)}")
            print(f"Within both ESA scoring thresholds: {sum(scores(f) for f, _ in evaluated)}")
            print(f"Nondominated objective pairs: {len(front)}")
            print(f"Hypervolume: {hypervolume(front):,.2f}")
            scoring_front = [entry for entry in front if scores(entry[0])]
            if scoring_front:
                for label, (fitness, vector) in (
                    ("Shortest scoring trajectory", scoring_front[0]),
                    ("Lowest delta-v scoring trajectory", scoring_front[-1]),
                ):
                    order = " -> ".join(PLANET_IDS[i] for i in vector[-len(PLANET_IDS):])
                    print(f"\n{label}")
                    print(f"Visit order: {order}")
                    print(f"Delta-v: {fitness[0]:,.2f} m/s | Flight time: {fitness[1]:,.2f} days")
            return

        planets = read_planets(args.dataset)
        if args.example:
            candidate = udp.example()
            print_route(udp.fitness(candidate), candidate, planets)
            return

        started = perf_counter()
        if args.method == "refine":
            before, after, feasible, failures = refine_example(udp, args.budget, args.seed)
            print("Before refinement (official ESA example)")
            print_route(*before, planets)
            print("\nAfter refinement")
            print_route(*after, planets)
            print("\nSearch summary (excludes the starting example evaluation)")
        elif args.method == "seeded-genetic":
            feasible, failures = seeded_genetic(udp, args.budget, args.seed)
        elif args.method == "memetic":
            feasible, failures = memetic_search(udp, args.budget, args.seed)
        else:
            feasible, failures = search(udp, args.budget, args.seed, args.method)
        elapsed = perf_counter() - started
        frontier_candidates = feasible
        if args.method == "refine":
            frontier_candidates = [entry for entry in feasible if entry[1] != before[1]]
        front = pareto_front(frontier_candidates)
        print(f"Method: {args.method} | Seed: {args.seed} | Evaluations: {args.budget}")
        print(f"Feasible: {len(feasible)} | Evaluation failures: {failures} | Pareto routes: {len(front)}")
        scoring = sum(scores(f) for f, _ in feasible)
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
            write_results(args.output, args.method, args.seed, args.budget, front)
        if args.submission:
            count = write_submission(args.submission, front)
            print(f"ESA submission file: {args.submission} ({count} trajectories)")
    except (OSError, ValueError, ImportError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    arguments = sys.argv[1:] or ["--verify", str(ROOT / "results" / "submission.json")]
    main(arguments)
