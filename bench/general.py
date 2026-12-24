"""Measure the current solver on inputs from the exact elimination study."""
import argparse
import csv
import random
import struct
import subprocess
from fractions import Fraction
from pathlib import Path
from statistics import median

from outputs import result_path


def cases(extended):
    for n in [2, 4, 6, 8, 10] + ([12, 16] if extended else []):
        rng = random.Random(382 + n)
        a = [[rng.uniform(-1, 1) + (n if i == j else 0) for j in range(n)] for i in range(n)]
        b = [rng.uniform(-1, 1) for _ in range(n)]
        yield "dense", a, b, 1e-20, None
        if n in (4, 8):
            yield "dual", a, b, 1e-25, 1e-30
            yield "precision", a, b, 2.0**-200, None
            yield "large", [[c*2048 for c in row] for row in a], b, 1e-12, None
            yield "integer", [[round(c*8) for c in row] for row in a], b, 1e-20, None
    yield "subnormal", [[3.0]], [1.0], 2.0**-1074, None
    yield "pivot", [[0, 2, 1], [1, -2, -3], [3, -1, 2]], [3, 0, -1], 1e-20, None


def unshifted_cases():
    """Independent dense matrices without the diagonal boost."""
    for n in (4, 6, 8, 10):
        for sample in range(3):
            rng = random.Random(8110 + 3*n + sample)
            a = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
            b = [rng.uniform(-1, 1) for _ in range(n)]
            yield f"unshifted-{sample}", a, b, 1e-20, None


def bits(v):
    return str(struct.unpack(">Q", struct.pack(">d", v))[0])


def measure(binary, family, a, b, eps, rel):
    n = len(b)
    words = [v for row in a for v in row] + b + [eps] + ([] if rel is None else [rel])
    count = 3 if n >= 10 else 7 if n >= 8 else 11
    cmd = [binary, str(n), str(count+1), *map(bits, words)]
    lines = subprocess.check_output(cmd, text=True, timeout=120).splitlines()
    timings = []
    answers = set()
    for line in lines:
        ns, k, *digits = line.split()
        k = int(k, 16)
        vals = [int(word, 16) for word in digits]
        if len(vals) != 2*n:
            raise AssertionError(line)
        x = tuple(Fraction(p-q, 1 << k) for p, q in zip(vals[::2], vals[1::2]))
        answers.add((k, x))
        timings.append(int(ns))
    if len(answers) != 1 or len(timings) != count+1:
        raise AssertionError("unexpected result count")
    k, x = answers.pop()
    residual = max(abs(sum(Fraction(c)*v for c, v in zip(row, x))-rhs)
                   for row, rhs in zip(a, map(Fraction, b)))
    bound = Fraction(eps)
    if rel is not None:
        norm_a = max(sum(abs(Fraction(c)) for c in row) for row in a)
        norm_b = max(abs(Fraction(c)) for c in b)
        bound = min(bound, Fraction(rel)*(norm_a+norm_b)) if norm_b else 0
    if residual > bound:
        raise AssertionError((family, n, residual, bound))
    return dict(case=family, n=n, atol=eps, rtol=rel, places=k, samples=count,
                median_ns=median(timings[1:]), residual=str(residual))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="bazel-bin/bench/time_square")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--extended", action="store_true", help="also time n=12 and n=16")
    group.add_argument("--unshifted", action="store_true", help="run the independent dense sample")
    parser.add_argument("--output", type=Path, help="override the CSV path under .tools/results/")
    args = parser.parse_args()
    name = "general_extended.csv" if args.extended else "general.csv"
    if args.unshifted:
        name = "unshifted.csv"
    with result_path(name, args.output).open("w", newline="") as file:
        writer = None
        inputs = unshifted_cases() if args.unshifted else cases(args.extended)
        for case in inputs:
            row = measure(args.binary, *case)
            if writer is None:
                writer = csv.DictWriter(file, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            file.flush()
            print(row["case"], row["n"], round(row["median_ns"]/1e6, 4), "ms", flush=True)
