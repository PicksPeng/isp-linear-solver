"""Exercise the standalone general solver using a rational Gauss-Jordan oracle."""

import math
import random
import shutil
import struct
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

BINARY = Path(__file__).resolve().parents[1] / "bazel-bin/solver/solve"
TINY = 2.0**-1074
BIG = sys.float_info.max


def bits(v):
    return str(struct.unpack(">Q", struct.pack(">d", v))[0])


def invoke(binary, *args, data=None):
    return subprocess.run(
        [binary, "--square", *map(str, args)], env={"PATH": ""}, cwd=binary.parent,
        input=data, text=True, check=True, capture_output=True, timeout=30,
    ).stdout.strip()


def reference(a, b):
    """Reduce the full augmented matrix with rational pivot divisions."""
    n = len(a)
    m = [row + [rhs] for row, rhs in zip(a, b)]
    for j in range(n):
        i = next((i for i in range(j, n) if m[i][j]), None)
        if i is None:
            return None
        m[i], m[j] = m[j], m[i]
        pivot = m[j][j]
        m[j] = [v / pivot for v in m[j]]
        for i in range(n):
            if i != j and m[i][j]:
                m[i] = [u - m[i][j]*v for u, v in zip(m[i], m[j])]
    return [row[-1] for row in m]


def check(binary, a, b, epsilon, relative=None, *, stream=False):
    n = len(b)
    values = [v for row in a for v in row] + list(b) + [epsilon]
    extra = [] if relative is None else ["--rtol", bits(relative)]
    if stream:
        output = invoke(binary, n, "--bits", "--stdin", *extra, data=" ".join(map(bits, values)))
    else:
        output = invoke(binary, n, "--bits", *map(bits, values), *extra)
    if relative is not None and (not math.isfinite(relative) or relative < 0):
        if output != "invalid":
            raise AssertionError((values, relative, output))
        return
    if not n or not all(map(math.isfinite, values)) or epsilon < 0:
        expected = "invalid"
    else:
        a = [list(map(Fraction, row)) for row in a]
        b = list(map(Fraction, b))
        eps = Fraction(epsilon)
        if relative is not None:
            # Form the product on exact fractions, including values outside binary64.
            matrix_norm = max(sum(map(abs, row)) for row in a)
            rhs_norm = max(map(abs, b))
            rel_limit = Fraction(relative) * (matrix_norm + rhs_norm) if rhs_norm else Fraction(0)
            eps = min(eps, rel_limit)
        root = reference(a, b)
        if root is None:
            expected = "singular"
        elif not eps and root != b:
            expected = "inconclusive"
        else:
            fields = output.split()
            if len(fields) != 2 + 2*n or fields[0] != "solved":
                raise AssertionError((values, output))
            k, *digits = [int(v, 16) for v in fields[1:]]
            answer = [Fraction(p-q, 1 << k) for p, q in zip(digits[::2], digits[1::2])]
            residual = max(abs(sum(c*x for c, x in zip(row, answer)) - rhs)
                           for row, rhs in zip(a, b))
            if relative is not None and not any(b) and any(answer):
                raise AssertionError(("expected exact zero coordinates", answer))
            if residual > eps:
                raise AssertionError((values, answer, residual, eps))
            # All paths have the same residual contract. Retain the exact
            # floor regression on the fallback and audit the quick certificate
            # directly on the original binary64 inputs.
            places = 1074 if root == b else (sum(abs(c) for r in a for c in r) // eps).bit_length()
            if k == places and all(y*(1 << k) == math.floor(x*(1 << k)) for x, y in zip(root, answer)):
                return "exact"
            # The independent residual and status checks above apply to
            # the 96-place candidate too. It need not be a rounded root.
            if k == 96 and root != b and eps > 0:
                return "refined"
            if k != 52 or eps < Fraction(1, 1 << 48) or root == b:
                raise AssertionError((values, root, answer, k))
            unit = 1 << 52
            # For normal inputs the threshold includes any carry from
            # multiplying the significands. Use the exact product as oracle.
            budget = next((1 << (104-k) for k in (40, 41, 44, 48)
                           if eps >= Fraction(1, 1 << k)), 0)
            fixed = [int(y*unit) for y in answer]
            for row, rhs in zip(a, b):
                delta = sum(int(c*unit)*v for c, v in zip(row, fixed)) - int(rhs*unit)*unit
                if abs(delta) + sum(map(abs, fixed)) + unit > budget:
                    raise AssertionError((values, answer, delta))
            return "fast"
    if output != expected:
        raise AssertionError((values, expected, output))


def identity(n):
    return [[int(i == j) for j in range(n)] for i in range(n)]


def relative_checks(binary):
    # Each input below exercises the actual standalone executable.
    for args in [(1, 3, 1, 1, "--rtol"), (1, 3, 1, 1, "--rtol", "bad"),
                 (1, 3, 1, 1, "--rtol", 1, "--rtol", 2)]:
        if invoke(binary, *args) != "malformed":
            raise AssertionError(args)
    args = [3, 0, 0, 1, 1, 0, "1e-3", "--rtol", "1e-20"]
    shorthand = subprocess.check_output([binary, *map(str, args)], text=True).strip()
    if shorthand != invoke(binary, 2, *args) or "2^(-96)" not in shorthand:
        raise AssertionError(shorthand)
    for r in (-TINY, -1, -math.inf, math.inf, math.nan):
        check(binary, [[3]], [1], 1e-12, r)
    for a, b, atol, rtol in [
        ([[3]], [1], math.nan, 1), ([[3]], [1], -1, 1),
        ([[3]], [1], 0, 1), ([[3]], [1], 1, -0.0),
        ([[3]], [-0.0], 0, 0), ([[3]], [0], 1e-20, 1e-30),
        (identity(3), [BIG, -TINY, 0], -0.0, 0),
        # A nonzero second coordinate could satisfy a loose absolute bound.
        # The retained zero-RHS rule requires the exact zero vector.
        ([[1, 0], [0, TINY]], [0.0, -0.0], BIG, BIG),
        ([[0, 1], [TINY, 0]], [-0.0, 0.0], TINY, TINY),
        ([[1, 2], [2, 4]], [0, 0], 1, 1),
        ([[1, 2], [2, 4]], [1, 0], 1, 0),
        ([[TINY]], [2*TINY], 1, TINY),
        ([[BIG/2]], [BIG], 1, TINY),
        ([[2, -3], [-4, 0.25]], [-0.25, 0.75], 1, 1e-23),
        ([[2, -3], [-4, 0.25]], [-0.25, 0.75], 1e-25, 1),
        ([[3]], [TINY], 1, TINY), ([[3]], [BIG], 1e-12, BIG),
        ([[3]], [1], TINY, TINY), ([[3]], [1], 1e-20, 1),
        ([[3]], [1], 1, 1e-20), ([[3]], [0.125], 1e-18, 8e-18),
        ([[3, 0], [0, 5]], [0, -32], 1, 1e-24),
        ([[3, 0], [0, 5]], [0.125, -1], 1e-12, 1e-12),
    ]:
        check(binary, a, b, atol, rtol)
    for shift in (40, 41, 44, 48):
        for bound in (2.0**-shift, math.nextafter(2.0**-shift, 0)):
            # The row sum of 0.75 and RHS norm of 0.25 cross this
            # threshold together. No single input entry is sufficient.
            route = check(binary, [[0.25, -0.5], [0.25, 0.25]], [-0.25, 0.125], 1, bound)
            if route != ("fast" if bound >= 2.0**-48 else "refined"):
                raise AssertionError((bound, route))
    # A product crossing a power of two only after the significands
    # are multiplied. The solution is too large for the next tighter tier.
    for r, expected in [(1.5 * 2**-40, "fast"), (1.25 * 2**-40, "refined")]:
        route = check(binary, [[c/1024 for c in row] for row in identity(3)], [0.75, -0.75, 0.75], 1e-12, r)
        if route != expected:
            raise AssertionError((r, expected, route))
    # An exact zero candidate passes the input-scaled test while failing
    # both the previous RHS-only limit and a scale that multiplies by |x|.
    if check(binary, [[3]], [1e-20], 1e-12, 1e-12) != "fast":
        raise AssertionError("unexpected fallback for small nonzero RHS")
    if invoke(binary, 1, 3, "1e-20", "1e-12", "--rtol", "1e-12") != "Solved   (0) * 2^(-52)":
        raise AssertionError("small RHS example")
    rng = random.Random(671)
    for j in range(48):
        n = j % 6 + 1
        a = [[rng.uniform(-1, 1) + (n if i == k else 0) for k in range(n)] for i in range(n)]
        b = [math.ldexp(rng.uniform(-1, 1), j % 13 - 6) for _ in range(n)]
        check(binary, a, b, rng.choice([1e-12, 1e-18, 1]), rng.choice([1e-12, 1e-19, 1e-8]))
    print("Dual tolerances passed boundary, CLI and 48 seeded exact rational comparisons.")


def general_checks(binary):
    rng = random.Random(718)
    for n in (3, 6, 10, 12, 16):
        a = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
        b = [rng.uniform(-1, 1) for _ in range(n)]
        for eps, rel in ((1e-20, None), (2.0**-200, None), (1e-12, 2.0**-100)):
            expected = "refined" if eps == 1e-20 else "exact"
            if check(binary, a, b, eps, rel) != expected:
                raise AssertionError(("expected", expected, n, eps, rel))
        a[-1] = a[0][:]
        check(binary, a, b, 1e-20)
        b[-1] = b[0]
        check(binary, a, b, 1e-20)

    # The second pivot requires a swap. Exercise carries and borrow chains
    # across 32-bit words, with negative pivots and a fractional solution.
    for q in (2**32 - 1, 2**32, 2**32 + 1):
        a = [[-q, 1, q], [q, -1, 1], [1, q, -1]]
        for eps in (2.0**-63, 2.0**-64, 2.0**-65, TINY):
            check(binary, a, [-1, q+1, -q], eps)
    print("37 general-path comparisons passed through 16x16, including singular and carry cases.")


def refinement_checks(binary):
    # Use non-dyadic solutions, signed entries and both active limits.
    rng = random.Random(991)
    for n in (4, 8, 16, 32, 64):
        a = [[rng.uniform(-1, 1) + (n if i == j else 0) for j in range(n)] for i in range(n)]
        b = [rng.uniform(-1, 1) for _ in range(n)]
        scaled = [[c*2048 for c in row] for row in a]
        for m, eps, rel in ((a, 1e-20, None), (a, 1e-12, 1e-21),
                            (scaled, 1e-12, None), (scaled, 1e-20, 1e-17)):
            if check(binary, m, b, eps, rel) != "refined":
                raise AssertionError(("expected 96-place refinement", n, eps, rel))
    a = [[3*i for i in row] for row in identity(4)]
    b = [1, -1, 2, -2]
    # The relative limit is much tighter than the 96-place grid.
    for eps, rel in ((1e-12, 2.0**-150), (TINY, None), (1e-20, 0.0)):
        if check(binary, a, b, eps, rel) != (None if rel == 0 else "exact"):
            raise AssertionError("expected exact fallback or zero-tolerance status")
    # A nonzero pivot divisible by the rank modulus and a later pivot swap.
    a[0][0] = 65537
    a[1], a[2] = a[2], a[1]
    if check(binary, a, b, 1e-20) != "exact":
        raise AssertionError("inconclusive modular rank must fall back")
    a[1] = a[2][:]
    check(binary, a, b, 1e-20)
    check(binary, a, [0]*4, 1e-20, 1e-20)
    check(binary, identity(4), b, 1e-20, 1e-20)
    # Enter and leave the exact Q80 conversion window at both ends.
    for c, route in ((2.0**-28, "refined"), (2.0**-29, "exact"),
                     (2.0**31, "refined"), (2.0**32, "exact")):
        a = [[3*i for i in row] for row in identity(4)]
        a[1][2] = c
        # The last two coordinates are zero, so the large entry contributes
        # exactly zero while still exercising the exponent guard.
        if check(binary, a, [1, -1, 0, 0], 1e-20) != route:
            raise AssertionError(("coefficient range", c, route))
    print("Refinement passed through 64x64, including both tolerances, scaling and rejected proposals.")


def dimension_checks(binary):
    # Include a pivot exchange with the last row and a nonzero last RHS.
    # The triangular systems are nonsingular, with cheap rational oracles.
    for n in (63, 65, 129):
        a = [[3 if i == j else 0 for j in range(n)] for i in range(n)]
        a[-1][0] = 11
        b = [1 + (j % 7) for j in range(n)]
        for eps, rel, expected in ((1e-12, None, "fast"), (1e-20, None, "refined"),
                                   (1e-12, 1e-21, "refined")):
            route = check(binary, a, b, eps, rel, stream=True)
            if route != expected:
                raise AssertionError((n, eps, rel, expected, route))
    # Both encodings have the same stdin layout as the positional API.
    args = [3, 0, 0, 2, 1, -1, 1e-20]
    for raw in (False, True):
        flags = ["--bits"] if raw else []
        words = list(map(bits if raw else str, args))
        r = bits(1e-21) if raw else "1e-21"
        streamed = invoke(binary, 2, *flags, "--stdin", "--rtol", r, data="\n ".join(words))
        if streamed != invoke(binary, 2, *flags, *words, "--rtol", r):
            raise AssertionError(streamed)
    for payload in ("", "1 2", "1 2 3 4", "1 2 bad"):
        if invoke(binary, 1, "--stdin", data=payload) != "malformed":
            raise AssertionError(payload)
    if invoke(binary, 1, "--stdin", 1, data="1 2 3") != "malformed":
        raise AssertionError("mixed input should be rejected")
    print("Variable workspaces, pivot exchanges and streaming passed at 63, 65 and 129 equations.")


def run(binary):
    dimension_checks(binary)
    relative_checks(binary)
    refinement_checks(binary)
    general_checks(binary)
    demo = invoke(binary, 3, 0, 2, 1, 1, -2, -3, 3, -1, 2, 3, 0, -1, "1e-12")
    if demo != "Solved   (17592186044416, 35184372088832, -17592186044416) * 2^(-44)":
        raise AssertionError(demo)
    for args in [(3, 1, 2), (1, 1, 2, 1, 4), ("bad",), (2**64-1, 0)]:
        if invoke(binary, *args) != "malformed":
            raise AssertionError(args)
    cases = [
        ([], [], 1),
        ([[0]], [0], 1),
        ([[3]], [-1], TINY),
        ([[3]], [1], 0),
        ([[TINY]], [BIG], TINY),
        ([[0, 1], [1, 0]], [1, -2], 0.01),
        ([[0, 0, 4], [0, 3, 1], [2, 1, 0]], [1, 2, -1], TINY),
        ([[1, 1, 1], [1, math.nextafter(1, 2), 1], [1, 1, 2]], [1, 0, -1], TINY),
        ([[1, 2, 3], [4, 5, 6], [5, 7, 9]], [1, 1, 2], 1),
        ([[1, 2, 3], [4, 5, 6], [5, 7, 9]], [1, 1, 3], 1),
        ([[0, 1, 1], [0, 2, 1], [0, 1, 3]], [0, 0, 0], 0),
        ([[TINY, BIG, 0], [0, TINY, 0], [0, 0, -2]], [1, BIG, -1], TINY),
        (identity(4), [0, -TINY, BIG, -BIG], -0.0),
        (identity(4), [1, 2, 3, math.inf], 0.1),
        ([[1, 2, 3], [1, math.nan, 2], [1, 0, 3]], [1, 2, 3], 1),
        (identity(3), [1, 2, 3], -TINY),
        (identity(3), [1, 2, 3], math.nan),
        (identity(3), [1, 2, 3], math.inf),
        ([[1, 3, 0], [0, 1, 0], [0, 0, -4]], [2, 0, 0], 0),
        (identity(10), list(range(10)), 0),
    ]
    for case in cases:
        check(binary, *case)
    print(f"Square solver passed the 3x3 demo, four malformed inputs and {len(cases)} boundary cases.")
    # The expected grids distinguish the routes on these cases.
    routes = [
        ("fast", [[3.125, -0.1], [0.7, -4]], [-0.11, 2], 1e-12),
        ("fast", [[0.25, 2], [3, 0.125]], [0.5, 2], 1e-12),
        ("fast", [[-3, TINY], [0.5, 7]], [-1, TINY], 2.0**-40),
        ("fast", [[3]], [1], math.nextafter(2.0**-40, 0)),
        ("fast", [[3]], [1], 2.0**-48),
        ("refined", [[3]], [1], math.nextafter(2.0**-48, 0)),
        ("refined", [[2]], [64], 1e-14),
        ("fast", [[2]], [64], 1e-12),
        ("exact", [[3, -2], [0, 1]], [0.1, 0.1], 1e-9),
        ("exact", [[65537/128, 600], [1, 2]], [1, 2], 1e-12),
        ("refined", [[1024]], [1], 1e-12),
        ("refined", [[0.0001]], [1], 1e-12),
        ("exact", [[1]], [0.1], 1e-12),
        ("exact", [[2, 1], [0, 3]], [0, 0], 1e-12),
    ]
    for route, a, b, eps in routes:
        actual = check(binary, a, b, eps)
        if actual != route:
            raise AssertionError((route, a, b, eps, actual))
    print(f"Checked {len(routes)} fast, refined and exact fallback decisions.")

    # Retain coverage at the previous fixed-workspace limit.
    n = 64
    a = [[4 if i == j else 0.125 if abs(i-j) == 1 else 0 for j in range(n)] for i in range(n)]
    if check(binary, a, list(range(n)), 1e-12) != "fast":
        raise AssertionError("unexpected fallback at workspace limit")
    print("64x64 former workspace boundary passed the rational reference check.")

    # No diagonal shift. These exercise the modular certificate on
    # coefficients that do not generally lie on the fixed-point grid.
    rng = random.Random(1227)
    for n in (2, 4, 6, 8, 10):
        for _ in range(5):
            a = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
            b = [rng.uniform(-1, 1) for _ in range(n)]
            check(binary, a, b, 1e-12)
    print("25 additional dense systems passed exact residual and grid checks.")

    rng = random.Random(405)
    for i in range(80):
        n = 1 + i % 8
        a = [[rng.randint(-7, 7) for _ in range(n)] for _ in range(n)]
        b = [rng.randint(-10, 10) for _ in range(n)]
        if i % 7 == 0 and n > 1:
            a[-1] = a[0][:]
        if i % 5 == 0:
            a[0][0] = 0
        if i % 3 == 0:
            a = [[math.ldexp(float(c), rng.randint(-15, 15)) for c in row] for row in a]
        check(binary, a, b, rng.choice([1e-3, 1e-20, 0, 1, 2.0**-100, BIG]))
    print("80 seeded 1x1 through 8x8 comparisons passed against exact Gauss-Jordan elimination.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        executable = Path(tmp) / "solve"
        shutil.copy(BINARY, executable)
        run(executable)
