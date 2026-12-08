# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures. Find trade-offs between total delta-v (m/s) and mission time (days) while visiting all seven TRAPPIST-1 planets.

## Results

The benchmark used seeds 42–46 and 50,000 evaluator calls per method and seed.

| Submission | Hypervolume | Vectors | Lowest delta-v (m/s) | Mission time range (days) |
| --- | ---: | ---: | ---: | ---: |
| Previous verified result | 1,101,741.23 | 34 | 1,128.12 | 3,180.23–3,468.70 |
| Extended study | 1,509,399.07 | 46 | 375.56 | 3,180.23–3,536.11 |

The memetic search contributed 22 vectors, the CSV-initialized order race contributed 22, and the order race with the original durations contributed 2. The submission covers four visit orders

| Visit order | Vectors |
| --- | ---: |
| `bcdefgh` | 22 |
| `bedcfgh` | 8 |
| `bcfedgh` | 10 |
| `cbdefgh` | 6 |

The submission has 2 adjacent pairs within 1 m/s and 0.1 days. The selection keeps distinct nondominated points up to the limit and prunes by marginal hypervolume if over the limit.

| Method | Feasible calls | Scoring calls | Seeds with scores | Pooled HV | Median seconds per seed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random | 13,778 | 0 | 0 / 5 | 0.00 | 10.34 |
| Plain GA | 170,200 | 0 | 0 / 5 | 0.00 | 11.89 |
| Seeded GA | 184,848 | 146,848 | 5 / 5 | 732,677.30 | 11.83 |
| Memetic | 203,700 | 138,840 | 5 / 5 | 1,087,507.65 | 9.64 |
| Fixed-order refinement | 217,122 | 189,115 | 5 / 5 | 737,963.35 | 8.38 |
| Order race, original durations | 207,567 | 133,283 | 5 / 5 | 1,053,768.72 | 9.24 |
| Order race, CSV synodic durations | 204,163 | 137,598 | 5 / 5 | 1,230,950.81 | 8.92 |

The complete set of method runs took about 514 seconds on the Linux test machine.

### Ablation

| Memetic configuration | Seed 42 HV | 43 | 44 | 45 | 46 | Pooled HV |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Memetic | 925,773.38 | 882,321.60 | 915,976.20 | 767,498.61 | 1,079,793.37 | 1,087,507.65 |
| No ESA example | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| One time weight | 732,001.98 | 722,950.48 | 718,821.45 | 737,749.84 | 741,727.71 | 742,282.42 |
| No step shrinking | 846,082.72 | 898,742.68 | 1,011,555.76 | 1,013,879.69 | 778,468.73 | 1,047,309.30 |

The seeded GA changes both the initial population and mutation scale. The one-at-a-time memetic ablations separate example seeding, multiple weights, and step shrinking.

### Order results

- **Order race, original durations** produced 133,283 scoring evaluations and pooled HV 1,053,768.72. Its lowest feasible delta-v was 704.43 m/s at 3,465.70 days for order `bcfedgh` (seed 42). Its shortest feasible route was 3,109.23 days at 25,813.62 m/s for order `bcdhfge` (seed 42).
- **Order race, CSV synodic durations** produced 137,598 scoring evaluations and pooled HV 1,230,950.81. Its lowest feasible delta-v was 375.56 m/s at 3,536.11 days for order `bcfedgh` (seed 42). Its shortest feasible route was 3,128.33 days at 50,551.96 m/s for order `bcedfgh` (seed 46).

The CSV heuristic improved scoring hypervolume in this comparison. It remains optional.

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

