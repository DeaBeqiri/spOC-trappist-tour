# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures. Find trade-offs between total delta-v (m/s) and mission time (days) while visiting all seven TRAPPIST-1 planets.

## Results

The new submission has **34 verified scoring trajectories** and hypervolume **1,101,741.23**. The memetic search produced 25 submitted vectors, including the shortest. Fixed-order refinement produced the other 9, including the lowest-delta-v trajectory.

| Submission | Hypervolume | Vectors | Lowest delta-v (m/s) | Scoring time range (days) |
| --- | ---: | ---: | ---: | ---: |
| Earlier refinement run, seed 42, 5,000 mutations | 655,066.65 | 7 | 1,282.94 | 3,458.72–3,468.94 |
| Previous repository result, seed 42, 50,000 mutations | 723,444.79 | 76 | 1,154.97 | 3,458.72–3,468.74 |
| Merged comparison, seeds 42–46, 50,000 calls per method and seed | 1,101,741.23 | 34 | 1,128.12 | 3,180.23–3,468.70 |

For comparison, the official example alone has hypervolume 64,155.00. The shortest submitted route saves 278.49 days relative to the previous repository result.

| Method | Feasible calls | Scoring calls | Pooled hypervolume | Median search time per seed on Linux |
| --- | ---: | ---: | ---: | ---: |
| Random | 13,778 | 0 | 0.00 | 10.29 s |
| Genetic baseline | 170,200 | 0 | 0.00 | 12.29 s |
| Memetic | 203,700 | 138,840 | 1,087,507.65 | 11.24 s |
| Fixed-order refinement | 217,122 | 189,115 | 737,963.35 | 9.46 s |

Counts include repeat evaluations. Each method had 250,000 calls across the five seeds. The memetic method found scoring trajectories in all five runs. It evaluated alternate visit orders, including a scoring alternate in the instrumented seed-42 run. Every vector selected for the final front uses the example order b–c–d–e–f–g–h. The complete set of searches took about 218 seconds on the Linux test machine.

![Feasible and scoring Pareto fronts](results/pareto-front.svg)

[Download the verified ESA-format submission](results/submission.json). Hypervolume is computed locally using ESA's reference point. The results have no official leaderboard placement.

## Decision vector and scoring

The spacecraft starts 10 AU from TRAPPIST-1. The 34-component decision vector contains 27 continuous values followed by seven integer planet IDs.

| Section | Variables | Bounds |
| --- | --- | --- |
| Entry leg | `u, v, T0` | [0, 1], [0.25, 0.75], [5, 2000] days |
| Six transfer legs | `beta, rp/rP, eta, T` for each | [0, 2π], [1.1, 100], [0.001, 0.999], [5, 2000] days |
| Visit order | `s0, …, s6` | Permutation of IDs 0–6, corresponding to b–h |

The evaluator supplies these bounds and models each gravity-assisted flyby and deep-space impulse. The equality constraint requires each planet to be visited once. The inequality constraint enforces a minimum distance of 834,840 km from the star. Only feasible routes with delta-v strictly below 2,500 m/s and time strictly below 4,000 days contribute to the hypervolume.

## Setup and run

From the repository root, create the environment with Miniforge. On Windows, use **Miniforge Prompt**.

```bat
conda env create -f environment.yml
if not exist data mkdir data
curl.exe -fL "https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py" -o "data/esa_trappist_tour.py"
```

On Linux or macOS, use your Miniforge shell. The Conda package solve depends on the platform having a compatible PyKEP 2.6 build.

```sh
conda env create -f environment.yml
mkdir -p data
curl -fL "https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py" -o "data/esa_trappist_tour.py"
```

