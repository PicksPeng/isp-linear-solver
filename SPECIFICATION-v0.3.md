# Linear solver · revision 0.3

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

**Completeness is the target.** For every valid request with a unique solution, every execution must return a qualifying vector whenever the output format can represent one. This includes zero tolerance when the exact answer is representable. For identity matrices the solver must still return the right-hand side exactly.

The current interface returns binary64. With this interface, a solver may report **Inconclusive** on a valid uniquely solvable system only if no finite binary64 vector meets the tolerance. Increasing the precision of intermediate calculations alone cannot remove that limitation.

## Proposal for a wider answer

Keep the input format and absolute tolerance. Allow the returned vector to use as many binary digits as needed, with a common power-of-two scale. The caller must receive that precision. Converting the answer back to binary64 can lose the guarantee.

**Positive tolerance.** AnTT checked that a qualifying finite binary vector exists for every valid uniquely solvable system in the model, in any dimension. With this output format, completeness would require success on every such request. The proof starts from the exact solution and bounds the effect of rounding each entry on every equation.

**Zero tolerance.** Even a very long finite binary expansion cannot equal one third. To guarantee every uniquely solvable request including zero, we propose allowing exact fractions for that case. With binary answers alone, completeness at zero would still depend on exact representability.

### A checked example

For **3x = 1 and y = 0**, take y = 0. The exact x is 1/3.

| Caller tolerance | Binary64 answer | Wider binary answer |
|---|---|---|
| 2⁻⁵⁴ | The nearest binary64 value works. | The same value works. |
| 2⁻⁵⁶ | No binary64 answer qualifies. | With 55 significant bits, x = 24019198012642645 × 2⁻⁵⁶ gives residual exactly 2⁻⁵⁶. |

The [ISP record](ISP.md) tracks the [previous draft](SPECIFICATION-v0.2.md), the completeness target and the proposed output change. These results establish which answers exist. A solver still needs a proof that it finds and certifies them, terminates and stays within its stated resource limits.
