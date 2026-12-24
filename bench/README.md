# Dense linear solve benchmark

See the [dynamic workspace results](DIMENSIONS.md) through 1024×1024 and the [MATLAB and SciPy comparison](REFINEMENT.md) through 64×64. This report records the earlier fast-path comparison. The [exact elimination timings](GENERAL.md) record the next stage. The 29.43 ms measurement below and the arithmetic traces in [widths.csv](widths.csv) predate checked pivot cancellation.

The verified general solver took **5.49 µs** on the original 10×10 fractional sample, down from **2.32 s** in the [exact-only baseline](BASELINE.md). That is about 423,000× faster on this sample. At the same size without the diagonal shift, it took **11.54 µs**. Both medians were within 10× of MATLAB backslash and below the time for SciPy's public solve call. Larger systems show a wider gap.

## Warm solve time

Times in microseconds are medians over three deterministic matrices per row at **10⁻¹² absolute tolerance**. Each ratio divides the Rattle median by the corresponding comparator median. See [all measurements](results.csv) and the [original 24 measurements](baseline.csv).

| Matrix family | n | Rattle (µs) | SciPy (µs) | MATLAB (µs) | vs SciPy | vs MATLAB |
|---|---:|---:|---:|---:|---:|---:|
| Shifted | 2 | 0.673 | 17.062 | 0.416 | 0.04× | 1.62× |
| Shifted | 4 | 1.235 | 17.972 | 0.464 | 0.07× | 2.66× |
| Shifted | 6 | 2.090 | 17.543 | 0.521 | 0.12× | 4.01× |
| Shifted | 8 | 3.959 | 19.355 | 0.909 | 0.20× | 4.35× |
| Shifted | 10 | 5.487 | 19.580 | 1.230 | 0.28× | 4.46× |
| Shifted | 16 | 20.204 | 22.273 | 2.898 | 0.91× | 6.97× |
| Shifted | 32 | 128.922 | 30.539 | 12.118 | 4.22× | 10.64× |
| Shifted | 64 | 889.121 | 53.524 | 29.693 | 16.61× | 29.94× |
| Small integers | 8 | 3.894 | 17.962 | 0.846 | 0.22× | 4.60× |
| Small integers | 10 | 5.530 | 19.396 | 1.179 | 0.29× | 4.69× |
| Unshifted | 2 | 0.848 | 16.452 | 0.438 | 0.05× | 1.94× |
| Unshifted | 4 | 1.772 | 17.208 | 0.448 | 0.10× | 3.96× |
| Unshifted | 6 | 3.786 | 17.224 | 0.688 | 0.22× | 5.50× |
| Unshifted | 8 | 6.401 | 18.437 | 0.910 | 0.35× | 7.03× |
| Unshifted | 10 | 11.537 | 18.903 | 1.204 | 0.61× | 9.58× |
| Unshifted | 16 | 43.248 | 22.769 | 3.064 | 1.90× | 14.12× |
| Unshifted | 32 | 377.289 | 31.220 | 12.679 | 12.08× | 29.76× |
| Unshifted | 64 | 3243.100 | 58.518 | 34.813 | 55.42× | 93.16× |

The shifted matrices have n added to the diagonal. The integer cases round eight times the shifted matrix and right-hand side. The unshifted matrices use uniform random entries directly. The sample is small and does not estimate how often arbitrary applications will need the exact solver. Even for small matrices, fallback can dominate the average time on a different workload.

## What changed

The [native function](../native/src/lib.rt) tries a fixed-point solve with partial pivoting. It computes a conservative row-by-row residual bound on the original stored numbers. Strict diagonal dominance or a modular rank calculation must also establish uniqueness. The [proof of acceptance](../proof/src/Solver/FastProof.antt) is checked at build time. All numerical checks and construction of the result are included in the measured call.

The proposal needs cubic work. A dominance check and the residual checks need quadratic work. The modular rank check adds another cubic pass with linked rows and allocations. The extra work is visible on unshifted systems as n increases. For example, at 64×64 the unshifted Rattle median was 3.24 ms, about 55× SciPy and 93× MATLAB.

