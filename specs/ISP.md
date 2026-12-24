# Interactive Specification Programming · solver record

## Synthesis 009 · optimized proposals at every dimension

**Decision.** Remove the 64-equation limit from both proposal paths and the four-equation minimum from refinement. Keep [revision 0.7](SPECIFICATION.md), including both tolerance bounds, exact homogeneous answers, identity behavior and completeness.

**Synthesis.** The [native solver](../native/src/lib.rt) checks that the input has n finite rows of width n and uses checked arithmetic for the augmented storage size. It allocates contiguous buffers, verifies row spans before indexing and keeps a permutation for pivoting. The original matrix is preserved for certification. The [CLI](../solver/src/main.rt) accepts standard input for large systems.

**Evidence.** The [native proof obligations](../native/proofs/Lib.antt) and [termination measures](../native/proofs/Invariants.antt) cover these changes. [Rational tests](../checks/square.py) exercise both sides of the previous cutoff and last-row pivot exchanges. The [dimension benchmark](../bench/DIMENSIONS.md) checks exact residuals through n = 1024. Practical memory, stack and time constraints remain.

## Synthesis 008 · verified iterative refinement

**Goal.** Avoid full elimination when an approximate solution can be certified, particularly for the 64×64 systems at 10⁻²⁰ and for large coefficients. [Revision 0.7](SPECIFICATION.md) retains both residual bounds, the zero rule, status requirements and completeness.

**Specification.** A 96-place candidate may be returned only for a valid system of matching dimension with a certified unique solution and exact residual within the active allowance. The refinement certificate excludes identity matrices. The existing exact route handles those. The proof makes no accuracy assumption about the proposal.

**Synthesis.** Pivoted binary64 LU supplies a proposal on the original 52-place grid. A separate 96-place attempt applies one correction with the factors used to obtain that attempt. It uses 80 fractional bits for the residual estimate. The final check accumulates products exactly in three overlapping integer columns and converts the allowed error to the same units once per system. The modular rank test now reuses its rows.

**Evidence.** [Refine](../proof/src/Solver/Refine.antt) proves the two public postconditions from the acceptance conditions. [Native return proofs](../native/proofs/Lib.antt) include binary64 conversion to exact integer units. [Regression tests](../checks/square.py) check accepted and rejected proposals against a rational solver. The [paired comparison](../bench/REFINEMENT.md) covers both standard and large coefficients, the tight and ordinary absolute bounds, and slower small cases.

## Synthesis 007 · faster general solves

**Goal.** Reduce the cost of the arbitrary-precision path under the existing [revision 0.7 contract](SPECIFICATION.md). Keep the two residual bounds, the homogeneous exactness rule, completeness and status requirements. Timing is measured separately.

**Specification.** Dividing a reduced row must preserve its solution set. The divisor must be nonzero and divide every coefficient and the right-hand side exactly. Back-substitution may retain the common denominator only when the new signed numerator divides exactly by the pivot. Each proposed quotient digit must satisfy the Euclidean division equation and remainder bound before use.

**Synthesis.** [Elimination](../proof/src/Solver/Elim.antt) carries the previous pivot magnitude and keeps the original reduced row when cancellation fails. [The native implementation](../native/src/lib.rt) uses 32-bit chunks in division, conversion and precision selection, and combines multiplication with accumulation or subtraction to avoid temporary integers.

**Evidence.** [Gaussian](../proof/src/Solver/Gaussian.antt) proves preservation of solutions, rank failure and the back-substitution rule. The [native proofs](../native/proofs/Lib.antt) and [termination measures](../native/proofs/Invariants.antt) connect the implementation to the same public contracts. The [independent oracle](../checks/square.py) checks signed pivots, limb boundaries, singular systems and tight tolerances through dimension 16. The [benchmark report](../bench/GENERAL.md) records the successive changes.

## Synthesis 006 · relative tolerance based on input size

