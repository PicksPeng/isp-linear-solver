# Arbitrary-precision solver performance

See the [refinement measurements](REFINEMENT.md) for the next stage of development. This report predates the binary64 LU proposals and the 96-place certificate.

The optimized solver returned byte-for-byte identical standalone `--bits` results on all 27 paired cases. At absolute tolerance 10⁻²⁰, the 10×10 shifted example dropped from 2.285 s to 2.945 ms. Three independent 10×10 systems without the shift had a median of 1.625 ms, down from 2.112 s.

## Dense solves at 10⁻²⁰

Each shifted row measures one deterministic matrix. Each unshifted row uses the median of three per-matrix medians. Speedups divide the two times before display rounding.

| Matrix | n | Before (ms) | After (ms) | Speedup |
|---|---:|---:|---:|---:|
| Shifted | 2 | 3.132 | 0.0438 | 72× |
| Shifted | 4 | 9.897 | 0.140 | 71× |
| Shifted | 6 | 29.330 | 0.465 | 63× |
| Shifted | 8 | 182.851 | 1.261 | 145× |
| Shifted | 10 | 2284.883 | 2.945 | 776× |
| Shifted | 12 | — | 6.338 | — |
| Shifted | 16 | — | 19.878 | — |
| Unshifted | 4 | 9.894 | 0.0863 | 115× |
| Unshifted | 6 | 28.158 | 0.259 | 109× |
| Unshifted | 8 | 162.864 | 0.722 | 226× |
| Unshifted | 10 | 2112.489 | 1.625 | 1300× |

The shifted sample adds n to the diagonal of a matrix of uniform random entries in [−1, 1). The unshifted sample uses independent seeds. The original solver was timed through n = 10. The larger rows show only the optimized implementation.

## Other general-path cases

| Case | n | Before (ms) | After (ms) | Speedup |
|---|---:|---:|---:|---:|
| Both tolerances, absolute 10⁻²⁵ and relative 10⁻³⁰ | 8 | 207.173 | 1.343 | 154× |
| Absolute tolerance 2⁻²⁰⁰ | 8 | 200.488 | 1.340 | 150× |
| Matrix scaled by 2048, absolute tolerance 10⁻¹² | 8 | 176.999 | 1.244 | 142× |
| Integer coefficients, fractional right-hand side, 10⁻²⁰ | 8 | 35.323 | 0.677 | 52× |
| 3x = 1, absolute tolerance 2⁻¹⁰⁷⁴ | 1 | 2.249 | 0.0187 | 120× |

For a cross-check, the three strict 6×6 inputs in the [earlier MATLAB and SciPy comparison](README.md) took 0.266, 0.273 and 0.268 ms in a new run of the Rattle timer. The earlier median was 29.43 ms. All three retained the 2⁻⁷³ grid with maximum residual below 4.98 × 10⁻²². Only the Rattle calls were retimed.

## Which changes helped

Each row includes the preceding changes. [All stage measurements](data/general_stages.csv) are in nanoseconds.

| Stage | Shifted 10×10 (ms) | Integer coefficients 8×8 (ms) | Smallest tolerance 1×1 (ms) |
|---|---:|---:|---:|
| Original | 2284.883 | 35.323 | 2.249 |
| Convert binary64 in whole words, reduce copying and fuse multiply-add | 1222.611 | 2.687 | 1.603 |
| Cancel the previous pivot when a whole row divides exactly | 58.249 | 14.198 | 1.469 |
| Process quotient digits in base 2³² | 8.580 | 1.527 | 0.604 |
| Reuse the denominator in back-substitution when possible | 4.069 | 0.783 | 0.715 |
| Accumulate in place and select precision in 32-bit steps | 4.207 | 0.871 | 0.0230 |
| Fuse trial multiplication and subtraction, skip special-case work | 2.945 | 0.677 | 0.0187 |

Pivot cancellation alone made the integer-coefficient example slower because the previous division routine processed one bit at a time. Word division recovered that cost. Grouping precision steps helped the subnormal example most. Small differences between runs may reflect machine load.

## Correctness and limits

The [public contract](../specs/SPECIFICATION.md) is unchanged. [Elimination and back-substitution](../proof/src/Solver/Gaussian.antt) use exact divisibility tests. The row test includes the right-hand side. Failed tests keep the full row or rescale the full solution as before. The [native code](../native/src/lib.rt) checks each estimated quotient digit by establishing the division equation and a nonnegative remainder smaller than the divisor. Bit division remains available for a rejected estimate. [Native proofs](../native/proofs/Lib.antt) and [termination measures](../native/proofs/Invariants.antt) cover these operations.

The proof concerns the typed numerical functions. Benchmark timings and agreement with previous output are empirical. Matrix dimension, exponent spread and divisibility affect intermediate sizes. Large systems can still exhaust stack or heap.

## Reproduction

The [archived timings](data/general_stages.csv) cover several versions of exact elimination. These commands measure the released solver on the same inputs. Its refinement step can now handle some cases that used to require exact elimination. Results go to `.tools/results/general_extended.csv` and `.tools/results/unshifted.csv`.

Use Ubuntu under WSL after project bootstrap. The measurements used an Intel Core Ultra 7 155H with the default project build. The [driver](general.py) needs only Python's standard library. The [native timer](src/main.rt) constructs each input before timing. Each timed call includes the solver's dispatch, any certification attempt, exact arithmetic and construction of the result. Startup, parsing, printing and the independent rational audit are excluded. After one warm-up, the driver takes the median of 11 calls below n = 8, seven at n = 8 and three at n ≥ 10. In the historical runs, the tolerance or input magnitude forced general arithmetic in every case. The driver checks repeatability and evaluates the residual on exact fractions of the stored numbers.

```bash
export PATH="$PWD/.tools/bin:$PATH"
make verify
bazel --batch build //bench:time_square
python3 -B bench/general.py --extended
python3 -B bench/general.py --unshifted
```

Use `--binary PATH` to measure another build of the same timer. Omit `--extended` for the 15 original cases. The raw results include exact residuals and grid sizes for the [original suite before](data/general_before.csv) and [after](data/general_after.csv), and the [unshifted sample before](data/unshifted_before.csv) and [after](data/unshifted_after.csv).
