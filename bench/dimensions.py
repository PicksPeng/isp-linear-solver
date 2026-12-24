"""Time native solves above the old workspace limit and audit the exact residual."""
import argparse
import csv
from fractions import Fraction
import math
from pathlib import Path
import random
from statistics import median
import subprocess

from general import bits
from outputs import result_path


def problems(n):
    rng = random.Random(582 + n)
    a = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
    b = [rng.uniform(-1, 1) for _ in range(n)]
    yield "dense", a, b, 1e-12, None
    yield "dense", a, b, 1e-20, None
    for i in range(n):
        a[i][i] += n
    yield "shifted", a, b, 1e-12, None
    yield "shifted", a, b, 1e-20, None
    # The relative limit is active here. Coefficients also exceed the
    # range of the 52-place acceptance test.
    for row in a:
        for i, c in enumerate(row):
            row[i] = c * 2048
    yield "scaled", a, b, 1e-12, 1e-26


def units(v):
    # All coefficients and RHS values generated here are multiples of
    # 2^-52. Scaling by a power of two leaves the significand unchanged.
    u = math.ldexp(v, 52)
    if not u.is_integer():
        raise ValueError(v)
    return int(u)


def measure(binary, family, a, b, atol, rtol, samples):
    n = len(b)
    data = [" ".join(map(bits, row)) for row in a]
    data.append(" ".join(map(bits, b)))
    data.append(bits(atol))
    if rtol is not None:
        data.append(bits(rtol))
    output = subprocess.check_output(
        [binary, str(n), str(samples+1), "--stdin"], input="\n".join(data),
        text=True, timeout=180,
    )
    lines = [line.split() for line in output.splitlines()]
    if len(lines) != samples+1 or any(len(row) != 2+2*n or row[1:] != lines[0][1:] for row in lines):
        raise AssertionError((family, n, "missing or inconsistent solution"))
    k, *digits = [int(word, 16) for word in lines[0][1:]]
    x = [p-q for p, q in zip(digits[::2], digits[1::2])]
    largest = norm_a = total = 0
    excludes_floor = False
    rhs = list(map(units, b))
    for row, v in zip(a, rhs):
        coeff = list(map(units, row))
        delta = sum(c*y for c, y in zip(coeff, x)) - (v << k)
        largest = max(largest, abs(delta))
        # If x were obtained by flooring the exact root on this grid,
        # the missing fraction of every coordinate would lie in [0, 1).
        # Then -delta must lie between the negative and positive row sums.
        if not excludes_floor:
            excludes_floor = (-delta < sum(c for c in coeff if c < 0)
                              or -delta > sum(c for c in coeff if c > 0))
        mass = sum(map(abs, coeff))
        norm_a = max(norm_a, mass)
        total += mass
    residual = Fraction(largest, 1 << (k+52))
    limit = Fraction(atol)
    if rtol is not None:
        norm_b = max(map(abs, rhs))
        cap = Fraction(rtol) * Fraction(norm_a + norm_b, 1 << 52) if norm_b else 0
        limit = min(limit, cap)
    if residual > limit:
        raise AssertionError((family, n, residual, limit))
    # Distinguish fast and refined results from the fallback grid on these inputs.
    fallback = (Fraction(total, 1 << 52) // limit).bit_length()
    if k not in (52, 96) or (k == fallback and not excludes_floor):
        raise AssertionError((family, n, "unexpected or ambiguous result grid", k, fallback))
    return dict(family=family, n=n, atol=atol, rtol=rtol, places=k, fallback_places=fallback, excludes_floor=excludes_floor,
                samples=samples,
                median_ns=median(int(line[0]) for line in lines[1:]),
                residual=str(residual), bound=str(limit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[64, 65, 128, 256, 512])
    parser.add_argument("--binary", default="bazel-bin/bench/time_square")
    parser.add_argument("--output", type=Path, help="default: .tools/results/dimensions.csv")
    args = parser.parse_args()
    if any(n <= 0 for n in args.sizes):
        parser.error("dimensions must be positive")
    output = result_path("dimensions.csv", args.output)
    results = []
    for size in args.sizes:
        for case in problems(size):
            result = measure(args.binary, *case, samples=7 if size <= 128 else 3)
            results.append(result)
            print(size, result["family"], result["atol"], result["places"],
                  round(result["median_ns"]/1e6, 4), "ms", flush=True)
    with output.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
