# Linear solver · proposal 0.1

**For discussion.** The user requested a small, formally correct linear solver and an ISP workflow. The assistant proposed the choices below. No numerical threshold, algorithm or solver clause has been approved or retained. The definitions type-check. The [tolerance inquiry](ISP.md) checks the fixed bound and records a gap for stricter caller requests. Whether all ten proposed clauses can hold together is an open question.

## What would the caller see?

Give the solver a square system of equations and one right-hand side. The proposed first case has **two equations and two unknowns**. The model allows other sizes. A vector, when returned, contains one binary64 number per unknown.

| Report | What a caller may conclude |
|---|---|
| **Solved** | The stored system has a unique mathematical solution. The finite answer passes the accuracy test below. |
| **Singular** | The coefficient matrix is genuinely singular. The equations could be inconsistent or have many solutions. |
| **Invalid input** | The system is empty or a number is outside the finite binary64 input domain, including NaN and infinity. |
| **Inconclusive** | The input is valid. The solver offers no solution and makes no claim about singularity. |

Only **Solved** carries a vector. The dimensions are fixed by the interface, so ragged arrays and inconsistent lengths are outside this model. The specification concerns the numbers actually supplied, including subnormals and signed zeros. It makes no assumptions about the accuracy of measurements before input.

## The ten proposed requirements

Each name can be discussed, revised or retained independently.

| Name | Proposed guarantee | Why include it? |
|---|---|---|
| Total | Every call has an outcome and no execution runs forever. | A solver cannot ignore difficult inputs. |
| Safe | No execution faults or panics. | A crash cannot count as a legitimate refusal. |
| Arithmetic | No execution divides by zero, performs an invalid floating operation or produces a nonfinite arithmetic result. | A later finite answer must not hide an arithmetic failure. Ordinary rounding and gradual underflow are allowed. |
| InvalidData | Report invalid input exactly for data outside the domain. | Keep input errors distinct from numerical difficulty. |
| HonestSingular | A singularity report requires a valid input and an exact nonzero vector that the matrix maps to zero. | A small or zero computed pivot alone is insufficient. The witness belongs in the proof. |
| HonestAbstention | Only valid inputs may receive an inconclusive report. | Preserve a useful input diagnostic. |
| SoundResult | Success requires valid inputs, a unique exact solution and a finite, representable output. | A small equation error alone cannot establish uniqueness. |
| Residual | Every answer meets the scaled equation-error test below. | Judge the result independently of the chosen algorithm. |
| SmallCoverage | Always solve uniquely solvable systems when every coefficient and right-hand-side entry is an integer from −8 through 8. | Exclude blanket refusal and include systems requiring care with a zero first coefficient. |
| IdentityExact | When the matrix is the identity, always return the right-hand side exactly in numerical value, for every finite magnitude. | Exercise the full range, including very small inputs. Either sign of zero is acceptable. |

The two coverage clauses require **every** possible execution on those inputs to succeed. Elsewhere, the draft permits an inconclusive report even when a good answer exists. This is deliberate room for review.

### What counts as accurate?

Substitute the proposed vector into the **original** equations using exact arithmetic on the binary64 values. Measure the largest absolute discrepancy across equations. Its limit is about **8.88 × 10⁻¹⁶** times the scale of the system and answer.

The scale is the largest absolute row sum of the matrix times the largest absolute answer component, plus the largest absolute right-hand-side entry. The exact multiplier is eight binary64 units of roundoff, or 2⁻⁵⁰. A scale of zero requires zero discrepancy. This proposed threshold is independent of the solver. It does not by itself promise a particular number of correct digits in each unknown.

## Two cases for review

**A zero first coefficient.** In the equations *y = 2* and *x + y = 5*, the coefficient of *x* in the first equation is zero. Should carrying this kind of case through to an answer remain obligatory if we later relax coverage of small integers? The formal inquiry compares two hypothetical histories, deriving that guarantee and retaining it independently.

**A weakly scaled equation.** Consider *x = 0* and *2⁻⁶⁰ y = 0*. The exact solution is *(0, 0)*. The answer *(0, 1)* misses the second unknown by one while disturbing its equation by only 2⁻⁶⁰. The formal inquiry asks whether any solver satisfying the entire draft can return that vector. Two separate decisions are available here. Should every uniquely solvable system with a zero right-hand side receive an answer? When it receives one, must the answer be exactly zero?

## Eleven further guarantees to investigate

These candidates are outside the draft. Some may already follow from it or may be incompatible with other choices.

| Name | Question for review |
|---|---|
| ZeroCoverage | Must a uniquely solvable system with a zero right-hand side always get an answer? |
| ZeroOnSuccess | In that case, must any answer be exactly zero? |
| LeadingZeroCoverage | Should the small, uniquely solvable systems with a zero top-left entry keep their own coverage guarantee? |
| Rowwise | Should each equation meet a tolerance based only on its own terms and right-hand side? |
| Forward | Should the largest error in the unknowns be at most 2⁻⁵⁰ times the largest exact solution magnitude? |
| Backward | Must the answer solve a nearby system exactly, allowing separate relative changes of at most 2⁻⁵⁰ to the matrix and right-hand side in their respective norms? |
| CorrectRounding | Must each component be the nearest binary64 rounding of the exact solution, with ties to even and exact zero rounded to positive zero? |
| SolveWhenPossible | Must the solver succeed on every unique system for which some finite vector passes the residual test? |
| DetectSingular | Must every valid singular system be identified, even when an inconclusive result would be easier? |
| Repeatable | Must identical inputs always produce the same report and bitwise-identical output? |
| RowOrder | Must reordering equations preserve the set of possible reports and output bit patterns? |

## Review state

The [ISP record](ISP.md) tracks the draft and its open questions. An answer about a particular build and a guarantee about all conforming builds are separate claims. A consequence becomes an independent requirement only after an explicit retention decision. No solver has been synthesized or verified.
