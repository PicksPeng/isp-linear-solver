# Verified iterative refinement through dimension 64

This report records the fixed-workspace implementation. See the [dynamic workspace measurements](DIMENSIONS.md) for the subsequent generalization to all dimensions.

The largest improvement came from certifying a corrected solution before resorting to exact elimination. The same [absolute](../proof/src/Solver/Square.antt) and [dual](../proof/src/Solver/Relative.antt) contracts apply to every returned vector. The numerical code remains standalone Rattle.

## Large-system medians

Times are in **microseconds**. Each row uses three independent matrices, with paired inputs before and after. Speedup uses the matched measurement protocol, dividing Before by After. Warm repeats the new Rattle measurement with warm-ups on the expensive cases. MATLAB and SciPy are standard double-precision calls. Their outputs failed the tighter threshold in every case.

| Family | n | Absolute tolerance | Before | After | Speedup | Warm | MATLAB | SciPy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Unshifted | 16 | 1e-12 | 37.39 | 17.18 | 2.2× | 17.18 | 3.08 | 22.44 |
| Unshifted | 32 | 1e-12 | 338.17 | 96.66 | 3.5× | 96.66 | 12.79 | 31.04 |
| Unshifted | 48 | 1e-12 | 1,177.03 | 280.12 | 4.2× | 280.12 | 21.54 | 42.47 |
| Unshifted | 64 | 1e-12 | 2,906.91 | 682.32 | 4.3× | 682.32 | 35.02 | 59.02 |
| Shifted | 16 | 1e-12 | 19.35 | 7.58 | 2.6× | 7.58 | 2.83 | 22.47 |
| Shifted | 32 | 1e-12 | 116.32 | 34.63 | 3.4× | 34.63 | 12.92 | 31.08 |
| Shifted | 48 | 1e-12 | 358.64 | 86.92 | 4.1× | 86.92 | 19.86 | 39.86 |
| Shifted | 64 | 1e-12 | 781.59 | 184.72 | 4.2× | 184.72 | 30.03 | 53.49 |
| Unshifted | 16 | 1e-20 | 12,419.08 | 52.01 | 238.8× | 52.01 | 3.08 | 22.44 |
| Unshifted | 32 | 1e-20 | 361,204.61 | 265.04 | 1,362.8× | 181.17 | 12.79 | 31.04 |
| Unshifted | 48 | 1e-20 | 2,696,289.29 | 491.56 | 5,485.2× | 429.12 | 21.54 | 42.47 |
| Unshifted | 64 | 1e-20 | 11,439,607.15 | 1,088.83 | 10,506.3× | 874.35 | 35.02 | 59.02 |
| Shifted | 16 | 1e-20 | 13,931.23 | 46.37 | 300.4× | 46.37 | 2.83 | 22.47 |
| Shifted | 32 | 1e-20 | 413,105.42 | 252.61 | 1,635.4× | 128.34 | 12.92 | 31.08 |
| Shifted | 48 | 1e-20 | 3,104,497.07 | 336.37 | 9,229.4× | 274.36 | 19.86 | 39.86 |
| Shifted | 64 | 1e-20 | 13,181,270.35 | 550.99 | 23,922.9× | 522.99 | 30.03 | 53.49 |
| Scaled | 16 | 1e-12 | 14,909.63 | 44.61 | 334.2× | 44.61 | 3.05 | 22.47 |
| Scaled | 32 | 1e-12 | 422,113.47 | 188.86 | 2,235.1× | 127.83 | 12.34 | 30.71 |
| Scaled | 48 | 1e-12 | 3,153,953.29 | 351.24 | 8,979.4× | 283.43 | 20.44 | 39.47 |
| Scaled | 64 | 1e-12 | 13,666,757.13 | 588.30 | 23,230.9× | 485.83 | 30.79 | 52.30 |

Unshifted matrices use uniform random entries. Shifted matrices add n to the diagonal. Scaled matrices multiply the shifted coefficients by 2048, leaving the right-hand side unchanged. The ordinary unshifted and shifted samples used the 52-place grid. All scaled and tight samples used the 96-place grid.

## What the measurements cover

Across both suites, 58 of 58 requests at 10⁻¹² passed for each solver. At 10⁻²⁰, Rattle passed 41 of 41 and the two standard binary64 calls passed none. Both suites include dimension 16 and use different sample sets. The largest Rattle residual at 10⁻²⁰ was below 7.43 × 10⁻²³. Residuals were compared as exact fractions before rounding for CSV display. Distinct solutions may qualify. No forward error guarantee follows from these residuals.

The small suite had two slower group medians at ordinary tolerance. Unshifted 4×4 rose from 1.69 to 2.26 µs and shifted 6×6 from 2.03 to 2.35 µs. Only three matrices or fewer contribute to each median. System load can affect these short calls. There is no all-input speedup guarantee.

The [original protocol](LARGE.md) counted a single timed Rattle call per matrix for n ≥ 32 at the tighter tolerance and on scaled matrices. The new driver also performs warm repeats and verifies identical answers. For the remaining rows, After already uses warm timings. Timing includes dispatch, certification and result construction. It excludes process startup, input construction, printing and the independent audit. These comparisons use one computational thread under WSL with MATLAB R2026b Update 3 and SciPy 1.18.1. Neither comparator takes a residual tolerance. A timing comparison at 10⁻²⁰ does not establish how fast another solver would be at equivalent accuracy.

## Verification and limits

The [implementation](../native/src/lib.rt) uses pivoted binary64 LU. The first proposal is checked on a 52-place dyadic grid. If needed, the solver can use a 96-place candidate, form an approximate residual with 80 fractional bits and solve one correction with the same LU factors. The solver independently checks the corrected dyadic vector on the original equations using exact integer products. The bound is converted once per solve. Uniqueness requires strict row diagonal dominance or a successful modular rank check. The rank calculation updates its rows in place.

The [refinement proof](../proof/src/Solver/Refine.antt) uses only the certificate and valid input conditions. [Rattle obligations](../native/proofs/Lib.antt) connect that proof to the executable. The measured version targeted dimensions 4 through 64 with absolute tolerance at least 2⁻⁷⁸ and nonzero input magnitudes in [2⁻²⁸, 2³²). These are eligibility limits. Failed checks, arithmetic outside the supported range, singular systems and more demanding requests can still reach full arbitrary-precision elimination. Its cost can be much higher. The proof covers typed inputs and outcomes subject to the existing toolchain assumptions and available resources.

## Reproduce

The reported comparison pairs the original [large](data/paired_large.csv) and [small](data/paired.csv) samples with the [large](data/refined_large.csv) and [small](data/refined_small.csv) results after refinement. Both builds predate the move to dynamic workspaces. Run `python3 -B checks/check-solver.py --records-only` from the repository root to check the archived numbers.

Use the [comparison environment](README.md#reproduce-in-wsl) to measure the released solver on the same inputs, regenerated from fixed seeds. The `--repeat` flag adds warm measurements. Both commands run the same implementation and save `paired_large_warm.csv` and `paired_small_warm.csv` under `.tools/results/`.

```bash
export PATH="$PWD/.tools/bin:$PATH"
make verify
bazel --batch build //bench:time_square
.tools/bench-env/bin/python -B bench/paired.py --large --repeat
.tools/bench-env/bin/python -B bench/paired.py --repeat
.tools/bench-env/bin/python -B bench/check_relative.py
```
