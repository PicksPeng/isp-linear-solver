# Linear solver · revision 0.7

## Chosen accuracy requirement

The caller supplies an absolute tolerance `atol` and may also supply a relative tolerance `rtol`. For every **Solved** result, substitute the returned vector into the original equations. Write R = ‖Ax − b‖∞ for the largest absolute discrepancy across equations. Let M = ‖A‖∞ be the largest sum of absolute values in any one row and B = ‖b‖∞ the largest absolute right-hand-side entry. Both depend only on the input.

* Always require **R ≤ atol**.
* With `rtol` also require **R ≤ rtol × (M + B)**.
* With `rtol` and B = 0, independently require **R = 0**.

All applicable requirements hold simultaneously. Equality passes. For B > 0 the effective limit is min(atol, rtol × (M + B)). A tiny nonzero B can therefore permit the zero vector if the residual fits both allowances. At B = 0 the retained exactness rule takes precedence, even if M is large. Omitting `rtol` preserves the [absolute-only contract](archive/v0.5.md).

The comparison uses the exact mathematical values of the stored binary64 inputs and the returned variable-precision binary vector. A residual that merely rounds to zero during a floating-point check is insufficient. The bound concerns the equations. The error in an individual unknown can still be large when the system is sensitive.

## Square interface

For any positive integer n, take n equations in n unknowns. Each of the n rows contains n binary64 coefficients and one binary64 right-hand side. A successful answer contains exactly n signed integers and one shared nonnegative binary scale k. Component i denotes its signed integer multiplied by 2⁻ᵏ. Each supplied tolerance is a finite, nonnegative binary64 value, including subnormals. Both signs of zero request an exact solution.

| Report | Meaning |
|---|---|
| **Solved** | The system has a unique exact solution. The returned vector is finite and meets every supplied bound. |
| **Invalid input** | The system is empty or has incorrect row lengths, data are nonfinite, or either supplied tolerance is negative or nonfinite. |
| **Singular** | A nonzero vector in the matrix's null space establishes genuine singularity. A small computed pivot alone is insufficient. |
| **Inconclusive** | The request is valid, but the solver supplies no certified vector. This makes no claim about singularity. |

Only **Solved** carries a vector. For valid tolerances, the earlier requirements for termination, safety, arithmetic, input reporting, singularity, abstention, sound results and exact answers on the identity matrix remain in force. For invalid tolerances, every call must return **Invalid input**.

## Retained requirement for future versions

**Zero right-hand side.** With the relative bound active and every entry of b equal to zero, every successful answer must have zero residual and every returned coordinate must be exactly zero. For a valid nonsingular system and two positive tolerances, the solver must return this answer, regardless of conditioning. This includes signed input zeros. The singularity and zero-tolerance rules remain in force.

The [zero_answer and zero_required theorems](../proof/src/Solver/RelativeProof.antt) derive this requirement directly from the two-bound contract. Future revisions must preserve it even if the algorithm, precision or formula for combining tolerances changes.

## When is a solution mandatory?

**Positive tolerances.** For every valid, uniquely solvable system with all supplied tolerances strictly positive, every execution must return **Solved** with a vector meeting all requested bounds. This covers the smallest positive binary64 tolerance, 2⁻¹⁰⁷⁴, and B = 0, where the unique solution is the zero vector. A failed numerical check or exhaustion of an internal precision limit cannot justify **Inconclusive** on these requests.

**Zero tolerance.** The interface keeps both signs of zero valid. If either supplied tolerance is zero, every **Solved** result must have exactly zero residual. The solver may return **Inconclusive** even if an exact answer exists, subject to the identity rule below. The interface needs no separate fraction output.

**Identity matrix.** Return the right-hand side exactly for every valid tolerance, including zero.

## How the output supports completeness

The interface keeps the inputs in binary64 and lets the returned vector use as many binary digits as needed, with a shared power-of-two scale. The caller receives that precision. Rounding the answer back to binary64 can lose the guarantee.

AnTT checked that a qualifying finite binary vector exists at every positive tolerance for every valid uniquely solvable system in the model, in any dimension. The proof starts from the exact solution and bounds the effect of rounding each entry on every equation.

With two positive tolerances and B > 0 the effective allowance is positive even if it is too small to represent in binary64. The fallback sums magnitudes and computes the two norms in units of 2⁻¹⁰⁷⁴. It compares the allowances in units of 2⁻²¹⁴⁸. Arbitrary-length integers preserve the exact result even when an intermediate sum exceeds binary64 range. If B = 0, the exact solution is available directly on a nonsingular system.

### A checked example

For **3x = 1 and y = 0**, take y = 0. The exact x is 1/3. Here M = 3 and B = 1. The table uses the effective limit min(atol, 4 × rtol) when both tolerances are present.

| Effective limit | Required behavior |
|---|---|
| 2⁻⁵⁴ | Return a solution. The nearest binary64 value works. |
| 2⁻⁵⁶ | Return a solution. No binary64 answer qualifies. With 55 significant bits, x = 24019198012642645 × 2⁻⁵⁶ gives residual exactly 2⁻⁵⁶. |
| 0 | No finite binary expansion equals 1/3. The solver may return **Inconclusive**. |

## Implementation evidence

The [native Rattle solver](../native/src/lib.rt) implements the [general contract](../proof/src/Solver/Square.antt). [The exact solver proof](../proof/src/Solver/SquareProof.antt) covers binary64 input rows through the returned status, scale and vector. The [fast-path proof](../proof/src/Solver/FastProof.antt) establishes the same contract from a checked candidate, including shape, validity, uniqueness and an absolute residual bound on the original data. [Refine](../proof/src/Solver/Refine.antt) establishes both interfaces for a 96-place dyadic candidate by checking the exact residual and uniqueness on the original data. When neither candidate is certified, the exact solver checks shape and validity, solves by exact elimination and uses the original equations to set the rounding budget. On a nonsingular system, it copies the right-hand side whenever that vector is already a solution. Otherwise a request for zero tolerance results in **Inconclusive**.

The [two-tolerance contract](../proof/src/Solver/Relative.antt) covers the entire native `solve_square_relative` function. [RelativeBounds](../proof/src/Solver/RelativeBounds.antt) proves both input norms, the two inequalities and the independent homogeneous requirement. [RelativeFast](../proof/src/Solver/RelativeFast.antt) establishes that the selected fast threshold fits both limits. [RelativeProof](../proof/src/Solver/RelativeProof.antt) proves the exact fallback and handles a zero right-hand side without dividing by its norm. [Native return proofs](../native/proofs/Lib.antt) connect all three routes to the compiler obligations.

The [ISP record](ISP.md) documents the synthesis and preserves [revision 0.6](archive/v0.6.md). The [README](../README.md) describes the separate 2×2 interface, runtime assumptions and terminal I/O boundary.
