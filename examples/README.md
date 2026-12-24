# Swapping two equations

The example that opens Section 3 of [the paper](../paper/ISP.pdf) has 64 equations. Each right-hand side is the sum of its row, so setting every unknown to 1 solves the system exactly. Exchanging the first two equations leaves that solution unchanged. It can change which pivots a floating-point solver selects.

Run either command from the repository root. The [Python script](row_order.py) uses NumPy and SciPy. The [MATLAB script](row_order.m) uses backslash. Both run independently of Rattle.

```bash
python3 examples/row_order.py
matlab -batch "run('examples/row_order.m')"
```

Both scripts measure the largest absolute discrepancy in the original equations and count the entries that differ from 1. We observed the following output with MATLAB R2026b Update 3 and SciPy 1.18.1 on x86-64 Linux.

```text
First equation 1   residual 10   wrong entries 10
First equation 2   residual 0   wrong entries 0
```

In the first ordering, entries 54 through 63 were zero. Results can depend on the numerical libraries and hardware. The [Rattle replay](../checks/check-solver.py#L74-L79) checks both orders against the exact all-ones solution at an absolute tolerance of 10⁻¹². Run it with [`make paper`](../README.md#independent-checks) after bootstrap.

The [development conversation](../specs/CONVERSATION.md#a-change-in-the-order-of-the-equations) starts with this example. The [timing experiments](../bench/REFINEMENT.md) use a separate set of randomly generated matrices.
