# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures based on ESA's Space Optimisation Competition (SpOC) TRAPPIST Tour challenge.

## Results at a glance

The official ESA evaluator verified seven nondominated trajectories from the seeded local refinement experiment. Each meets the reference thresholds of 2,500 m/s and 4,000 days.

| Metric | Verified result |
| --- | ---: |
| Lowest delta-v among scoring trajectories | 1,282.94 m/s in 3,468.94 days |
| Shortest scoring trajectory | 3,458.72 days at 2,414.77 m/s |
| Scoring trajectories in the exported Pareto front | 7 |
| Local hypervolume | 655,066.65 |
| Hypervolume of the official starting example alone | 64,155.00 |

![Pareto front of the verified TRAPPIST Tour trajectories](results/pareto-front.svg)

[Candidate trajectories in ESA JSON format](results/submission.json). Hypervolume was computed locally as the union of rectangles from the scoring trajectories to ESA's reference point. The results have no official leaderboard placement.

## Problem

The spacecraft must visit each of the seven TRAPPIST-1 planets exactly once. Each candidate trajectory contains 34 decision variables: 27 continuous parameters for the trajectory and seven integer planet IDs for the visit order.

The goal is to minimize total delta-v in metres per second and total flight time in days while satisfying the official trajectory constraints. Feasible solutions can be compared using Pareto dominance.

## Run the planner in Visual

Open this repository in Visual Studio or VS Code and use its terminal. Run the setup below from the repository root. On Windows, start in a terminal that has Conda available, such as the Miniforge Prompt.

```powershell
conda create -n trappist-tour -c conda-forge --override-channels python=3.13 pykep=2.6.4
New-Item -ItemType Directory -Force data
Invoke-WebRequest -Uri "https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py" -OutFile "data/esa_trappist_tour.py"
```

Download [NASA's TRAPPIST-1 dataset from Kaggle](https://www.kaggle.com/datasets/nasa/trappist1), extract `dataset.csv`, and put it in the `data` directory. The CSV supplies planet IDs and orbital periods for the route display. The ESA evaluator supplies the trajectory physics and constraints.

Test the official example, then run the planner:

```powershell
conda run -n trappist-tour python src/main.py --example
conda run -n trappist-tour python src/main.py --method genetic --budget 1000 --seed 42 --output pareto.json
conda run -n trappist-tour python src/main.py --method random --budget 1000 --seed 42
conda run -n trappist-tour python src/main.py --method refine --budget 5000 --seed 42 --output refined-pareto.json
```

The terminal shows the evaluation counts and the shortest and lowest-delta-v feasible trajectories found. The optional JSON output stores the Pareto front and each trajectory's 34 decision variables. Use `--help` to see inputs, including custom file paths. The planner runs independently of Kaggle after the CSV is downloaded.

## Experiments

The notebook checks the official example, implements random search and a genetic algorithm, and compares them at equal evaluation budgets. The larger experiment used seeds 42–46 and 1,000 evaluator calls per method per seed.

| Method | Feasible evaluations | Median search time per 1,000 evaluations | ESA hypervolume |
| --- | ---: | ---: | ---: |
| Random search | 275 / 5,000 (5.5%) | 0.390 s | 0 |
| Genetic algorithm | 2,699 / 5,000 (54.0%) | 0.475 s | 0 |

The genetic algorithm produced more feasible evaluations in every run. Neither method found a trajectory inside both ESA scoring thresholds. The notebook includes code to reproduce the feasible Pareto fronts and a time and space complexity analysis.

## Local refinement of the official example

The refinement mode starts from the ESA example, preserves its planet order, and makes small changes to individual continuous variables within their bounds. It accepts feasible improvements using the sum of delta-v and flight time normalized by the ESA reference values. The CLI displays the starting and final trajectories separately and exports the nondominated generated routes. This seeded experiment is separate from the random and genetic comparison.

In the Linux verification run with seed 42 and 5,000 mutations after the starting evaluation, the example improved from **2,378.99 m/s and 3,469.83 days** to **1,282.94 m/s and 3,468.94 days**. The final trajectory satisfied the official constraints and both scoring thresholds.

## Reproduce and verify the results

Run the refinement command above to generate `refined-pareto.json`. To reproduce the exported candidates, keep its points below both ESA scoring thresholds and place their `decision_vector` arrays in the ESA format shown in `results/submission.json`. All seven vectors were evaluated again with the official evaluator and checked for dimension, parameter bounds, a valid permutation, and both physical constraint results. The local refinement explores the continuous variables for one fixed planetary order. The random and genetic searches also explore different orders.

## Project files

- `src/main.py` reads the inputs, runs the requested search, and prints terminal results.
- `src/search.py` implements the search methods and Pareto filtering.
- `results/` contains the verified trajectory vectors and Pareto figure.
- `notebooks/` preserves earlier experiments and the complexity analysis.

## References

- [ESA challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About)
- [Official ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py)
