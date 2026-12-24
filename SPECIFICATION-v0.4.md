# Linear solver · revision 0.4

## Chosen accuracy requirement

The caller supplies the system and an **absolute tolerance** ε for this call. For every **Solved** result, substitute the returned vector into each original equation. The largest absolute discrepancy must be **at most ε**. Equality passes. The solver cannot increase ε or scale it by the size of the input or answer.

The comparison uses the exact mathematical values of the stored binary64 inputs and the returned variable-precision binary vector. A residual that merely rounds to zero during a floating-point check is insufficient. The bound concerns the equations. The error in an individual unknown can still be large when the system is sensitive.

## Proposed interface

Start with two equations and two unknowns. The model also supports other square sizes. Dimensions agree by construction. The draft uses a finite, nonnegative binary64 tolerance, including subnormals. Both signs of zero request an exact solution.

| Report | Meaning |
|---|---|
| **Solved** | The system has a unique exact solution. The returned vector is finite and meets the caller's absolute tolerance. |
| **Invalid input** | The system is empty, data are nonfinite, or the tolerance is negative or nonfinite. |
| **Singular** | A nonzero vector in the matrix's null space establishes genuine singularity. A small computed pivot alone is insufficient. |
| **Inconclusive** | The request is valid, but the solver supplies no certified vector. This makes no claim about singularity. |

Only **Solved** carries a vector. For valid tolerances, the earlier requirements for termination, safety, arithmetic, input reporting, singularity, abstention, sound results and exact answers on the identity matrix remain in the draft. For invalid tolerances, every call must return **Invalid input**.

## When is a solution mandatory?

**Every positive tolerance.** For every valid, uniquely solvable system and every finite binary64 tolerance greater than zero, every execution must return **Solved** with a vector meeting the requested bound. This includes the smallest positive binary64 number, 2⁻¹⁰⁷⁴. A failed numerical check or exhaustion of an internal precision limit cannot justify **Inconclusive** on these requests.

**Zero tolerance.** The draft keeps both signs of zero valid. Any **Solved** result must have exactly zero residual. The solver may return **Inconclusive** even if an exact answer exists, subject to the identity rule below. The interface needs no separate fraction output.

**Identity matrix.** Return the right-hand side exactly for every valid tolerance, including zero.

## How the output supports completeness

The draft keeps the inputs in binary64 and lets the returned vector use as many binary digits as needed, with a shared power-of-two scale. The caller receives that precision. Rounding the answer back to binary64 can lose the guarantee.

AnTT checked that a qualifying finite binary vector exists at every positive tolerance for every valid uniquely solvable system in the model, in any dimension. The proof starts from the exact solution and bounds the effect of rounding each entry on every equation.

### A checked example

For **3x = 1 and y = 0**, take y = 0. The exact x is 1/3.

| Caller tolerance | Required behavior |
|---|---|
| 2⁻⁵⁴ | Return a solution. The nearest binary64 value works. |
| 2⁻⁵⁶ | Return a solution. No binary64 answer qualifies. With 55 significant bits, x = 24019198012642645 × 2⁻⁵⁶ gives residual exactly 2⁻⁵⁶. |
| 0 | No finite binary expansion equals 1/3. The solver may return **Inconclusive**. |

## Implementation evidence

The [standalone Rattle function](native/src/lib.rt) is verified against the [all-input contract](proof/src/Solver/Native.antt). It computes the determinant exactly, handles validation and singularity, chooses a shared scale, and returns the integers themselves. For a nonsingular system it returns the right-hand side exactly whenever that vector is already a solution. Otherwise it reports **Inconclusive** at zero tolerance. The numerical proof covers binary64 inputs through the typed result under Rattle's runtime assumptions. Terminal I/O and resource bounds are described in the [README](README.md).

The [ISP record](ISP.md) preserves the synthesis history, including the [previous draft](SPECIFICATION-v0.3.md) and the independent [AnTT implementation](proof/src/Solver/Solve.antt).
