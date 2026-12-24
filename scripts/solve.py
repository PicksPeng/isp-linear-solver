#!/usr/bin/env python3
"""Run the proved Rattle kernel, then cross-check its output with AnTT."""

import argparse
import json
import math
import struct
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "bazel-bin/solver/solve"
ANTT = ROOT / ".tools/bin/antt"
HEADER = """-- Machine-checked equality with the 2x2 solver whose graph satisfies Target.
from FV.Solver.Evaluate use answer, match_answer, system
from FV.Solver.Solve use Post
from FV.Solver.Interface use execute, read, delivered
from RattleFloats.Ieee use of_bits, binary64
from FV.Solver.Positive use solved, invalid, singular, inconclusive
from RattleFloats.Ieee use fits
from RattleFloats.Value use val, grid_of
from native.Rat use computes
from native.Int use of_nat, neg_of_nat
from std.Path use refl, ◌≡◌

"""
STATUSES = {"singular", "inconclusive", "invalid"}


@dataclass(frozen=True)
class Result:
    status: str
    places: int = 0
    x: int = 0
    y: int = 0


def bits(value):
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def encode_words(words):
    if len(words) != 7 or any(type(w) is not int or not 0 <= w < 2**64 for w in words):
        raise ValueError("Expected seven binary64 bit patterns.")
    return " ".join(map(str, words))


def native_result(words):
    output = subprocess.run(
        [BINARY, "--bits", *encode_words(words).split()], check=True, capture_output=True, text=True, timeout=15
    ).stdout.split()
    if len(output) == 1 and output[0] in STATUSES:
        return Result(output[0])
    if len(output) != 6 or output[0] != "solved":
        raise ValueError("Malformed native response.")
    k, xp, xn, yp, yn = (int(field, 16) for field in output[1:])
    if min(k, xp, xn, yp, yn) < 0:
        raise ValueError("Malformed unsigned output field.")
    return Result("solved", k, xp - xn, yp - yn)


def integer(n):
    return f"(neg_of_nat {-n})" if n < 0 else f"(of_nat {n})"


def certificate(words, result, index):
    # Interpolate only re-encoded integers and a fixed vocabulary, never raw input.
    request = encode_words(words)
    if result.status == "solved":
        term = f"(solved (answer {result.places} {integer(result.x)} {integer(result.y)}))"
        proof = "match_answer _ _ refl refl refl refl"
    elif result.status in STATUSES:
        term, proof = result.status, "refl"
    else:
        raise ValueError("Unknown native result.")
    return (f"pub checked{index} : read (execute {request}) ≡\n"
            f"    {term}\nunfolding val grid_of fits computes\n"
            f"checked{index} = {proof}\n\n"
            f"pub contract{index} : Post (of_bits binary64 {words[6]})\n"
            f"    (system {' '.join(map(str, words[:6]))}) {term}\n"
            f"contract{index} = delivered {request} _ checked{index}\n\n")


@contextmanager
def instance(source):
    """Use a fresh project so concurrent runs never modify the proof library."""
    with tempfile.TemporaryDirectory(dir=ROOT / ".tools") as tmp:
        project = Path(tmp)
        proof = ROOT / "proof"
        config = json.loads((proof / "antt-project.json").read_text())
        config["name"] = "Instance"
        config["mounts"] = {key: str((proof / value).resolve())
                            for key, value in config["mounts"].items()}
        config["mounts"]["FV"] = str(proof)
        (project / "antt-project.json").write_text(json.dumps(config))
        (project / "src").mkdir()
        (project / "src/Lib.antt").write_text(source, encoding="utf-8")
        yield project


def reference(words):
    """Execute the proved function by normalization. The result still goes through certify()."""
    source = """from FV.Solver.Evaluate use Output
from FV.Solver.Interface use execute

pub result : Output
""" + f"result = execute {encode_words(words)}\n"
    with instance(source) as project:
        output = subprocess.run(
            [ANTT, "nf", "--no-cache", "-j", "2", "src/Lib.antt", "result"],
            cwd=project, capture_output=True, text=True, timeout=120, check=True
        ).stdout.split()
    if output:
        output[0] = output[0].removeprefix("FV.Solver.Evaluate.")
    statuses = {"bad": "invalid", "degenerate": "singular", "undecided": "inconclusive"}
    if len(output) == 1 and output[0] in statuses:
        return Result(statuses[output[0]])
    if len(output) != 6 or output[0] != "solution":
        raise ValueError("Unexpected reference evaluation.")
    k, xp, xn, yp, yn = map(int, output[1:])
    return Result("solved", k, xp-xn, yp-yn)


def certify(cases):
    """Each declaration proves equality of the full observation, including both digits."""
    if not cases:
        raise ValueError("No results to check.")
    source = HEADER + "".join(certificate(w, out, i) for i, (w, out) in enumerate(cases))
    with instance(source) as project:
        check = subprocess.run(
            [ANTT, "check", "--no-cache", "-j", "2", "src/Lib.antt"],
            cwd=project, capture_output=True, text=True, timeout=120,
        )
        if check.returncode:
            raise RuntimeError("AnTT rejected the result or could not finish checking.\n"
                               + (check.stdout + check.stderr)[:3000])
    return source


def residual(data, result):
    a, b, c, d, u, v, eps = map(Fraction, data)
    den = 1 << result.places
    x, y = Fraction(result.x, den), Fraction(result.y, den)
    error = max(abs(a*x + b*y - u), abs(c*x + d*y - v))
    if error > eps:
        raise RuntimeError("Independent residual check failed.")
    return x, y, error


def approximate(q):
    with localcontext() as ctx:
        ctx.prec = 15
        return str(Decimal(q.numerator) / Decimal(q.denominator))


def binary64(token):
    x = float(token)
    if math.isfinite(x) and x == 0 and Decimal(token) != 0:
        raise ValueError(f"{token} underflows to zero in binary64.")
    return x


def main():
    parser = argparse.ArgumentParser(
        description="Solve a*x + b*y = u and c*x + d*y = v with absolute tolerance eps.",
        usage="%(prog)s [--reference] [--certificate FILE] -- a b c d u v eps",
    )
    parser.add_argument("--reference", action="store_true", help="run the proved AnTT function directly")
    parser.add_argument("--certificate", type=Path, help="save the checked AnTT module to a new file")
    parser.add_argument("data", nargs=7, metavar="number")
    args = parser.parse_args()
    try:
        data = list(map(binary64, args.data))
        words = list(map(bits, data))
        out = reference(words) if args.reference else native_result(words)
        source = certify([(words, out)])
        if out.status == "solved":
            x, y, error = residual(data, out)
        if args.certificate:
            with args.certificate.open("x", encoding="utf-8") as file:
                file.write(source)
        print(f"{out.status.capitalize()} (AnTT cross-check passed)")
        if out.status == "solved":
            print(f"Exact output    ({out.x}, {out.y}) × 2^(-{out.places})")
            print(f"Approximation   ({approximate(x)}, {approximate(y)})")
            print(f"Max residual    {approximate(error)}")
            print(f"Tolerance       {data[6]!r}")
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"No result released. {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
