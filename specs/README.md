# Linear solver specifications

The [current contract](SPECIFICATION.md) describes what the solver must return. The [development conversation](CONVERSATION.md) follows the programmer and Codex from the first draft through verification and optimization. The [ISP record](ISP.md) lists the decisions, proofs, and tests in reverse chronological order.

## Revisions

| Specification | What changed |
| --- | --- |
| [0.1](archive/v0.1.md) | The first draft proposed double-precision answers and a fixed, scaled residual bound for a 2×2 solver. |
| [0.2](archive/v0.2.md) | The caller could set an absolute tolerance. For `3x = 1`, some positive tolerances ruled out every double-precision answer. |
| [0.3](archive/v0.3.md) | For a valid system with a unique solution, the solver had to find an acceptable answer whenever the output format could represent one. |
| [0.4](archive/v0.4.md) | The solver had to return a variable-precision answer for every valid, uniquely solvable system at any positive tolerance. |
| [0.5](archive/v0.5.md) | The solver interface expanded from 2×2 systems to square systems of every positive dimension. |
| [0.6](archive/v0.6.md) | Callers could add a relative bound scaled by the right-hand side. A zero right-hand side forced zero residual. |
| [0.7 · current](SPECIFICATION.md) | The relative scale now includes the matrix. A separate requirement preserves exactness at a zero right-hand side when the relative bound is active. |

The [two branches of the conversation](CONVERSATION.md#one-question-two-branches) show how the last revision came about. [Figure 2 on page 4 of the paper](../paper/ISP.pdf) illustrates the difference with a single equation, `3x = 0`.
