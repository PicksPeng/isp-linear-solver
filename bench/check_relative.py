"""Check both residual bounds on the ordinary benchmark inputs, outside timing."""
from fractions import Fraction
import subprocess

import numpy as np

from compare import cases, dense_cases, additional_cases, residual


def check(a, b, eps):
    words = np.r_[a.ravel(), b, eps].view(np.uint64)
    args = ["bazel-bin/solver/solve", "--square", str(len(b)), "--bits",
            *map(str, words), "--rtol", str(words[-1])]
    status, scale, *fields = subprocess.check_output(args, timeout=5, text=True).split()
    if status != "solved" or len(fields) != 2 * len(b):
        raise AssertionError((status, scale, len(fields)))
    k = int(scale, 16)
    digits = [int(y, 16) for y in fields]
    x = [Fraction(p-q, 1 << k) for p, q in zip(digits[::2], digits[1::2])]
    norm_a = max(sum(abs(Fraction(c)) for c in row) for row in a)
    norm_b = max(abs(Fraction(c)) for c in b)
    bound = min(Fraction(eps), Fraction(eps) * (norm_a + norm_b)) if norm_b else Fraction(0)
    if residual(a, b, x) > bound:
        raise AssertionError("residual exceeded one or both bounds")
    # On this sample the fallback scale distinguishes the two paths.
    exact_k = (sum(abs(Fraction(v)) for v in a.flat) // bound).bit_length()
    if k != 52 or k == exact_k or x == list(map(Fraction, b)):
        raise AssertionError(("could not confirm fast path", k, exact_k))


if __name__ == "__main__":
    count = 0
    for family, sample, a, b, eps in [*cases(), *dense_cases(), *additional_cases()]:
        if eps == 1e-12:
            try:
                check(a, b, eps)
            except (AssertionError, subprocess.SubprocessError) as error:
                raise AssertionError((family, len(b), sample)) from error
            count += 1
    print(f"Confirmed both bounds and the fast path on {count} ordinary systems.")
