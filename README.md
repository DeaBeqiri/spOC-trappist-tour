# ESA SpOC – TRAPPIST Tour

A university project for Algorithms and Data Structures based on ESA's Space Optimisation Competition (SpOC) TRAPPIST Tour challenge.

## Problem

The spacecraft must visit each of the seven TRAPPIST-1 planets exactly once. Each candidate trajectory contains 34 decision variables: 27 continuous parameters for the trajectory and seven integer planet IDs for the visit order.

The goal is to minimize total delta-v in metres per second and total flight time in days while satisfying the official trajectory constraints. Feasible solutions can be compared using Pareto dominance.

## Implementation plan

1. Run the official ESA evaluator on its example trajectory.
2. Implement a reproducible random-search baseline.
3. Implement a genetic algorithm for the mixed continuous and permutation representation.
4. Compare both methods using the same evaluation budget and multiple random seeds.
5. Report feasibility, runtime, Pareto fronts, and time and space complexity.

## Tools

- Python for implementations.
- Kaggle Notebooks for experiments.
- GitHub for version control.

## References

- [ESA challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About)
- [Official ESA evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py)
