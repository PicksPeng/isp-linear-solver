"""Solve the same 64 equations in two orders with SciPy."""
import numpy as np
from scipy.linalg import solve

n = 64
A = np.eye(n) - np.tril(np.ones((n, n)), -1)
A[:, -1] = 1
b = A.sum(axis=1)  # The exact solution is the vector of ones.

for order in (np.arange(n), np.r_[1, 0, 2:n]):
    x = solve(A[order], b[order])
    residual = np.linalg.norm(A @ x - b, np.inf)
    wrong = np.count_nonzero(x != 1)
    print(f"First equation {order[0] + 1}   residual {residual:g}   wrong entries {wrong}")
