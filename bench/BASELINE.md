# Historical baseline before the fixed-point optimization

On this WSL machine the general Rattle solver took **2.32 seconds** for a typical 10×10 fractional system, versus **17.9 microseconds** for SciPy and **1.15 microseconds** for MATLAB. All three met the requested 10⁻¹² absolute residual on all 21 ordinary cases. At 10⁻²⁰ only the Rattle solver passed the three tighter checks.

## Measured time per solve

The table gives medians over three matrices per size and input family. The ratios use unrounded times. See [per-matrix measurements](data/baseline.csv).

| Inputs | n | Rattle | SciPy | MATLAB | Rattle time ÷ SciPy time |
|---|---:|---:|---:|---:|---:|
| Fractional | 2 | 3.22 ms | 16.83 µs | 0.436 µs | 191 |
| Fractional | 4 | 10.28 ms | 16.23 µs | 0.467 µs | 634 |
| Fractional | 6 | 29.04 ms | 17.04 µs | 0.575 µs | 1,704 |
| Fractional | 8 | 173.28 ms | 17.64 µs | 0.904 µs | 9,824 |
| Fractional | 10 | 2.32 s | 17.86 µs | 1.149 µs | 130,003 |
| Small integers | 8 | 35.46 ms | 18.63 µs | 0.872 µs | 1,903 |
| Small integers | 10 | 87.05 ms | 19.40 µs | 1.306 µs | 4,488 |

The benchmark calls the general `exact::solve_square` even at n = 2. The specialized seven-word entry point was excluded. [MATLAB backslash](https://www.mathworks.com/help/matlab/ref/double.mldivide.html) and [SciPy solve](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve.html) select algorithms based on the input matrix. We used their default dense binary64 interfaces. These calls have no absolute tolerance argument. Their answers are checked against the same thresholds after timing.

## Accuracy and cost

The check computes the maximum absolute residual over all equations using exact fractions for both input and output. On the 15 fractional systems at 10⁻¹² the largest observed residual was 2.65 × 10⁻¹³ for Rattle, 5.44 × 10⁻¹⁶ for SciPy and 5.81 × 10⁻¹⁶ for MATLAB. Rattle chooses a grid that suffices for the caller's request. A looser request can therefore yield fewer accurate digits.

We repeated the same three fractional 6×6 systems at 10⁻²⁰. Rattle took 33.23 ms at the median and its largest residual was 4.98 × 10⁻²². Neither binary64 solver met that threshold on any of these three cases. This is an observation about the returned vectors on this sample. It does not establish whether other binary64 vectors could meet the threshold.

## Why runtime grows

The original solver first solved the equations exactly, then chose a rounding grid. The [current implementation](../native/src/lib.rt) can often certify a candidate before exact elimination. Each elimination update multiplies large integers and subtracts the products. The program cancels shared factors of 2³², but other common factors can accumulate. It uses linked 32-bit digits and schoolbook multiplication. Counting elimination updates alone misses the increasing cost of each update.

A separate [Python trace](widths.py) models the two unsigned parts of each signed integer. For the first fractional 10×10 system the widest component of the remaining augmented matrix, in bits after normalization, grew as follows.

```text
86 → 139 → 246 → 459 → 885 → 1,770 → 3,475 → 6,950 → 13,900 → 27,767
```

The corresponding final denominator used a component of 55,642 bits. With small integers the first 10×10 case reached 6,267 bits. The [traces](data/widths.csv) model arithmetic widths, not allocation counts or measured memory. The tests cover small, well-conditioned dense matrices with 2-norm condition numbers below 2.5. The ratios depend on input values, libraries, host and build. Extrapolation to larger systems would be unreliable.

## Measurement protocol

- Intel Core Ultra 7 155H, Ubuntu under WSL, single computational thread. Default project Bazel build. MATLAB R2026b Update 3 with Intel oneMKL 2025.3. SciPy 1.18.1 with OpenBLAS 0.3.31.dev, NumPy 2.5.4, CPython 3.12.3.
- [Python](compare.py) draws deterministic uniform entries in [−1, 1), adds n to the diagonal and draws a single right-hand side. The integer family rounds eight times the matrix and right-hand side. All systems are dense arrays. Identical binary64 values reach MATLAB via MAT files, SciPy via arrays and Rattle via raw words.
- The [Rattle timer](src/main.rt) constructs the input once, discards one warm-up, then takes the median of seven calls below size 8 or three calls at size 8 and above. Every answer is serialized outside the timed interval and checked for repeatability. The timed function includes validation, conversion to exact integers, solving and construction of the result.
- SciPy uses the median of seven batches of 1,000 calls after 40 warm-ups. [MATLAB](compare_matlab.m) uses seven batches of 5,000 calls after 100 warm-ups. Both include public API overhead. We time one right-hand side per call and do not provide a precomputed factorization. Initialization, process startup, argument parsing, output formatting and residual auditing are excluded.

