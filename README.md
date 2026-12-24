# isp-linear-solver

Companion to [*Interactive Specification Programming: Verified Software in an Age of Abundant Specifications*](paper/ISP.pdf) by Yuxiang Peng, Purdue University.

The programmer wanted a solution at every positive residual tolerance for systems with a unique solution. Codex had already chosen double precision for the result. The equation `3x = 1` exposed a conflict between those choices. The [conversation](specs/CONVERSATION.md) follows the change to a variable-precision answer, the verification of the standalone Rattle solver, and the subsequent revisions to its contract.

## Reading the artifact

| Paper | Where to start |
| --- | --- |
| §3, opening example | [Swap two equations in MATLAB or SciPy](examples/) and observe the change in accuracy. Neither example requires Rattle. |
| §§3.1–3.2, specifying the solver | Follow the [first draft](specs/CONVERSATION.md#the-first-draft) through the [seven specification revisions](specs/) to the [current contract](specs/SPECIFICATION.md). |
| §3.3, synthesis and verification | Trace the [Rattle implementation](native/src/lib.rt#L1319) through the [correctness proof](#correctness-proof). |
| §3.4, revising a working program | Compare the [two branches of the conversation](specs/CONVERSATION.md#one-question-two-branches) and inspect the [proof behind Figure 2](checks/ISPWithdrawal.antt#L139-L146). |
| §3.5, optimization | Check the [64×64 comparison](bench/REFINEMENT.md) and the [measurements through 1024×1024](bench/DIMENSIONS.md). |
| §3.6, directing human attention | Compare the [inquiries raised in conversation](specs/CONVERSATION.md) with the [formal record of decisions and evidence](specs/ISP.md). |

**Check the archived measurements** with Python 3.10 or later using only the standard library.

```bash
python3 -B checks/check-solver.py --records-only
```

**Build and check the artifact** on x86-64 Linux. Read the [setup instructions](#run-in-ubuntu--wsl) first. Bootstrapping the pinned compiler can take several hours. Once it is built, rerun just `make paper`.

```bash
make bootstrap
make paper
```

The [archived data](bench/data/) stay fixed. [New benchmark runs](bench/README.md) write to `.tools/results/` and can give different timings.

## Solver guarantees

The [standalone Rattle solver](native/src/lib.rt) handles binary64 square systems of any positive dimension. For every valid system with a unique solution and every finite positive binary64 tolerance, it returns a variable-precision vector with **maximum absolute equation error at most the requested tolerance**. An optional relative tolerance also limits the residual to a fraction of the sum of the matrix and right-hand-side infinity norms. With both tolerances positive the solver must meet both bounds. This covers subnormal tolerances and solutions outside the range of binary64.

## Run the native demo

From Ubuntu / WSL, run `make demo` after bootstrap. The first example starts with a zero pivot. Its equations are 2y + z = 3, x − 2y − 3z = 0 and 3x − y + 2z = −1.

```bash
bazel-bin/solver/solve --square 3 \
    0  2  1 \
    1 -2 -3 \
    3 -1  2 \
    3  0 -1 \
    1e-12
```

The answer `(17592186044416, 35184372088832, -17592186044416) * 2^(-44)` means exactly **(1, 2, −1)**. All three residuals are zero.

For any size, supply `--square n`, then the **n² matrix entries in row order**, the **n entries of the right-hand side** and **one tolerance**. The program parses decimal numbers as binary64. The guarantee applies to those stored values. To supply exact bit patterns, add `--bits` after the dimension and give the remaining inputs as unsigned decimal words.

For large systems, `--stdin` reads the same sequence of matrix entries, right-hand side and absolute tolerance from standard input, separated by whitespace. End the input at EOF. Keep the dimension and optional `--rtol` on the command line. This also works with `--bits`.

```bash
printf '2 1\n1 -1\n1 2\n1e-20\n' | bazel-bin/solver/solve --square 2 --stdin --rtol 1e-19
```

On success the program prints n signed integers and a shared factor 2⁻ᵏ. Large integers use hexadecimal with a 0x prefix. Keep the full integers and scale. In bit mode, `solved k p1 q1 ... pn qn` has hexadecimal fields, with component i equal to (pᵢ − qᵢ) × 2⁻ᵏ. The other outcomes are `invalid`, `singular` and `inconclusive`. The terminal adapter reports `malformed` for an incorrect argument count or unparseable input.

The original seven-argument 2×2 interface remains available. The second demo solves **3x = 1, y = 0** at tolerance **2⁻⁵⁶**.

```bash
bazel-bin/solver/solve 3 0 0 1 1 0 1.3877787807814457e-17
```

It returns (96076792050570581, 0) × 2⁻⁵⁸ with exact residual 2⁻⁵⁸. No binary64 answer qualifies.

## Using both tolerances

Supply the absolute tolerance as before and add `--rtol` followed by a nonnegative finite binary64 number. For nonzero b the solver enforces **‖Ax − b‖∞ ≤ min(atol, rtol × (‖A‖∞ + ‖b‖∞))**. The scale adds the largest absolute row sum of A to the largest magnitude in b. For 3x = 0.125 the scale is 3.125. With `atol = 1e-8` and `rtol = 1e-10` the limit is approximately 3.125 × 10⁻¹⁰.

```bash
bazel-bin/solver/solve --square 1 3 0.125 1e-8 --rtol 1e-10
```

For very small nonzero b, zero can be a valid approximate answer. For example, the solver returns zero for 3x = 10⁻²⁰ with both tolerances at 10⁻¹². When b is exactly zero, a separate rule requires the exact zero solution for every nonsingular system with both tolerances positive.

Omitting `--rtol` keeps the absolute-only contract. Setting it to zero asks for exact residual zero, as does a zero right-hand side when the relative test is enabled. Either signed zero is valid. A zero tolerance permits an inconclusive answer on nonidentity systems. In `--bits` mode provide both tolerances as raw unsigned binary64 words. Adding `--rtol` to the seven-argument 2×2 shorthand selects the general two-tolerance solver.

## Fast solves for ordinary inputs

The general `--square` interface uses binary64 LU with partial pivoting to propose solutions at any positive dimension. Both optimized paths use dynamically sized workspaces and exchange row indices during pivoting. It checks the first proposal on a 2⁻⁵² grid using integer arithmetic. It returns this proposal only after checking uniqueness and a rigorous bound on the residual of the **original binary64 equations**. Use `--square 2` to exercise this path on a 2×2 system. The original seven-argument entry point is unchanged.

The fast path needs an effective allowance of at least 2⁻⁴⁸ and matrix and right-hand-side magnitudes below 1024. These are eligibility conditions. A large intermediate value, an inconclusive rank or residual check, or a possible exact copy of the right-hand side can still lead to the arbitrary-precision algorithm. All paths return the same result format. Their answers may differ within tolerance.

## Verified iterative refinement

When the first proposal fails or the requested tolerance is tight, the solver can propose a vector on a 2⁻⁹⁶ grid. It computes a higher-precision residual estimate and solves one correction using the same LU factors as the initial 96-place proposal. An independent [exact residual check](proof/src/Solver/Refine.antt) verifies the corrected vector against the original equations. The checker also requires proof of uniqueness by diagonal dominance or modular elimination. These checks cover both tolerance interfaces.

The refinement path is available at every positive dimension for absolute tolerances of at least 2⁻⁷⁸. Nonzero matrix and right-hand-side entries must have magnitudes in [2⁻²⁸, 2³²) for this route. Every unsupported case or failed check can continue to exact elimination.

The [dynamic workspace measurements](bench/DIMENSIONS.md) cover systems through 1024×1024. Smaller inputs can now use the 96-place certificate too. The general interface may return a different qualifying vector or scale on 1×1 through 3×3 inputs.

## General solves with arbitrary precision

When neither proposal yields a certified result, the solver uses exact integer elimination. It cancels a previous pivot factor only when it divides the entire reduced row, including the right-hand side. During back-substitution it reuses the existing denominator whenever the next coordinate permits exact division. These checks keep many intermediate integers small.

The [earlier general-path benchmarks](bench/GENERAL.md) isolate improvements to exact elimination before iterative refinement was introduced.

## Correctness proof

The [specification](specs/SPECIFICATION.md) is independent of the algorithm. The standalone binary needs no Python interpreter, reference solver or proof checker at runtime.

1. The total Rattle function [`exact::solve_square`](native/src/lib.rt#L1319) takes a linked list of rows and a tolerance word. Each row has a list of coefficient words and a right-hand-side word. The [contract](proof/src/Solver/Square.antt#L81) requires the proper status for invalid input, n coordinates on success, exact identity answers, and a qualifying answer on every valid uniquely solvable positive-tolerance input. [Contract.post_to_target](proof/src/Solver/Contract.antt#L97) derives the original ISP obligations from totality and the postcondition on every outcome.
2. [FastProof.certified](proof/src/Solver/FastProof.antt#L189) proves the contract for any candidate accepted by the native checker. [Refine.absolute](proof/src/Solver/Refine.antt#L136) proves the corresponding result for a candidate accepted after iterative refinement. [FastGrid](proof/src/Solver/FastGrid.antt) bounds truncation. [Dominance](proof/src/Solver/Dominance.antt) and [RankProof](proof/src/Solver/RankProof.antt) justify the two sufficient tests for uniqueness.
3. For the exact fallback, [SquareInputs](proof/src/Solver/SquareInputs.antt) connects the shape checks, IEEE values and the integer equations. [Elim](proof/src/Solver/Elim.antt) defines the arithmetic steps. [Gaussian.gaussian](proof/src/Solver/Gaussian.antt#L457) proves that exact row normalization and pivoting preserve equations, elimination and back-substitution recover the unique root, and rank deficiency provides a nonzero null vector.
4. [SquareProof.verified](proof/src/Solver/SquareProof.antt#L185) proves that the actual signed digits and scale meet the bound on the original data. [The native proof](native/proofs/Lib.antt#L51) applies the result theorems to the compiler-generated obligations of the native implementation, including its [termination measures](native/proofs/Invariants.antt). The [specialized 2×2 proof](proof/src/Solver/Native.antt) continues to verify the original entry point.
5. The total Rattle function `exact::solve_square_relative` takes two tolerance words. [Relative.Final](proof/src/Solver/Relative.antt) requires both bounds and positive-tolerance completeness. The [fast proof](proof/src/Solver/RelativeFast.antt), [refinement proof](proof/src/Solver/Refine.antt) and [exact proof](proof/src/Solver/RelativeProof.antt) cover the three branches of the same native solver.
6. The functional guarantee begins at the binary64 words in the typed input and ends at the typed outcome. [Command-line parsing and printing](solver/src/main.rt), OS I/O and physical resource limits are outside that proof. The [pinned Rattle trust assumptions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) apply.

The numerical function has no fixed dimension or precision cutoff. The dense proposal buffers require quadratic storage. Memory, recursion depth and runtime remain practical limits, especially if exact elimination needs large intermediate integers. Use `--stdin` to avoid the host's command-line length limit.

See the [earlier performance comparison with MATLAB and SciPy](bench/REFINEMENT.md) for timings, exact residuals and reproduction instructions.

## Independent checks

`make paper` runs `make verify` followed by [`python3 -B checks/check-solver.py`](checks/check-solver.py). The replay compares the executable byte for byte with the Rattle verdict, rechecks the solver library and [Figure 2 proof](checks/ISPWithdrawal.antt#L139), runs both orderings of the 64 equations and the smaller examples, and audits the archived measurements. It requires neither MATLAB nor SciPy. The Figure 2 proof constructs a variant that satisfies the relaxed contract but violates exactness at zero.

[General solver tests](checks/square.py) isolate the executable, solve the same systems using rational Gauss-Jordan elimination and recompute residuals exactly. Run `make test` for both interfaces.

The following optional commands apply to the specialized 2×2 solver.

```bash
python3 scripts/solve.py -- 2 1 1 -1 1 2 1e-9
python3 scripts/solve.py --reference -- 2 1 1 -1 1 2 1e-9
```

The first command cross-checks the executable against a separate constructive [AnTT solver](proof/src/Solver/Solve.antt). The second evaluates that solver directly. The [word interface](proof/src/Solver/Interface.antt) proves the round trip for the exact result. Add `--certificate FILE` before the two dashes to save checked declarations for a particular example. The Python harness also computes the residual with exact fractions. It rejects a nonzero decimal that rounds to zero on input. These checks are useful for comparison and debugging. The native proof is independent of them.

## Run in Ubuntu / WSL

Use the Linux filesystem and a checkout that preserves symlinks. The host needs x86-64 Linux with AVX2, Bash, GNU Make, GCC, libc headers, Git, curl, Python 3.10+ and rustup. On Ubuntu the system packages are available through `apt install build-essential git curl python3`. Rustup should be on PATH.

| Command | What it checks or prepares |
|---|---|
| `make setup` | Fetch the pinned sources and checksum-verified Bazelisk. Install the upstream Rust nightly and musl target via rustup. |
| `make bootstrap` | Run the upstream compiler bootstrap once, including the stage 4 and 5 comparison. |
| `make status` | Show the end of the bootstrap log and which executables exist. |
| `make host` | Check the current x86 floating-point environment and sample results in a separate C process. |
| `make spec` | Type-check the solver specification, implementation and proofs without a proof cache. |
| `make proof` | Recheck the AnTT development without a proof cache. Available after bootstrap stage 0. |
| `make libraries` | Recheck upstream IEEE hardware cases and the complete RattleFloats proof library. |
| `make check` | Run both host and AnTT checks. |
| `make analyze` | Resolve the Bazel module and target graph. This runs no proofs. |
| `make solver` | Build the native Rattle solver after bootstrap. |
| `make demo` | Build and run the 3×3 pivoting example and the 2×2 one-third example. |
| `make test` | Run both isolated executable suites, AnTT cross-checks and exact rational comparisons. |
| `make verify` | Run host checks, solver proofs, Rattle builds for the solver and reduction library, and the solver tests. |
| `make paper` | Run `make verify` and the [paper-specific checks](#independent-checks), including Figure 2 and the archived results. |

For a fresh checkout, run `make bootstrap && make paper`. Follow a running build with `tail -f .tools/bootstrap.log`. Avoid starting a second bootstrap during a build. The upstream script clears its stage directories when restarted. The [upstream instructions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) estimate 4–6 hours on 12 cores with 32 GiB. The default here limits stage 1 to two jobs and Bazel to two concurrent actions. Later bootstrap stages manage their own concurrency. Memory and time requirements can still be substantial.

Tools live under `.tools/` with project commands in `.tools/bin`. For direct use in the current shell run `export PATH="$PWD/.tools/bin:$PATH"`. The project uses [the initial Rattle release](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56), Rust nightly 2026-08-15, Bazelisk 1.31.0 and Bazel 9.3.1. The Rust nightly is selected by the upstream toolchain file. No global default change is required.

## Floating-point environment checks

The working choice is binary64 with nearest-even rounding, gradual underflow and separate rounded operations. In the C diagnostic, fast math and contraction are disabled. It checks the initial MXCSR control bits, signed zero, ties in both directions, subnormals, infinity, NaN and an explicit fused operation. It never changes the machine's default mode. Rattle's operator semantics come from its own IEEE model. GCC flags affect only the diagnostic.

* [Modes](proof/src/Modes.antt) gives concrete IEEE model statements, including a case where separate multiply and add produce zero while a fused operation gives −2⁻⁵⁴.
* [Bounds](proof/src/Bounds.antt) uses the upstream rational interpretation of finite floats. For a single addition or multiplication with finite inputs and an exact result q in the finite range, the result is finite and its absolute error is at most **2⁻⁵³ |q| + 2⁻¹⁰⁷⁵**. The last term allows subnormal rounding. This is a per-operation bound. The optimized solvers use binary64 for proposals and integer arithmetic for certification. The fast path explicitly allows for truncation in its residual check.
* [The Rattle kernel](kernel/src/lib.rt) specifies the right-associated sum. Its [contract definitions](kernel/specs/Lib.antt) are also mounted as `FV.Reduction` through a symlink. The caller must exclude a NaN at both additions. Infinity can still be a valid result. The one-step finite bounds have stronger hypotheses.
* [Inquiry](proof/src/Inquiry.antt) separates an implementation question from a question about every implementation. See [the ISP record](specs/ISP.md).

AnTT checks the model using its fast kernel and native natural-number extension. The C diagnostic is an independent environment check. This research preview has a [documented trust boundary](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md), including the front end and proof checker. The project adds no axioms or proof exemptions.

## Citation and license

Please cite [the paper](paper/ISP.pdf) when using this artifact. [CITATION.cff](CITATION.cff) contains the citation and the software version. The `v1.0` tag identifies the artifact accompanying the manuscript.

The solver, proofs, examples, and supporting scripts are available under the [MIT License](LICENSE). The software license excludes the paper (© 2026 Yuxiang Peng).
