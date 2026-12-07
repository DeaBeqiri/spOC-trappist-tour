# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures based on ESA's Space Optimisation Competition (SpOC) TRAPPIST Tour challenge.

## Problem

The spacecraft must visit each of the seven TRAPPIST-1 planets exactly once. Each candidate trajectory contains 34 decision variables: 27 continuous parameters for the trajectory and seven integer planet IDs for the visit order.

The goal is to minimize total delta-v in metres per second and total flight time in days while satisfying the official trajectory constraints. Feasible solutions can be compared using Pareto dominance.

## Run the notebook

Open [the project notebook in Kaggle](https://www.kaggle.com/code/deabeqiri/notebooke43c97d68e?scriptVersionId=379420203), or import [the notebook from this repository](notebooks/trappist-tour.ipynb) into Kaggle. Enable Internet in the notebook's session options and run the cells in order. The setup creates an isolated Python 3.13 environment with PyKEP 2.6.4 and PyGMO, then downloads the official ESA evaluator.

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
