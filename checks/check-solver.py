#!/usr/bin/env python3
"""Replay the paper's independent AnTT supplement and solver examples."""
import argparse
import csv
import json
import os
from fractions import Fraction as Q
from pathlib import Path
import shutil
from statistics import median
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FV = HERE.parent
SOLVE = FV / "bazel-bin/solver/solve"


def check_executable():
    """Rattle publishes a copy of the verdict file for this verified target."""
    verdict = SOLVE.with_suffix(".verdict")
    image = SOLVE.read_bytes()
    assert image == verdict.read_bytes(), "Executable differs from the Rattle verdict"
    # ELF64, little-endian, EM_X86_64.
    assert image[:6] == b"\x7fELF\x02\x01" and int.from_bytes(image[18:20], "little") == 62
    print(f"The executed x86-64 ELF matches {verdict.name} ({len(image)} bytes).")


def check_proofs():
    proof = FV / "proof"
    checker = FV / ".tools/bin/antt"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        spec = json.loads((proof / "antt-project.json").read_text())
        spec["name"] = "Paper"
        mounts = {name: str((proof / path).resolve()) for name, path in spec["mounts"].items()}
        spec["mounts"] = dict(mounts, FV=str(proof))
        (root / "antt-project.json").write_text(json.dumps(spec))
        (root / "src").mkdir()
        shutil.copy(HERE / "ISPWithdrawal.antt", root / "src/Lib.antt")
        for project in (proof, root):
            subprocess.run([checker, "check", "--no-cache", "-j", "2", "src"],
                           cwd=project, check=True, env=dict(os.environ, ANTT_CACHE_DIR=tmp))


def word(x):
    """Require exact conversion for the dyadic witnesses in the paper."""
    assert Q(float(x)) == Q(x)
    return str(struct.unpack(">Q", struct.pack(">d", x))[0])


def solve(matrix, rhs, absolute, relative=None):
    n = len(rhs)
    cmd = [SOLVE, "--square", str(n), "--bits", "--stdin"]
    if relative is not None:
        cmd += ["--rtol", word(relative)]
    data = [v for row in matrix for v in row] + rhs + [absolute]
    result = subprocess.check_output(cmd, input=" ".join(map(word, data)), text=True).split()
    assert result[0] == "solved" and len(result) == 2 + 2*n, result[:3]
    k, *fields = [int(v, 16) for v in result[1:]]
    x = [Q(p - q, 2**k) for p, q in zip(fields[::2], fields[1::2])]
    residual = max(abs(sum(a*t for a, t in zip(row, x)) - b) for row, b in zip(matrix, rhs))
    assert residual <= Q(absolute)
    if relative is not None:
        scale = max(sum(map(abs, row)) for row in matrix) + max(map(abs, rhs))
        assert residual <= Q(relative)*scale
        if not any(rhs):
            assert not any(x)
    print(f"n={n}  grid=2^-{k}  exact residual={residual}")
    return x


def examples():
    n = 64
    A = [[1 if i == j or j == n-1 else -1 if j < i else 0 for j in range(n)] for i in range(n)]
    b = list(map(sum, A))
    for order in (list(range(n)), [1, 0, *range(2, n)]):
        assert solve([A[i] for i in order], [b[i] for i in order], 1e-12) == [1]*n
    assert 3*(1/3) - 1 == 0 and abs(3*Q(1/3)-1) == Q(1, 2**54)
    assert abs(3*Q(24019198012642645, 2**56) - 1) == Q(1, 2**56)
    solve([[3, 0], [0, 1]], [1, 0], Q(1, 2**56))
    d, t = Q(1, 2**60), Q(1, 2**40)
    for b, candidate in [(3*d, 0), (0, d)]:
        error = abs(3*candidate - b)
        assert error == 3*d and t*abs(b) < error <= min(t, t*(3+abs(b)))
        assert solve([[3]], [b], t, t) == [0]


ARCHIVE = FV / "bench" / "data"


def check_recorded_comparison():
    """Check the two residual thresholds and matched solver times in Section 3.5."""
    rows = []
    for suite in ("small", "large"):
        with (ARCHIVE / f"refined_{suite}.csv").open() as f:
            rows.extend(csv.DictReader(f))
    methods = ("rattle", "matlab", "scipy")
    assert len(rows) == 99
    for tolerance, total, expected in (("1e-12", 58, (58, 58, 58)),
                                       ("1e-20", 41, (41, 0, 0))):
        group = [r for r in rows if Q(r["atol"]) == Q(tolerance)]
        assert len(group) == total
        # The benchmark driver compared exact fractions before writing rounded
        # residuals. Check that the saved pass flags and residuals agree.
        for r in group:
            for method in methods:
                passed = Q(r[f"{method}_residual"]) <= Q(tolerance)
                assert int(r[f"{method}_pass"]) == passed
        counts = tuple(sum(int(r[f"{m}_pass"]) for r in group) for m in methods)
        assert counts == expected
        print(f"Recorded {tolerance}, {total} cases: {dict(zip(methods, counts))}")

    samples = [r for r in rows if r["family"] == "unshifted" and r["n"] == "64"
               and Q(r["atol"]) == Q("1e-20")]
    assert sorted(r["sample"] for r in samples) == ["0", "1", "2"]
    times = [median(Q(r[f"{m}_ns"]) for r in samples) for m in methods]
    assert times == [1088829, 35020, Q("59017.757")]
    print("Recorded n=64 median microseconds:",
          {m: round(t / 1000) for m, t in zip(methods, times)})


def check_recorded_timings():
    """Recompute the reported medians from the archived numerical runs."""
    paired = []
    for filename in ("paired_large.csv", "refined_large.csv"):
        with (ARCHIVE / filename).open() as f:
            group = [r for r in csv.DictReader(f) if r["family"] == "unshifted"
                     and r["n"] == "64" and Q(r["atol"]) == Q("1e-20")]
        assert sorted(r["sample"] for r in group) == ["0", "1", "2"]
        assert all(r["single_call"] == "1" and r["rattle_pass"] == "1"
                   and Q(r["rattle_residual"]) <= Q(r["atol"]) for r in group)
        paired.append(median(int(r["rattle_ns"]) for r in group))
    print(f"Recorded n=64, tolerance 1e-20: {paired[0]/1e9:.2f} s to {paired[1]/1e6:.2f} ms")
    assert paired == [11439607149, 1088829]
    with (ARCHIVE / "dimensions.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 30 and all(Q(r["residual"]) <= Q(r["bound"]) for r in rows)
    (dense,) = [r for r in rows if r["family"] == "dense" and r["n"] == "1024"
                and Q(r["atol"]) == Q("1e-20") and not r["rtol"]]
    assert dense["samples"] == "3" and int(dense["median_ns"]) == 1742379532
    print(f'Recorded n=1024, tolerance 1e-20: {int(dense["median_ns"])/1e9:.2f} s')


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions to run these checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records-only", action="store_true",
                        help="audit saved benchmark summaries using only the Python standard library")
    args = parser.parse_args()
    if not args.records_only:
        check_executable()
        check_proofs()
        examples()
    check_recorded_comparison()
    check_recorded_timings()