The fixed-point workspace holds up to 64 equations, with input magnitudes below 1024 and tolerances of at least 2⁻⁴⁸. Overflow, a failed certificate or a possible exact copy can also trigger [arbitrary-precision elimination](../proof/src/Solver/SquareProof.antt). This preserves the general correctness contract. The [baseline arithmetic traces](widths.csv) illustrate the possible cost of that route.

## Accuracy and tighter requests in the original comparison

We recomputed the largest absolute equation residual using exact fractions for every stored input and returned coordinate. The comparator calls take no tolerance argument. The audit applies the same threshold after timing. The CSV stores rounded residuals for display and exact pass decisions.

| Tolerance | Sample | Passed, Rattle / SciPy / MATLAB | Largest Rattle residual | Median Rattle time |
|---|---|---|---:|---:|
| 10⁻¹² | All 54 cases above | 54 / 54 / 54 | 3.71 × 10⁻¹³ or less | See table |
| 10⁻¹⁴ | Same three shifted 10×10 matrices | 3 / 3 / 3 | 2.71 × 10⁻¹⁵ or less | 5.83 µs |
| 10⁻²⁰ | Same three shifted 6×6 matrices | 3 / 0 / 0 | 4.98 × 10⁻²² or less | 29.43 ms |

All 57 cases at the first two tolerances used the 2⁻⁵² grid. The exact solver would choose a different grid in each case. The three strict cases used the exact fallback and a 2⁻⁷³ grid. MATLAB and SciPy returned their usual binary64 results in 0.55 µs and 19.05 µs respectively on that sample. These results say nothing about whether a different binary64 vector could pass. A small residual alone gives no uniform guarantee of small error in the individual unknowns.

## Measurement protocol

- Intel Core Ultra 7 155H, Ubuntu under WSL, single computational thread. Default project Bazel build. MATLAB R2026b Update 3 with Intel oneMKL 2025.3. SciPy 1.18.1 with OpenBLAS 0.3.31.dev, NumPy 2.5.4, CPython 3.12.3.
- [The driver](compare.py) generates uniform entries in [−1, 1) and one right-hand side. Identical binary64 values reach MATLAB via MAT files, SciPy via arrays and Rattle via raw words. Each solve starts from the matrix with no precomputed factorization.
- [The Rattle timer](src/main.rt) constructs each input once and measures individual calls to `exact::solve_square`, including for n = 2. A separate probe selects 10 warm-ups and 201 measured calls for times below 500 µs, or one warm-up and seven calls otherwise. It reports the median and checks repeatability outside the timer.
- [SciPy solve](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve.html) uses the median of seven batches of 1,000 calls after 40 warm-ups. [MATLAB backslash](https://www.mathworks.com/help/matlab/ref/double.mldivide.html) uses [seven batches of 5,000 calls](compare_matlab.m) after 100 warm-ups. Public API overhead matters at these small sizes. Startup, parsing, formatting and the independent accuracy audit are excluded for all solvers.

## Reproduce in WSL

After project bootstrap, with MATLAB and uv on PATH, run these commands from the project root. The comparison regenerates `results.csv`. The historical baseline is preserved separately.

```bash
uv venv .tools/bench-env
uv pip install --python .tools/bench-env/bin/python numpy==2.5.4 scipy==1.18.1
export PATH="$PWD/.tools/bin:$PATH"
bazel --batch build //bench:time_square
.tools/bench-env/bin/python -B bench/compare.py
```

## Checking the two-tolerance interface

The timings above use the absolute-only call. After building the solver with `make solver`, run `.tools/bench-env/bin/python -B bench/check_relative.py` for a separate accuracy and path check. With both tolerances set to 10⁻¹², all 54 ordinary benchmark systems passed the absolute bound and the bound scaled by ‖A‖∞ + ‖b‖∞ on the fast path. [The check](check_relative.py) uses exact fractions and verifies that the fallback would have selected a different grid on each of these cases.