The comparison and verifier use the ESA evaluator alone. For planet lookup or the regular planner commands, extract `dataset.csv` into `data` from the NASA catalog on Kaggle. Its values are used for display. The optimizer uses the ESA trajectory model. [NASA TRAPPIST-1 dataset](https://www.kaggle.com/datasets/nasa/trappist1)

```sh
conda run -n trappist-tour python src/main.py --example
conda run -n trappist-tour python src/main.py --method memetic --budget 50000 --seed 42 --output pareto.json --submission submission.json
conda run -n trappist-tour python src/main.py --planet e
conda run -n trappist-tour python src/main.py --planet all
conda run --no-capture-output -n trappist-tour python src/main.py --planet
```

The last command asks for a letter from b through h or `all`. It displays the ESA ID and CSV fields, with missing values labeled explicitly.

## Reproduce the comparison and submission

```sh
conda run --no-capture-output -n trappist-tour python src/experiment.py --budget 50000
conda run -n trappist-tour python src/main.py --verify results/submission.json
conda run -n trappist-tour python -m unittest discover -s tests -v
```

The experiment runs seeds 42–46 with 50,000 evaluator calls per method and seed. The refinement budget includes the starting example in this experiment. The standalone `--method refine --budget B` CLI keeps its original convention of B mutations after the starting evaluation. The experiment replaces `results/submission.json` and `results/pareto-front.svg`. Use `--submission` and `--plot` on the experiment command to change those paths. The notebook includes saved output and setup instructions for local and Kaggle runs.

### Execute the notebook on Kaggle

Enable internet access in the Kaggle session and place the checkout in `/kaggle/working/spOC-trappist-tour`. Download the ESA evaluator using the Linux setup command above. With Micromamba available, run these commands from the checkout in a Kaggle shell cell. The executed notebook is written in the writable checkout.

```sh
micromamba create -y -n trappist-tour -f environment.yml
micromamba install -y -n trappist-tour -c conda-forge ipykernel nbclient
micromamba run -n trappist-tour jupyter execute --inplace --timeout=800 notebooks/trappist-tour.ipynb
```

Use the same `jupyter execute` command with `conda run -n trappist-tour` for local reproduction after installing `ipykernel` and `nbclient` in that environment. These packages are notebook tooling only.

## Search and submission selection

Random search samples bounded continuous variables and planet permutations uniformly. The original genetic baseline uses tournament selection, continuous crossover, and permutation-preserving crossover and mutation. Refinement perturbs one continuous variable of the official example at a time with its visit order fixed.

The memetic search initializes from the ESA example and maintains eight incumbents with different time weights. Candidates compete first on constraint violation and then on the weighted objective. The method mixes bounded coordinate mutations, exchanges coordinates between trajectories with matching orders, swaps pairs of planet IDs, and periodically evaluates a random restart. Prolonged stagnation reduces the local step size. The starting example counts toward the evaluation budget.

The submission combines scoring candidates from the four methods. Pareto filtering removes dominated and duplicate objective pairs. If there are more than 100 points, the exporter repeatedly removes the smallest marginal hypervolume contribution among interior points and recomputes the contributions after removal. Both extrema are preserved. This greedy rule is a heuristic for selecting a high-hypervolume subset. Every submitted vector is re-evaluated with the original ESA evaluator.

## Complexity

Let **B** be the number of evaluations, **d** the continuous dimension, **k** the number of planets, **P** the number of genetic individuals or memetic incumbents, **F** the number of retained feasible evaluations, **E** the time for one official fitness call, and **M** the size of the scoring Pareto front before pruning.

| Step | Time | Auxiliary space |
| --- | --- | --- |
| Random search | O(B(d + k + E)) | O(F(d + k) + d + k) |
| Genetic baseline | O(B(d + k² + P log P + E)) | O((F + P)(d + k)) |
| Local refinement | O(B(d + k + E)) | O(F(d + k) + d + k) |
| Memetic search | O(B(d + k + P + E)) | O((F + P)(d + k)) |
| Pareto filtering and hypervolume | O(F log F) | O(F) |
| Greedy pruning after filtering | O(M²) worst case | O(M) |

## References

- [ESA challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About)
- [Official ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py)