The base comparison and verifier need only the ESA evaluator. Extract `dataset.csv` into `data` to display orbital periods on routes or to run the optional synodic-period experiment. The CSV supplies the starting durations for that experiment. The official ESA evaluator still supplies all fitness and constraint values. [NASA TRAPPIST-1 dataset](https://www.kaggle.com/datasets/nasa/trappist1)

```sh
conda run -n trappist-tour python src/main.py --example
conda run -n trappist-tour python src/main.py --method memetic --budget 50000 --seed 42 --output pareto.json --submission submission.json
```

## Reproduce the comparison and submission

```sh
conda run --no-capture-output -n trappist-tour python src/experiment.py --budget 50000 --study --dataset data/dataset.csv
conda run -n trappist-tour python src/main.py --verify results/submission.json
conda run -n trappist-tour python -m unittest discover -s tests -v
```

The study runs seeds 42–46 with an equal evaluator budget per method and seed, including the initial ESA example for seeded methods. The standalone `--method refine --budget B` CLI still makes B mutations after the initial evaluation. Skip `--dataset data/dataset.csv` to run the full study without the synodic variant. Omit `--study` to reproduce the earlier four-method benchmark. The experiment verifies the output before replacing the published file and rejects submissions below the previous hypervolume of 1,101,741.23. Use `--submission`, `--plot` and `--order-report` for alternate output paths. The notebook runs the extended comparison and detects the optional CSV automatically.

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

The seeded genetic variant uses the same population size, tournament selection, and scalar fitness as the plain GA. It starts from the ESA example and bounded coordinate perturbations of it. Its crossover and smaller mutations operate on continuous values normalized to [0, 1]. The baseline still starts from uniform random values.

## How the memetic search works

A memetic algorithm combines evolutionary moves with local improvement. Starting from the ESA example gives it a feasible trajectory with room to improve. It maintains eight incumbents, each minimizing `delta-v / 2500 + weight × time / 4000` with a different time weight. The weights are 0.05, 0.25, 1, 4, 12, 30, 60, and 120. A low weight favors delta-v. A high weight favors a shorter mission. Keeping several weights makes it possible to retain several trade-offs.

Most proposals change one normalized coordinate, sometimes after borrowing a coordinate from a compatible trajectory. Small steps let it tune a flyby or a transfer without disturbing the entire tour. The step shrinks when an incumbent stalls, giving the algorithm a finer search around that trajectory. Every 31st loop iteration it tests a wholly random candidate. Such restarts help it explore outside the current neighborhood and can join the population if competitive.

```text
Start with the ESA example and eight time weights.
For each evaluator call:
    Propose a small local change, coordinate exchange, or random restart.
    Evaluate the trajectory with ESA.
    Compare constraint violation first, then the weighted objective.
    Replace any incumbent the candidate improves and keep feasible points.
```

Random search and the unseeded GA spread their calls across a much larger region. The memetic method spends most calls near a useful trajectory and can improve several trade-offs in one run. The ablation table shows how much of that advantage remains after changing one ingredient at a time.

## Order exploration and the optional dataset heuristic

The order race screens all single transpositions of the ESA example order. It gives the first fifth of its budget to screening, the next two fifths to seven survivors, and the remainder to three finalists. Each order keeps its own trajectory and reoptimizes continuous parameters with the ESA evaluator. The comparison without CSV starts each order with the example's transfer durations. The optional CSV variant rounds each initial transfer duration to a positive multiple of the adjacent planets' synodic period, clipped to ESA's bounds. The periods set only the starting points. Both variants receive the same seed and total evaluation budget.

The [order screening CSV](results/order-screening.csv) records each order's allocation, feasible and scoring counts, and the delta-v/time pairs for its lowest-delta-v and shortest feasible evaluations.

The submission combines scoring candidates from the main comparison methods, including eligible order variants. The ablations are reserved for comparison. Pareto filtering removes dominated and duplicate objective pairs. If there are more than 100 points, the exporter repeatedly removes the smallest marginal hypervolume contribution among interior points and recomputes the contributions after removal. Both extrema are preserved. This greedy rule is a heuristic for selecting a high-hypervolume subset. Every submitted vector is re-evaluated with the original ESA evaluator.

## Complexity

Let **B** be the number of evaluations, **d** the continuous dimension, **k** the number of planets, **P** the number of genetic individuals or memetic incumbents, **F** the number of retained feasible evaluations, **E** the time for one official fitness call, **R** the number of screened orders, and **M** the size of the scoring Pareto front before pruning.

| Step | Time | Auxiliary space |
| --- | --- | --- |
| Random search | O(B(d + k + E)) | O(F(d + k) + d + k) |
| Genetic baseline | O(B(d + k² + P log P + E)) | O((F + P)(d + k)) |
| Seeded genetic | O(B(d + k² + P log P + E)) | O((F + P)(d + k)) |
| Local refinement | O(B(d + k + E)) | O(F(d + k) + d + k) |
| Memetic search | O(B(d + k + P + E)) | O((F + P)(d + k)) |
| Order race | O(R(d + k) + R log R + B(d + k + E)) | O((F + R)(d + k)) |
| Pareto filtering and hypervolume | O(F log F) | O(F) |
| Greedy pruning after filtering | O(M²) worst case | O(M) |

## References

- [ESA challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About)
- [Official ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py)
