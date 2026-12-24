# Dynamic workspaces through 1024×1024

The [native Rattle solver](../native/src/lib.rt) can attempt both optimized routes at any positive dimension. The [public residual and completeness requirements](../specs/SPECIFICATION.md) are unchanged. Both optimized routes retain their numerical eligibility checks.

## Measured solve times

Median times in milliseconds for one seeded matrix per family and dimension. A single seed can give very different conditioning at different dimensions. The columns show the requested absolute tolerance. The scaled runs also use relative tolerance 10⁻²⁶, which is the tighter constraint on all six scaled inputs.

| n | Dense 10⁻¹² | Dense 10⁻²⁰ | Shifted 10⁻¹² | Shifted 10⁻²⁰ | Scaled 10⁻¹² + relative |
|---:|---:|---:|---:|---:|---:|
| 64 | 0.801 | 0.877 | 0.192 | 0.427 | 0.632 |
| 65 | 0.569 | 0.809 | 0.183 | 0.451 | 0.589 |
| 128 | 3.548 | 4.246 | 0.915 | 1.798 | 2.385 |
| 256 | 33.50 | 26.25 | 5.57 | 10.10 | 10.68 |
| 512 | 254.48 | 216.79 | 34.25 | 49.04 | 55.74 |
| 1024 | 1969.21 | 1742.38 | 304.22 | 292.76 | 321.92 |

All **30 requests** met their bounds. Eight used the 52-place grid and 22 used 96-place refinement. For the unshifted samples from n = 256 onward, both tolerances used refinement. The looser request can take longer because the solver first attempts a 52-place answer. Tight requests bypass that step. Diagonal dominance makes uniqueness cheaper to certify on the shifted samples.

The [raw measurements](data/dimensions.csv) include the exact residuals, bounds and output grid sizes. The largest ratio of residual to limit was below 0.117. A separate run of the standalone CLI read 21,517,430 bytes through standard input for the scaled 1024×1024 case and reproduced the measured residual of about 6.74 × 10⁻²².

## Method

The [driver](dimensions.py) uses uniform random inputs and a fixed seed for each dimension. The shifted family adds n to the diagonal, then the scaled family multiplies that matrix by 2048. The right-hand side stays the same. One warm-up precedes seven measured calls through n = 128 and three thereafter. The [timer](src/main.rt) times only the production numerical function on prebuilt inputs, including candidate generation, checking and output construction. Startup, parsing, printing and independent checking are excluded.

The generated coefficients and right-hand sides are multiples of 2⁻⁵². The driver checks this property and recomputes every residual with integer products and rational bounds. To identify the route, it compares the output grid with the exact elimination grid. When they coincide, it also checks a necessary condition for flooring the exact root. In grid units, the missing part of each coordinate must lie in [0, 1). The implied row correction must therefore lie between the negative and positive coefficient sums. The scaled 512×512 case violated this condition, distinguishing its refined answer from the fallback.

For a compatibility check, the former fixed-workspace executable and the new one returned identical grids and digits for all 99 requests in the [small](data/refined_small.csv) and [large](data/refined_large.csv) suites. Those suites cover dimensions 4 through 64. Dimensions 1 through 3 can now return different qualifying grids when refinement succeeds. The specialized seven-argument absolute-only solver is unchanged.

## Scope and reproduction

The proposal routines use flat n × (n + 1) storage and a row permutation. They validate shape and finiteness, check allocation sizes and offsets, and keep the original equations for independent certification. Storage grows quadratically. Available memory, recursive stack depth and time remain practical limits. If certification fails, arbitrary-precision elimination can cost substantially more. The timing data describe these samples only.

Run from the repository root under Ubuntu / WSL after bootstrap. The driver uses the Python standard library. It writes `.tools/results/dimensions.csv`. Compare the residuals and bounds with the [archived values](data/dimensions.csv). Timings will vary.

```bash
export PATH="$PWD/.tools/bin:$PATH"
make verify
bazel --batch build //bench:time_square
python3 -B bench/dimensions.py --sizes 64 65 128 256 512 1024
```