**Decision.** [Revision 0.7](SPECIFICATION.md) replaces the scale in [revision 0.6](archive/v0.6.md) with ‖A‖∞ + ‖b‖∞. Both the absolute and relative bounds must hold. The candidate solution has no effect on the scale. An independent exactness clause retains the zero solution for homogeneous nonsingular systems.

**Synthesis.** The [standalone solver](../native/src/lib.rt) first tries sufficient bounds using a single right-hand-side entry or a single coefficient with evidence of a nonzero right-hand side. When needed it computes the full input scale with arbitrary-length integers and retries the grid certificate before exact elimination. The exact solver uses the same scale, with a zero allowance for a zero right-hand side.

**Evidence.** [RelativeBounds](../proof/src/Solver/RelativeBounds.antt) proves that summing magnitudes and maximizing across rows gives the matrix infinity norm. [RelativeFast](../proof/src/Solver/RelativeFast.antt) proves the shortcuts sound. [RelativeProof](../proof/src/Solver/RelativeProof.antt) covers the exact solver and both retained zero theorems. [Tests](../checks/square.py) include a tiny nonzero right-hand side that admits a zero answer, combined sums at grid boundaries, signed zeros and scales outside binary64 range.

## Retained decision · zero right-hand side

Preserve the [exact zero solution requirement](SPECIFICATION.md#retained-requirement-for-future-versions) across future revisions. The [proof](../proof/src/Solver/RelativeProof.antt) separates exactness on success (`zero_answer`) from mandatory success with two positive tolerances (`zero_required`). The rule applies to the two-tolerance interface. The solver implementation is unchanged.

## Synthesis 005 · simultaneous absolute and relative limits

**Decision.** The relative scale is the infinity norm of the right-hand side alone. The user requires the absolute and relative bounds independently. [Revision 0.6](archive/v0.6.md) adds an optional second tolerance and leaves [absolute-only calls](archive/v0.5.md) available.

**Specification.** [Relative.Final](../proof/src/Solver/Relative.antt) requires validity, uniqueness, both inequalities, output length, exact identity answers and completeness for two positive tolerances. A zero right-hand side forces exact residual zero even with positive tolerances.

**Synthesis.** [The exact limit](../proof/src/Solver/RelativeRun.antt) uses units of 2⁻²¹⁴⁸. The [fast path](../native/src/lib.rt) tests powers 2⁻⁴⁰, 2⁻⁴¹, 2⁻⁴⁴ and 2⁻⁴⁸ against both allowances. It uses exponent comparisons and, near a threshold, a 106-bit significand product. The two intermediate thresholds reduce unnecessary fallback when the largest RHS magnitude is slightly below one. The candidate still needs the original uniqueness and residual checks.

**Evidence.** [RelativeBounds](../proof/src/Solver/RelativeBounds.antt) links the integer peak to the mathematical norm. [RelativeFast](../proof/src/Solver/RelativeFast.antt) and [RelativeProof](../proof/src/Solver/RelativeProof.antt) establish both branches. [Regression tests](../checks/square.py) cover zero scales, invalid requests, signed zero, subnormal products, the significand carry, both active constraints and random systems. The [native proofs](../native/proofs/Lib.antt) discharge the standalone return obligations.

## Synthesis 004 · fast solves with the same contract

**Goal.** Bring ordinary small-system solve times within a factor of ten of MATLAB and SciPy while retaining the standalone all-input proof. Timing is an empirical objective. [Revision 0.5](archive/v0.5.md) still governs both numerical paths.

**Specification.** The [acceptance predicate](../proof/src/Solver/Fast.antt) allows an arbitrary candidate on the 2⁻⁵² grid. Acceptance must imply the full square contract, including uniqueness. A failed check gives no evidence of singularity. The existing exact solver handles every case left open.

**Program.** Partial pivoting proposes a candidate using signed 64-bit fixed point with 128-bit intermediates. The checker bounds the residual on each original row by adding the observed truncated residual to 2⁻⁵² times one plus the sum of absolute candidate coordinates. It compares the bound to 2⁻⁴⁰ or 2⁻⁴⁸, choosing a threshold no larger than the requested tolerance. To establish uniqueness it first tries strict row diagonal dominance, then checks for nonzero pivots in elimination modulo 65537 using the original dyadic values. The latter test is one-sided. A zero pivot triggers the fallback. Conservative guards preserve exact identity answers and the existing copy behavior.

**Evidence.** [FastProof](../proof/src/Solver/FastProof.antt) proves acceptance sufficient, using [grid error bounds](../proof/src/Solver/FastGrid.antt), [dominance](../proof/src/Solver/Dominance.antt) and [modular rank](../proof/src/Solver/RankProof.antt). [The native return proofs](../native/proofs/Lib.antt) apply the two result theorems to actual Rattle values. [Independent checks](../checks/square.py) audit both grids. The [benchmark](../bench/README.md) reports the measured range of the speedup and the cost of fallback.

## Synthesis 003 · arbitrary square systems

**Decision.** The user requested the same guarantee for n dimensions. Revision 0.5 keeps the absolute residual, positive tolerance completeness, identity and failure rules of [revision 0.4](archive/v0.4.md). A matrix with n rows must supply n coefficients per row and one right-hand side. A successful answer must have n entries.

**Specification.** [Square.Final](../proof/src/Solver/Square.antt) includes the length and status requirements, a projection to [Contract.Post](../proof/src/Solver/Contract.antt) on well-formed square data, and explicit positive-tolerance completeness. The proof of [Positive.Target](../proof/src/Solver/Positive.antt) from totality and Post is now dimension-independent. The contract makes no choice of pivot or precision rule.

**Synthesis.** The new Rattle entry point uses exact fraction-free Gaussian elimination with row pivoting. It cancels common powers of 2³² only when every coefficient of a row and its right-hand side are divisible. Back-substitution produces a shared denominator and one numerator per coordinate. A zero denominator signals a proved nonzero null vector. A direct comparison preserves an exact right-hand-side solution. Otherwise, positive tolerance selects a binary grid using the sum of all absolute matrix entries as a conservative bound for every absolute row sum.

**Evidence.** [SquareInputs](../proof/src/Solver/SquareInputs.antt), [Gaussian](../proof/src/Solver/Gaussian.antt) and [SquareProof](../proof/src/Solver/SquareProof.antt) connect [native execution](../native/src/lib.rt) to the original equations. The [return proof](../native/proofs/Lib.antt) uses the implementation's generated facts. [Independent tests](../checks/square.py) use exact rational elimination with pivot division. The pivoting example in the [README](../README.md) has zero residual in all three equations.

**Limits.** The proof is parametric in n. It assumes sufficient resources, with no complexity or memory bound. CLI parsing and printing are outside the numerical proof. The earlier 2×2 entry point retains its own proof and precision rule.

## Synthesis 002 · standalone Rattle verification

**Decision.** The user requires the standalone native numerical solver to carry its own all-input proof. The [revision 0.4 requirements](archive/v0.4.md) remain unchanged. The earlier per-call comparison is now an optional regression test.

**Program.** [Native Rattle](../native/src/lib.rt) implements a canonical linked sequence of 32-bit digits for each natural number. A signed number is a difference of naturals. The code uses exact arithmetic on binary64 values scaled by 2¹⁰⁷⁴, doubles the tolerance until the row budget is met, and constructs the two signed quotients by integer division. Both solution paths explicitly return the scale. The numerical entry is total in Rattle's model and accepts all seven input words without preconditions.

**Proof.** The [Rattle specifications](../native/specs/Lib.antt) import the checked FV library. [Machine](../proof/src/Solver/Machine.antt) gives the intermediate integer contract. [NativeInputs](../proof/src/Solver/NativeInputs.antt) connects the finite and special fields to the IEEE model. [NativeNumbers](../proof/src/Solver/NativeNumbers.antt) proves signed quotient and row bounds. [Native.final_result](../proof/src/Solver/Native.antt) proves the specification for the returned status and vector. The [Rattle proof](../native/proofs/Lib.antt) applies it to the compiler's facts about the implementation. Its hypotheses contain no call to the reference solver, external certificate or oracle. [Contract.post_to_target](../proof/src/Solver/Contract.antt) shows that each implementation satisfying the outcome conditions and totality meets the original relational target.

**Checks.** The standalone binary ran in an empty directory with an empty PATH. Tests include exact, approximate, invalid, singular, and zero-tolerance cases. Rattle rejected three isolated alterations to the code involving swapped coefficients, an incorrect exponent for exact copying and an omitted carry. The earlier comparison against the independent AnTT algorithm and exact fractions is retained.

**Boundary.** The proof covers the numerical function on binary64 words through the returned typed outcome. Terminal input parsing, output formatting, OS I/O and peak storage are outside that functional proof. Rattle permits aborts on resource exhaustion. See the [README](../README.md) for reproduction instructions.

## Synthesis 001 · historical first implementation of revision 0.4

**Decision.** The user accepted the shared binary scale and asked for a program and proofs. The target remains [Positive.Target](../proof/src/Solver/Positive.antt). The demo covers two equations with two unknowns. The earlier dimension-independent rounding guarantee is unchanged.

**Candidate.** [Solve](../proof/src/Solver/Solve.antt) checks the input and uses exact [Cramer determinants](../proof/src/Solver/Cramer.antt). For a zero determinant it constructs a nonzero vector in the null space. For an invertible system it first checks whether the original right-hand side is itself a solution, which preserves exact identity answers. Otherwise it declines zero tolerance and computes both exact rational coordinates for positive tolerance. No pivot threshold or iteration limit is involved.

**Rounding.** Let M be the maximum absolute row sum. Choose k as the binary digit count of floor(M/ε), taking zero digits for zero. Then M < ε × 2ᵏ. Rounding each exact coordinate down to a multiple of 2⁻ᵏ gives residual at most M × 2⁻ᵏ. [Precision](../proof/src/Solver/Precision.antt) now proves this executable choice of k, retaining the earlier existence theorem.

**Checked evidence.** `Solve.verified` proves the entire contract for the executable AnTT function. In particular this supplies a concrete witness that the 2×2 target is jointly satisfiable. [Evaluate](../proof/src/Solver/Evaluate.antt) checks a concrete result on the original bit patterns. For the one-third case the chosen grid gives 2⁻⁵⁸ residual, within the 2⁻⁵⁶ request. The earlier witness at 2⁻⁵⁶ is another acceptable answer.

**Native execution in the first version.** The initial Rattle implementation represents each input as an integer in units of 2⁻¹⁰⁷⁴. Factors of 2⁻²¹⁴⁸ cancel in the determinant ratios. It uses variable-length 32-bit limbs and corrects negative quotients with nonzero remainder to round down. The [driver](../scripts/solve.py) submits each actual output to AnTT for an equality proof and a postcondition proof. The [tests](../checks/solver.py) include a smallest-subnormal tolerance, a near-singular system, a zero leading pivot, solutions beyond binary64 range, singular and invalid cases, signed zero and deliberately changed outputs.

**Evidence at that stage.** Rattle checked native safety and the exact one-word contracts. Only the AnTT function had a universal correctness and termination proof. Per-run certificates covered completed native results. Synthesis 002 subsequently established totality and the original numerical contract for the standalone Rattle function. The contract allows different qualifying solutions. It requires neither identical output digits across implementations nor a specific memory bound.

## Revision 0.4 · positive tolerance for completeness

**Decision.** The user limited general completeness to strictly positive tolerances. The [revision 0.4 specification](archive/v0.4.md) requires success on every execution for valid, uniquely solvable systems at any such tolerance. There is no additional representability condition.

**Interface choice.** Use the variable-precision binary vector from Inquiry 004 for the returned result. Retain finite binary64 inputs and tolerances. Interpret the user's restriction as applying to completeness only. Both signs of zero remain valid exact requests. At zero the draft allows abstention even for representable answers, except that the independent identity rule still requires success. No rational output is required.

### Inquiry 005 · What follows on each side of the zero boundary?

[Positive](../proof/src/Solver/Positive.antt) expresses the full revised target, including the execution and reporting rules for the new answer type. It supersedes the binary64 target in [Precision](../proof/src/Solver/Precision.antt) and reuses its answer construction.

* `attainable` gives a finite binary answer meeting the bound for each request covered by completeness. `every_run` shows that every outcome of a conforming program on such a request is a qualifying solution.
* `tiny` checks inclusion of 2⁻¹⁰⁷⁴. `thirds_required` checks mandatory success on the 2⁻⁵⁶ example where binary64 fails.
* `zeros` checks that both signed zeros are valid and outside general completeness. `zero_residual` proves that any successful result at zero has exactly zero residual.

**Open.** The existence proof assumes a mathematical solution. Finding it or a certified approximation with a terminating program and verified storage bounds remains future work.

## Revision 0.3 · completeness

**Decision.** Target completeness for valid, uniquely solvable systems. The [revision 0.3 draft](archive/v0.3.md) interprets this relative to the output type. The [formal target](../proof/src/Solver/Precision.antt) retains every 0.2 obligation and promotes `SolveWhenPossible` to a requirement. This extends mandatory coverage beyond small integers. The choice of a wider output remains open.

### Inquiry 004 · Can dynamic precision remove the feasibility condition?

**For positive tolerances, yes, if the caller can receive the wider result.** The binary64 impossibility in Inquiry 003 still applies if only internal precision grows. The alternative `Dyadic` model uses integer components and a shared scale of 2⁻ᵏ, with no fixed cap on either.

* `positive_attainable` constructs a qualifying vector from the exact solution supplied by the uniqueness premise. Choose k so that the largest absolute row sum times 2⁻ᵏ is at most the tolerance. Rounding each component down on that grid changes it by at most 2⁻ᵏ. Summing the weighted errors establishes the residual bound for every row.
* `positive_required` discharges the feasibility condition for any proposed success requirement satisfying `CompleteOnGrid`. The success predicate would mean all executions return a solution in a future wider interface.
* `wider_works` and `wider_residual` check the 55-bit answer at the exact 2⁻⁵⁶ boundary for Inquiry 003.

**Zero tolerance.** A finite binary number is an integer divided by a power of two. No power of two is divisible by three, so the example cannot be solved exactly in that format. This is a mathematical observation outside the positive-tolerance theorem. Exact rational output would cover zero for the model's uniquely solvable systems.

**Open.** Decide whether to expose wider binary answers and exact fractions at zero. A candidate strategy starts with binary64, checks the residual on the original data, and uses exact rational solving followed by certified rounding if needed. Increasing precision alone supplies no termination proof. A Rattle implementation would need verified software arithmetic, a progress argument and storage bounds. No implementation has been selected or verified.

## Revision 0.2 · caller-supplied absolute tolerance

**Decision.** The user selected a per-call absolute residual tolerance. The maximum absolute equation error is compared directly with the requested tolerance, including equality. This replaces the proposed fixed scaled bound. The user has not committed to a universal success requirement, an algorithm or the handling of invalid tolerances.

**Proposal.** The [revision 0.2 draft](archive/v0.2.md) uses finite nonnegative binary64 tolerances, treats zero as exact, and rejects invalid tolerances. [Absolute](../proof/src/Solver/Absolute.antt) gives the chosen accuracy clause its own name, `AbsoluteResidual`. Its `Draft` checks the eight unchanged 0.1 clauses for each allowed tolerance. It replaces the old small-integer obligation with `SmallIfPossible`. That change is a proposal from the assistant, prompted by the incompatibility below. `SolveWhenPossible` extends coverage to every unique system with an attainable answer and is a separate candidate.

### Inquiry 003 · Can the old unconditional small-system rule coexist with the new bound?

**No.** [AbsoluteChecks](../proof/src/Solver/AbsoluteChecks.antt) establishes the following results without assuming the old draft is feasible.

* `boundary`, `tighter` and `exact_zero` revisit the earlier example with x = 16 and x + y = 16. The candidate (16, 2⁻⁴⁵) passes at 2⁻⁴⁵ and fails at 2⁻⁴⁶. The exact answer meets zero tolerance. `bad` checks representative negative, infinite and NaN tolerances.
* `data_ok`, `small` and `uniquely` establish that 3x = 1 and y = 0 fall within the old mandatory class. `unattainable` excludes every binary64 answer at 2⁻⁵⁶. `coverage_conflict` therefore rules out combining that old unconditional rule with the new requirement for all tolerances.
* `no_false_success` rules out success at 2⁻⁵⁶ for every conforming relation. `allowed_answer` exhibits a qualifying answer at 2⁻⁵⁴ and `mandatory_answer` derives the obligation to solve that request from the revised draft. Neither theorem constructs a solver.

**Open.** Decide how widely success must be guaranteed. Full draft feasibility and implementation verification remain open. Earlier inquiries retain their original scaled interpretation.

## Revision 0.1 · historical specification

| Item | State |
|---|---|
| User direction | Prepare specifications for a small linear solver first. Keep the discussion high level. Synthesize implementations and proofs later. |
| Assistant proposal | [Ten proposed requirements and eleven further questions](archive/v0.1.md). Draft policy for a 2×2 pilot with a dimension-indexed model. |
| Active user commitments | None recorded for solver behavior. The draft is available for inquiry. |
| Candidates | No solver candidates. The earlier reduction exercise is separate. |
| Evidence | AnTT checked the fixed residual implication and the conditional tolerance counterexample below. Feasibility of the full draft remains open. |
| Decisions | No retention, revision or release decision yet. |

### Inquiry 002 · Can the caller set the residual tolerance?

**User goal.** Reliably obtain answers within a requested tolerance. Interpret this inquiry using the draft's existing scaled infinity-norm residual on the stored inputs. A fixed absolute tolerance, bitwise repeatability and forward accuracy are separate questions.

**Checked evidence.** [Tolerance](../proof/src/Solver/Tolerance.antt) derives `draft_bound` for every successful outcome of any draft-conforming relation in any dimension. The multiplier is fixed at 2⁻⁵⁰. The input contains no tolerance. For x = 16 and x + y = 16, the exact answer (16, 0) is representable. The vector (16, 2⁻⁴⁵) has maximum equation error 2⁻⁴⁵ and scale 48. It passes the draft and fails a tighter multiplier of 2⁻⁵². The input is valid and uniquely solvable, and falls outside both mandatory success classes.

**Scope.** The theorem `gap` starts from any relation satisfying all ten draft clauses. It constructs another satisfying all ten that permits both the loose answer and an inconclusive report on this input. This is conditional on draft feasibility, which is still open. It establishes a gap in the contract without claiming that a particular implementation exhibits the behavior.

**Decision pending.** Consider a per-call tolerance and a separate obligation defining when the solver must succeed. Resolve whether a valid request that cannot be certified may return inconclusive. No contract change or retention was made.

### Open questions

Each row names an unproved statement in [Questions](../proof/src/Solver/Questions.antt). A statement about an entire contract quantifies over all permitted behaviors. A single input and output that pass a numerical test alone do not establish the existence of a conforming solver.

| Scope | Names | What to investigate |
|---|---|---|
| Feasibility | DraftFeasible | Does at least one abstract behavior relation meet all ten clauses? Establish this before relying on an implication that could hold vacuously. |
| Zero first coefficient | MayDeclineExchange, MayCallExchangeSingular | Could a conforming build decline the example or declare it singular? |
| Retention | MayRetainLeadingZero, DeriveOnlyThenRelax, RetainThenRelax | Does the narrower coverage clause follow? Compare hypothetical withdrawals of SmallCoverage with and without independent retention. |
| Scaling | MayReturnSpuriousOne | Can a conforming relation return (0,1) on the unbalanced homogeneous system? |
| Zero right-hand side | MustAnswerZeroRHS, MustBeZeroIfAnswered | Investigate availability and exactness separately. |
| Accuracy | MayLoseForwardAccuracy, CanAddRowwise | Can forward accuracy fail? Can the draft coexist with a per-equation bound? |

### Interpretation and evidence boundary

* [Model](../proof/src/Solver/Model.antt) uses finite indices to enforce shape. Exact arithmetic is over rationals on the stored values. In particular, a unique exact solution can have components that binary64 cannot represent.
* [Clauses](../proof/src/Solver/Clauses.antt) defines the numerical and behavioral predicates. Numerical comparisons require validity checks because the underlying rational conversion has a placeholder value on nonfinite numbers.
* [Review](../proof/src/Solver/Review.antt) links stable names to those predicates. The initial user commitment set is empty. Adding or withdrawing a name changes selection, preserving the other definitions. The two simulated histories do not edit the commitment set.
* A program here describes possible observations. It can include multiple results for the same input. An observation of divergence, a panic or other execution fault, or an arithmetic fault must be included if such an execution is possible. An arithmetic fault includes division by zero, an invalid floating operation or a nonfinite arithmetic result, even if later masked. Reading an input to classify its bits is allowed. The model does not select an algorithm, pivot strategy or storage layout.
* A future implementation proof needs to connect actual executions, including exceptional ones, to the observation relation under explicit runtime assumptions. The existence of an abstract relation alone would not supply an executable solver. No time bound, workspace budget, input parsing rule or operating-system guarantee is part of this draft.

### How decisions will be recorded

For each inquiry, record the exact revision, property, scope, premises and checked evidence or leave it open. Keep derived results separate from commitments. A new requirement can be proposed directly. To retain a derived result, record its entailment and the user's decision under a separate name. When withdrawing a premise, recheck the retained clause under the revised contract and against the current candidate. Record any explicit release with its author and reason. Version a change of meaning separately so that past evidence keeps its original interpretation.

---

# Environment exercise 001 · Does a small term survive cancellation?

This is a proposed example for reviewing the environment. No solver guarantee has been retained or released by the user. The names below refer to [AnTT declarations](../proof/src/Inquiry.antt).

## Interpretation

Observe the returned value of a pure three-term reduction. The inputs are already rounded terms, as in a dot product with a vector of ones. Compare the two orders on the common contract domain `Valid`, where both right-associated additions avoid NaN. The witness uses only finite, exactly representable inputs and intermediates. The model's candidate programs are functions on `Float`. The Rattle reduction has a separate source-level verification target.

| Name | Proposed by | Meaning and reason |
|---|---|---|
| S | Assistant | Allow either association at each valid input to explore the effect of optimization. |
| A | Assistant | Require the right-associated answer on every valid input to get a reproducible reference. |
| Q | Assistant | Preserve the answer 1 on (2⁵³, 1, −2⁵³) to detect loss of a small term. |

In the left order, the exact first sum is halfway between adjacent representable values. It rounds to 2⁵³ and cancellation leaves +0. In the right order, 1 − 2⁵³ is exactly representable and the answer is 1. This example does not establish that one order is generally more accurate.

## Evidence and decisions

| Inquiry | Evidence | Premises |
|---|---|---|
| Is the example in scope? | `sample_valid` | The specified inputs and IEEE model |
| Can a program meet all three clauses? | `candidate` | Choose the right order |
| Does S together with A imply Q for every program? | `derive` | A applied to the valid example suffices |
| Does retaining Q change today's allowed programs? | `retain`, `forget` | Both implications between S ∧ A and S ∧ A ∧ Q |
| If A is withdrawn, can S admit a violation of Q? | `left_zero`, `witness`, `after_withdrawal` | The left order satisfies S and violates Q |

The two histories above are hypothetical. In a derive-only history, withdrawing A leaves S. In a retain history, withdrawing A leaves S ∧ Q, which excludes the left order. The original implication still checks in both histories. To retain a property for the solver, record the user's decision and its scope, give it an independent named obligation, and check that obligation against the current contract and each candidate on later revisions. Preserve earlier evidence with its original premises. Record any explicit release separately.
