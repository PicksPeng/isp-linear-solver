# Developing the linear solver

*An edited reconstruction of the conversations behind Section 3 of [Interactive Specification Programming](../paper/ISP.pdf). The opening exchange comes from a separate planning discussion. For the solver, the programmer worked with GPT-6.3 Astra in Codex at High reasoning effort.*

*We lightly edited the programmer’s questions, incorporated choices made through menus, and condensed Codex’s replies. We omitted setup, progress reports, and build logs. We added the links and editorial notes later. The [specification history](ISP.md) records the changes in detail.*

[First draft](#the-first-draft) · [Precision](#the-precision-of-the-answer) · [Verification](#the-proof-and-the-executable) · [Performance](#ordinary-cases) · [Two branches](#one-question-two-branches) · [Larger systems](#larger-systems)

## A change in the order of the equations

> **Programmer** Can you describe the 64×64 case again?

**Codex** Put ones on the diagonal, −1 below it, and zeros above it. Now fill the last column with ones. For each equation, set the right-hand side to the sum of that row. You can see the solution by inspection. Every unknown is 1.

In our runs, MATLAB and SciPy both returned zeros for components 54 through 63. Substitute the answers back into the equations and the largest absolute discrepancy, or *residual*, is 10.

Exchange the first two equations and run the same solvers again. This time both get all 64 entries right.

*The [MATLAB and SciPy examples](../examples/) run both orderings of this system.*

## The first draft

> **Programmer** We’ll build a small linear system solver in Rattle, with formal correctness. We should discuss it first.
>
> Let’s do it the ISP way. We should first write the specifications, then synthesize the corresponding programs and proofs. I don’t really know the formal syntax, so you don’t need to show me the details. We’ll keep our discussions at a high level while you maintain the formal specifications.

**Codex** I’ve written [21 clauses](archive/v0.1.md) for square systems *Ax = b*. I suggest starting with two equations in two unknowns and using double precision for both inputs and outputs. I’ve put ten clauses in the [first draft](../proof/src/Solver/Review.antt#L47-L52) and left eleven others for us to investigate. You haven’t committed to any of them yet.

For instance, how much do you care about the accuracy of each unknown? Take the equations `x = 0` and `2⁻⁶⁰ y = 0`. The answer `(0, 1)` has a tiny residual, but it gets *y* wrong by one.

> **Programmer** I’d like the solver to consistently produce solutions with small residuals, with a tolerance I supply as an input. Is that guaranteed in the current specification?

**Codex** Only partly. I fixed the tolerance myself and scaled it by the size of the system and the answer. Take `x = 16` and `x + y = 16`. The answer `(16, 2⁻⁴⁵)` [passes my test](../proof/src/Solver/Tolerance.antt#L72-L82), even though `(16, 0)` solves both equations exactly. The draft would also let the solver report `Inconclusive` here.

Should we bound the residual directly, scale it by the right-hand side, or take the matrix and the solution into account as well? I’d suggest the third.

> **Programmer** Let’s start with the absolute residual.

**Codex** In [revision 0.2](archive/v0.2.md), each equation must now hold to within the tolerance you supply. I’d also promised that the solver would always succeed on uniquely solvable systems with small integer entries. We can’t keep both promises with doubles.

Take **3x = 1, y = 0**. The nearest double to one third gives an exact residual of 2⁻⁵⁴. If you multiply that double by 3 on your machine, you may see exactly 1. The multiplication rounds away the discrepancy. Ask for a tolerance of 2⁻⁵⁶ and [no pair of doubles qualifies](../proof/src/Solver/AbsoluteChecks.antt#L99-L116).

When an acceptable answer *does* exist, should the solver always have to find one?

## The precision of the answer

> **Programmer** We should aim for completeness. Can we use dynamic precision floating-point numbers in the implementation to make it complete?

**Codex** Yes, provided you get to keep the extra digits. If I round the answer back to double before returning it, we’re stuck on the same equation.

I’ve [proved](../proof/src/Solver/Precision.antt#L132-L135) that for any valid square system with a unique solution and any positive tolerance, some finite binary answer will do. At zero tolerance we’d need a way to return one third exactly. We could [allow fractions](archive/v0.3.md) for that case.

> **Programmer** Cool. We can require the tolerance to be positive for completeness.

**Codex** I’ve made that change in [revision 0.4](archive/v0.4.md). For a valid system with a unique solution, a positive tolerance now [requires an answer](../proof/src/Solver/Positive.antt#L70-L74). Zero is still a legal request. The solver can generally decline it, but any answer it gives must be exact.

> **Programmer** I suppose we’re using a new representation of floating-point numbers here. What’s the concrete representation?

**Codex** One signed integer per unknown, with a shared power of two. For example,

```text
2⁻⁴ × (24, −12, 5) = (1.5, −0.75, 0.3125).
```

The integers can grow as long as needed. The inputs and the tolerance are still doubles.

## The proof and the executable

> **Programmer** Great. This is the tolerance I’d like to use. The next step is to synthesize the program and the proofs.

**Codex** I’ve built a 2×2 solver. It computes the solution exactly, then chooses enough binary digits to meet the tolerance. On `3x = 1, y = 0` at 2⁻⁵⁶, I got a residual of 2⁻⁵⁸.

There’s a gap. The proof for all inputs covers the [reference program in AnTT](../proof/src/Solver/Solve.antt). The standalone Rattle program has its own arithmetic. So far I’ve checked its answers individually.

> **Programmer** Do you mean the proof is for a different implementation from the program we run? We should make sure the whole program that solves the linear system is correctly specified and proved correct.

**Codex** We could run the proved reference program directly, or verify the standalone Rattle implementation, including its multiword arithmetic. Which do you want?

> **Programmer** Require the standalone Rattle solver itself to have the all-input proof.

**Codex** I’ve now proved the [2×2 result](../proof/src/Solver/Native.antt#L170-L174) and [used it to verify](../native/proofs/Lib.antt#L43-L47) the [standalone Rattle function](../native/src/lib.rt#L432-L436). The proof runs from the typed inputs to the returned result. Parsing the command line and printing the answer are outside it.

> **Programmer** Great. Can you generalize this to *n* dimensions?

**Codex** The [new interface](archive/v0.5.md) accepts any positive dimension. The [Rattle solver](../native/src/lib.rt#L1319) uses [Gaussian elimination](../proof/src/Solver/Gaussian.antt#L457-L458) with exact arithmetic. The [proof for square systems](../proof/src/Solver/SquareProof.antt#L185-L186) gives us the same accuracy and completeness guarantees.

## Ordinary cases

> **Programmer** How efficient is our implementation? How does it compare to typical implementations in MATLAB or SciPy?

**Codex** On the [first 10×10 fractional sample](../bench/BASELINE.md), the median was **2.32 seconds** for Rattle, **1.15 microseconds** for MATLAB and **17.86 microseconds** for SciPy. All three met the 10⁻¹² threshold.

> **Programmer** Can we optimize those “average cases” while maintaining formal correctness? We don’t need to be as fast as they are. Maybe we can get within the same order of magnitude for cases that don’t require high precision.

**Codex** I now use fixed precision to propose an answer. Before returning it, the solver [checks](../proof/src/Solver/FastProof.antt#L189) that the system has a unique solution and that the answer meets the tolerance on the original equations. If either check fails, we still have the exact solver. On [the same sample](../bench/README.md), the median fell to **5.49 microseconds**.

## A second tolerance

> **Programmer** OK. Let’s tentatively use this implementation. Can we add a relative tolerance using the second criterion you suggested earlier? Then both tolerances can control the error at the same time.

**Codex** Should both bounds hold? And do you want to scale the relative bound by the right-hand side alone?

> **Programmer** Require both bounds, with relative error scaled by ‖b‖∞ alone.

**Codex** In [revision 0.6](archive/v0.6.md), the residual must be at most `atol` and at most `rtol` times the largest absolute entry of *b*. Say you set `atol` to 10⁻⁸ and `rtol` to 10⁻¹⁰. If the largest absolute entry is 0.001, the second bound brings the limit down to about 10⁻¹³.

> **Programmer** In this case, if the right-hand side *b* is zero, then we should have a zero error output, right?

**Codex** Yes. Whatever positive relative tolerance you choose, multiplying it by zero gives zero. If the matrix is nonsingular and both tolerances are positive, the solver has to return the zero vector exactly, even if the system is ill-conditioned.

## One question, two branches

*Here the conversation forked. Both branches start from the answer above. In Figure 2 of the paper, the original conversation is on the right and the alternate one on the left.*

### Original conversation

> **Programmer** OK. We’ll retain this property in future versions.

**Codex** I’ve recorded it as a separate requirement and added a proof and regression tests. The solver already satisfies it.

> **Programmer** This second criterion is probably too strict for small *b*. We should use a scale that combines *A* and *b*.

**Codex** The formula I suggested earlier was ‖A‖∞‖x‖∞ + ‖b‖∞. That can still be very small when both *x* and *b* are small. Which scale do you want?

> **Programmer** Use the earlier formula, ‖A‖∞‖x‖∞ + ‖b‖∞.
>
> Oh, I meant **‖A‖∞ + ‖b‖∞**, with respect to the input size.

**Codex** I’ve implemented and verified [revision 0.7](SPECIFICATION.md). The scale now depends only on the inputs. We add the largest absolute row sum of *A* to the largest absolute entry of *b*. The absolute bound still applies.

With the new scale, the relative bound can be positive even when *b* is zero. The [separate clause](../proof/src/Solver/Relative.antt#L17-L27) now [guarantees the zero answer](../proof/src/Solver/RelativeProof.antt#L155-L178).

### Alternate conversation

> **Programmer** Let’s relax the relative tolerance criterion to one that’s relative to ‖A‖∞ + ‖b‖∞. What specification would you propose?

**Codex** I’d keep the absolute bound and use your new scale for the relative one. There’s one more requirement worth considering.

Take `A = 2I`, `b = 0` and both tolerances equal to 10⁻⁶. On paper, the answer (10⁻⁷, 10⁻⁷) passes both tests. Its residual is only 2 × 10⁻⁷. I’d add a separate requirement that a nonsingular system with zero right-hand side must return the zero vector exactly, for every valid tolerance.

*This branch ended with that recommendation. The original conversation led to the implementation in this repository. It requires an answer for nonsingular systems when both tolerances are positive. At zero tolerance, a successful answer must be exact, but success is generally optional.*

*For Figure 2 of the paper, we later [proved the distinction](../checks/ISPWithdrawal.antt#L139-L146) with an exactly representable example. For 3x = 0 and both tolerances set to 2⁻⁴⁰, a solver that returns 2⁻⁶⁰ on this one call can satisfy every other requirement. The [actual solver returns zero](../checks/check-solver.py#L83-L87).*

## Larger systems

*The original conversation continued.*

> **Programmer** Now let’s optimize the general path. I believe there are many possibilities for improving its speed. Try them, and maintain the formal guarantees.

**Codex** I reduced the size of the integers we carry through elimination. On [one 10×10 system](../bench/GENERAL.md) at 10⁻²⁰, the time dropped from 2.285 seconds to 2.945 milliseconds. The answers on all 27 paired cases were identical down to the last bit.

> **Programmer** How does it compare to MATLAB and SciPy? Try testing up to 64×64.

**Codex** At 10⁻²⁰, the median for [three dense 64×64 systems](../bench/LARGE.md) was 11.44 seconds. MATLAB and SciPy took 35.7 and 53.6 microseconds respectively. Neither standard call takes a tolerance, and neither met this threshold on any of the three systems.

> **Programmer** Let’s try to optimize the performance as much as we can while maintaining formal correctness.

**Codex** We can often rescue an answer that fails the first check. Solve once more for a correction, add it to the proposed answer, then [check the result](../proof/src/Solver/Refine.antt#L136) against the original equations. On [the same three systems](../bench/REFINEMENT.md), the median came down to **1.09 milliseconds**.

> **Programmer** Let’s generalize our optimizations to inputs of all sizes.

**Codex** Both optimizations can now run at any dimension. The work arrays grow with the problem. I [tested through 1024×1024](../bench/DIMENSIONS.md). On the dense 1024×1024 example at 10⁻²⁰, the median was 1.74 seconds.

*Back to the opening example. The [replay script](../checks/check-solver.py#L74-L79) checks the Rattle result in both orders. All 64 entries are exactly 1 in each case.*
