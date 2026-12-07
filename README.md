# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures based on ESA's Space Optimisation Competition (SpOC) TRAPPIST Tour challenge.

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
```

The terminal shows the evaluation counts and the shortest and lowest-delta-v feasible trajectories found. The optional JSON output stores the Pareto front and each trajectory's 34 decision variables. Use `--help` to see inputs, including custom file paths. The planner runs independently of Kaggle after the CSV is downloaded.

## Experiments

The notebook checks the official example, implements random search and a genetic algorithm, and compares them at equal evaluation budgets. The larger experiment used seeds 42–46 and 1,000 evaluator calls per method per seed.

| Method | Feasible evaluations | Median search time per 1,000 evaluations | ESA hypervolume |
| --- | ---: | ---: | ---: |
| Random search | 275 / 5,000 (5.5%) | 0.390 s | 0 |
| Genetic algorithm | 2,699 / 5,000 (54.0%) | 0.475 s | 0 |

The genetic algorithm produced more feasible evaluations in every run. Neither method found a trajectory inside both ESA scoring thresholds. The notebook includes code to reproduce the feasible Pareto fronts and a time and space complexity analysis.

## References

- [ESA challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About)
- [Official ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py)
