# Linear solver · revision 0.2

## Chosen accuracy requirement

The caller supplies the system and an **absolute tolerance** ε for this call. For every **Solved** result, substitute the returned vector into each original equation. The largest absolute discrepancy must be **at most ε**. Equality passes. The solver cannot increase ε or scale it by the size of the input or answer.

The comparison uses the exact mathematical values of the stored binary64 inputs and outputs. A residual that merely rounds to zero during a floating-point check is insufficient. The bound concerns the equations. The error in an individual unknown can still be large when the system is sensitive.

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

The accuracy requirement above is independent of coverage. Here is the proposed coverage for the first demo, pending review.

* **Identity matrix.** Return the right-hand side exactly for every valid request.
* **Small integers.** If every coefficient and right-hand-side entry is an integer from −8 through 8, the system has a unique solution, and some finite binary64 vector meets ε, every execution must return a qualifying vector.
* **Other systems.** The draft permits **Inconclusive** even if an acceptable vector exists. A stronger candidate would require success on every uniquely solvable system whenever any finite binary64 vector meets ε.

### Why the feasibility condition matters

For **3x = 1 and y = 0**, the exact solution is (1/3, 0). One third cannot be stored exactly in binary64. AnTT checked both cases below.

| Caller tolerance | Consequence |
|---|---|
| 2⁻⁵⁴ (about 5.55 × 10⁻¹⁷) | Rounding one third to its nearest binary64 value and returning zero for y meets the limit. The proposed small-integer rule requires success. |
| 2⁻⁵⁶ (about 1.39 × 10⁻¹⁷) | No finite binary64 vector meets the limit. Reporting **Solved** would violate the accuracy requirement. |

The [ISP record](ISP.md) separates the user decision from proposed coverage and checked evidence. The [previous draft](SPECIFICATION-v0.1.md) preserves the earlier scaled criterion and review questions. The new obligations and examples have been checked at the specification level. Solver synthesis and verification remain open.
