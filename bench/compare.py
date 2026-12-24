"""Time three warm in-memory dense solvers on identical binary64 inputs."""
import csv
import os
import subprocess
import time
from fractions import Fraction
from pathlib import Path
from statistics import median

from outputs import result_path

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"

import numpy as np
import scipy
from scipy import io, linalg

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT = ROOT / ".tools"
OUT.mkdir(exist_ok=True)


def cases():
    for family, sizes in (("fractional", [2, 4, 6, 8, 10]), ("integer", [8, 10]), ("strict", [6])):
        for n in sizes:
            for sample in range(3):
                rng = np.random.default_rng(1000*sample + 522 + n)
                a = rng.uniform(-1, 1, (n, n))
                a[np.diag_indices(n)] += n
                b = rng.uniform(-1, 1, n)
                if family == "integer":
                    a = np.rint(8*a)
                    b = np.rint(8*b)
                eps = 1e-20 if family == "strict" else 1e-12
                yield family, sample, np.asfortranarray(a), b, eps


def dense_cases():
    """Additional dense problems with no diagonal shift."""
    rng = np.random.default_rng(1227)
    for n in (2, 4, 6, 8, 10):
        for sample in range(3):
            a = rng.uniform(-1, 1, (n, n))
            b = rng.uniform(-1, 1, n)
            yield "dense", sample, np.asfortranarray(a), b, 1e-12


def additional_cases():
    """Probe larger systems and repeat the 10x10 shifted sample at tighter tolerance."""
    for n in (10, 16, 32, 64):
        for sample in range(3):
            rng = np.random.default_rng(1000*sample + 522 + n)
            a = rng.uniform(-1, 1, (n, n))
            b = rng.uniform(-1, 1, n)
            if n > 10:
                yield "dense", sample, np.asfortranarray(a), b, 1e-12
            a[np.diag_indices(n)] += n
            family, eps = ("tight", 1e-14) if n == 10 else ("fractional", 1e-12)
            yield family, sample, np.asfortranarray(a), b, eps


def matlab(inputs):
    a = np.empty((len(inputs), 1), dtype=object)
    b = np.empty_like(a)
    for i, (_, _, matrix, rhs, _) in enumerate(inputs):
        a[i, 0], b[i, 0] = matrix, rhs[:, None]
    io.savemat(OUT / "bench-cases.mat", {"A": a, "b": b})
    subprocess.run(["matlab", "-nodisplay", "-singleCompThread", "-batch",
                    "addpath('bench'); compare_matlab"], check=True, timeout=120)
    data = io.loadmat(OUT / "bench-matlab.mat")
    return [(median(t), x[0].ravel()) for t, x in zip(data["ns"], data["x"])]


def scipy_solve(a, b):
    for _ in range(40):
        x = linalg.solve(a, b)
    samples = []
    for _ in range(7):
        start = time.perf_counter_ns()
        for _ in range(1000):
            x = linalg.solve(a, b)
        samples.append((time.perf_counter_ns() - start) / 1000)
    return median(samples), x


def rattle(a, b, eps, *, single=False):
    n = len(b)
    words = np.r_[a.ravel(), b, eps].view(np.uint64)
    # Probe first so a failed fast check cannot trigger hundreds of exact solves.
    probe = ["bazel-bin/bench/time_square", str(n), "1", *map(str, words)]
    if single:
        warmups, repeats = 0, 1
        lines = subprocess.check_output(probe, timeout=300, text=True).splitlines()
    else:
        first = subprocess.check_output(probe, timeout=90, text=True).split()
        quick = int(first[0]) < 500_000
        warmups, repeats = (10, 201) if quick else (1, 7)
        cmd = ["bazel-bin/bench/time_square", str(n), str(warmups + repeats), *map(str, words)]
        lines = subprocess.check_output(cmd, timeout=90, text=True).splitlines()
    timings, answers = [], []
    for line in lines:
        ns, *fields = line.split()
        k, *digits = [int(v, 16) for v in fields]
        if len(digits) != 2*n or not 0 < int(ns):
            raise ValueError(line)
        timings.append(int(ns))
        answers.append([Fraction(p-q, 1 << k) for p, q in zip(digits[::2], digits[1::2])])
    if len(timings) != warmups + repeats or any(x != answers[0] for x in answers):
        raise ValueError(lines)
    if not single and int(first[1], 16) != k:
        raise ValueError("inconsistent output scale")
    return median(timings[warmups:]), answers[0], k


def residual(a, b, x):
    # Recompute exactly on stored bits. No rounding during the residual check.
    return max(abs(sum(Fraction(ai)*Fraction(xi) for ai, xi in zip(row, x)) - Fraction(bi))
               for row, bi in zip(a, b))


def main():
    inputs = [*cases(), *dense_cases(), *additional_cases()]
    print("NumPy", np.__version__, "SciPy", scipy.__version__,
          scipy.show_config(mode="dicts")["Build Dependencies"]["blas"]["version"])
    ml = matlab(inputs)
    rows = []
    for (family, sample, a, b, eps), matlab_result in zip(inputs, ml, strict=True):
        out = dict(family=family, n=len(b), sample=sample, eps=eps, cond2=float(np.linalg.cond(a)))
        ns_r, x_r, out["rattle_places"] = rattle(a, b, eps)
        for name, (ns, x) in (("matlab", matlab_result), ("scipy", scipy_solve(a, b)),
                              ("rattle", (ns_r, x_r))):
            error = residual(a, b, x)
            out[name+"_ns"] = ns
            out[name+"_residual"] = float(error)
            out[name+"_pass"] = int(error <= Fraction(eps))
        if not out["rattle_pass"]:
            raise AssertionError(out)
        rows.append(out)
        print(family, len(b), sample, *(round(out[name+"_ns"]/1000, 2) for name in ("rattle","scipy","matlab")))
    with result_path("results.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for family, n in dict.fromkeys((r["family"],r["n"]) for r in rows):
        group = [r for r in rows if (r["family"],r["n"]) == (family,n)]
        print(family, n, "median us", *(round(median(r[s+"_ns"] for r in group)/1000, 3)
                                       for s in ("rattle","scipy","matlab")))


if __name__ == "__main__":
    main()
