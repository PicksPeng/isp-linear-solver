# Dense solver comparison through 64×64

See the [refinement measurements](REFINEMENT.md) for the next stage of development. This report predates the binary64 LU proposals and the 96-place certificate.

Each entry is the median over three independently seeded matrices. All methods saw the same stored binary64 inputs. Times exclude process startup, argument parsing, output and the independent check. The standard MATLAB backslash and SciPy solve functions take no requested residual tolerance, so their same outputs and timings are used at both thresholds.

## Unshifted and shifted matrices

The shifted family adds n to every diagonal entry of the unshifted matrix. The two Rattle columns use different time units. The first uses the certified fixed-point path. The second uses the arbitrary-precision path.

| Family | n | Rattle 10⁻¹² (µs) | Rattle 10⁻²⁰ (ms) | MATLAB (µs) | SciPy (µs) |
|---|---:|---:|---:|---:|---:|
| Unshifted | 16 | 37.39 | 12.42 | 2.93 | 20.00 |
| Unshifted | 32 | 338.17 | 361.20 | 12.11 | 27.01 |
| Unshifted | 48 | 1,177.03 | 2,696.29 | 21.24 | 36.15 |
| Unshifted | 64 | 2,906.91 | 11,439.61 | 35.67 | 53.60 |
| Shifted | 16 | 19.35 | 13.93 | 2.89 | 21.14 |
| Shifted | 32 | 116.32 | 413.11 | 11.83 | 26.76 |
| Shifted | 48 | 358.64 | 3,104.50 | 19.70 | 36.03 |
| Shifted | 64 | 781.59 | 13,181.27 | 31.21 | 48.68 |

## Large coefficients at 10⁻¹²

Multiplying the shifted matrix by 2048 while keeping the same right-hand side forces general arithmetic because the inputs exceed the fixed-point range. This measures the cost of fallback at ordinary accuracy.

| n | Rattle (ms) | MATLAB (µs) | SciPy (µs) |
|---:|---:|---:|---:|
| 16 | 14.91 | 2.67 | 19.98 |
| 32 | 422.11 | 11.89 | 26.39 |
| 48 | 3,153.95 | 19.76 | 35.71 |
| 64 | 13,666.76 | 30.50 | 47.46 |

## Accuracy

We evaluated ‖Ax − b‖∞ with exact rational arithmetic on the original input words and returned coordinates. Pass counts use exact comparisons. The largest residuals below are rounded for display.

| Absolute tolerance | Solver | Passed | Largest residual |
|---|---|---:|---:|
| 1e-12 | Rattle | 36/36 | 3.7e-13 |
| 1e-12 | MATLAB | 36/36 | 1.55e-13 |
| 1e-12 | SciPy | 36/36 | 1.91e-13 |
| 1e-20 | Rattle | 24/24 | 4.79e-22 |
| 1e-20 | MATLAB | 0/24 | 1.55e-13 |
| 1e-20 | SciPy | 0/24 | 1.91e-13 |

## Reproduction

The [paired driver](paired.py) uses the [same single-threaded measurement setup](README.md#measurement-protocol) as the small comparison. For Rattle general solves at n ≥ 32, we measured one call per matrix without a warm-up, flagged by `single_call=1` in the [raw data](data/paired_large.csv). For other Rattle calls we used the usual warm-ups and repeated timings. The per-matrix sample count for the expensive calls limits timing precision. These are small empirical samples. The numerical proof does not give a runtime bound.

The [archived baseline](data/paired_large.csv) comes from the solver before iterative refinement. To measure the current solver on those inputs, prepare the [comparison environment](README.md#reproduce-in-wsl) and run the following commands from the project root. The driver writes `.tools/results/paired_large.csv`.

```bash
export PATH="$PWD/.tools/bin:$PATH"
bazel --batch build //bench:time_square
.tools/bench-env/bin/python -B bench/paired.py --large
```
