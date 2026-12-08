# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures based on ESA's Space Optimisation Competition (SpOC) TRAPPIST Tour challenge.

## Results at a glance

The official ESA evaluator verified 76 nondominated trajectories from the seeded local refinement experiment. Each meets the reference thresholds of 2,500 m/s and 4,000 days.

| Metric | Verified result |
| --- | ---: |
| Lowest delta-v among scoring trajectories | 1,154.97 m/s in 3,468.74 days |
| Shortest scoring trajectory | 3,458.72 days at 2,414.77 m/s |
| Scoring trajectories in the exported Pareto front | 76 |
| Local hypervolume | 723,444.79 |
| Local hypervolume after the first 5,000 mutations | 655,066.65 |
| Hypervolume of the official starting example alone | 64,155.00 |

![Pareto front of the verified TRAPPIST Tour trajectories](results/pareto-front.svg)

[Candidate trajectories in ESA JSON format](results/submission.json). Hypervolume was computed locally as the union of rectangles from the scoring trajectories to ESA's reference point. The results have no official leaderboard placement.

## Problem

The spacecraft must visit each of the seven TRAPPIST-1 planets exactly once. Each candidate trajectory contains 34 decision variables: 27 continuous parameters for the trajectory and seven integer planet IDs for the visit order.

The goal is to minimize total delta-v in metres per second and total flight time in days while satisfying the official trajectory constraints. The spacecraft starts on a sphere of radius 10 AU. The official model allows a gravity-assisted flyby at each interplanetary departure and at most one deep-space impulse per planet-to-planet leg.

| Decision-vector section | Parameters | Bounds |
| --- | --- | --- |
| Entry leg | `[u, v, T0]` | `u` in [0, 1], `v` in [0.25, 0.75], `T0` in [5, 2000] days |
| Six planet-to-planet legs | `[beta, rp/rP, eta, T]` per leg | `beta` in [0, 2π], `rp/rP` in [1.1, 100], `eta` in [0.001, 0.999], `T` in [5, 2000] days |
| Visit order | `[s0, s1, s2, s3, s4, s5, s6]` | A permutation of the integer IDs 0–6, corresponding to planets b–h |

`u` and `v` set the entry direction, `beta` and `rp/rP` set the flyby geometry, and `eta` marks the fraction of the leg before the deep-space maneuver. Each transfer block follows the order encoded in the last seven variables. The evaluator enforces a minimum distance of 834,840 km from TRAPPIST-1 throughout the flight.

## Run the planner locally

Open the repository folder in Visual Studio or VS Code. On Windows, use the Miniforge Prompt for the commands below. Start from the repository root.

```bat
conda env create -f environment.yml
mkdir data
curl.exe -fL "https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py" -o "data/esa_trappist_tour.py"
```

On Linux, run the same Conda command, then use `mkdir -p data` and `curl -fL` with the same download URL and output path.

Download [NASA's TRAPPIST-1 dataset from Kaggle](https://www.kaggle.com/datasets/nasa/trappist1), extract `dataset.csv`, and put it in the `data` directory. The CSV supplies planet IDs and orbital periods for the route display. The ESA evaluator supplies the trajectory physics and constraints.

Test the official example, then run the planner:

```powershell
conda run -n trappist-tour python src/main.py --example
conda run -n trappist-tour python src/main.py --method genetic --budget 1000 --seed 42 --output pareto.json
conda run -n trappist-tour python src/main.py --method random --budget 1000 --seed 42
conda run -n trappist-tour python src/main.py --method refine --budget 50000 --seed 42 --output refined-pareto.json --submission submission.json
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

In the Linux verification run with seed 42 and 50,000 mutations after the starting evaluation, the example improved from **2,378.99 m/s and 3,469.83 days** to **1,154.97 m/s and 3,468.74 days**. The final trajectory satisfied the official constraints and both scoring thresholds.

## Reproduce and verify the results

Check the published ESA-format JSON using the official evaluator. This command works without the Kaggle CSV.

```sh
conda run -n trappist-tour python src/main.py --verify results/submission.json
```

Verification checks the challenge and problem IDs, the 100-vector limit, vector lengths and bounds, planet permutations, and both trajectory constraints. It then reports Pareto dominance and computes hypervolume against ESA's reference point of 2,500 m/s and 4,000 days. Trajectories must be strictly below both reference values to contribute positive area.

The refinement command generates an analysis JSON and an ESA-format `submission.json`. The `--submission` option exports up to 100 nondominated candidates that meet both scoring thresholds. Run the automated checks with the evaluator installed.

```bat
conda run -n trappist-tour python -m unittest discover -s tests -v
```

The tests cover bounded candidate generation, permutation preservation, Pareto filtering, the submission limit, and re-evaluation of all published vectors. The official-evaluator test reports a skip if the downloaded evaluator is missing.

## Project files

| File | Responsibility |
| --- | --- |
| `src/main.py` | Terminal arguments and input/output flow |
| `src/planet_data.py` | Load and validate the Kaggle CSV |
| `src/evaluator.py` | Load and call the official ESA evaluator |
| `src/search.py` | Random search and genetic search |
| `src/refinement.py` | Optimize the official example at a fixed planet order |
| `src/results.py` | Pareto filtering, terminal route display, and JSON exports |
| `tests/test_project.py` | Regression tests for encoding, scoring, and export |
| `environment.yml` | Local Conda dependencies |
| `results/` | Verified candidates and Pareto graph |
| `notebooks/` | Earlier experiment comparisons and complexity analysis |

## Complexity

Let **B** be the evaluation budget, **d** the number of continuous variables, **k** the number of planets, **P** the genetic population size, **F** the number of feasible samples retained, and **E** the time for one ESA evaluation. Random search takes O(B(d + k + E)) time. Genetic search takes O(B(d + k² + P log P + E)) time using a conservative bound for population sorting and list membership during crossover. Local refinement takes O(B(d + k + E)) time and one extra evaluation for the starting example. Search storage is O(F(d + k)) for retained routes, with O(P(d + k)) extra for the genetic population. Pareto extraction takes O(F log F) time and O(F) auxiliary space.

## References

- [ESA challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About)
- [Official ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py)
