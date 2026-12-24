# Archived measurements

These files preserve the runs described in the [benchmark reports](../README.md). The release contains the final solver. Each report identifies the implementation used for its measurements.

| Report | Archived files |
| --- | --- |
| [Exact-only baseline](../BASELINE.md) | [Solve times](baseline.csv), [integer widths](widths.csv) |
| [First fast path](../README.md#historical-comparison-of-the-first-fast-path) | [Dense systems](results.csv) |
| [Exact elimination](../GENERAL.md) | [Stages](general_stages.csv), original sample [before](general_before.csv) and [after](general_after.csv), unshifted sample [before](unshifted_before.csv) and [after](unshifted_after.csv) |
| [Iterative refinement](../REFINEMENT.md) | Small suite [before](paired.csv) and [after](refined_small.csv), large suite [before](paired_large.csv) and [after](refined_large.csv) |
| [Dynamic workspaces](../DIMENSIONS.md) | [Systems through 1024×1024](dimensions.csv) |

The [paper audit](../../checks/check-solver.py) reads this directory. New measurements go to `.tools/results/` by default.
