"""Integration, independent oracle, and negative checks for the certified solver."""

import math
import random
import struct
import subprocess
import tempfile
import shutil
import sys
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from solve import BINARY, Result, bits, native_result, certify, reference, residual


def expected(data):
    if not all(map(math.isfinite, data)) or data[-1] < 0:
        return Result("invalid")
    a, b, c, d, u, v, eps = map(Fraction, data)
    det = a*d - b*c
    if not det:
        return Result("singular")
    # The oracle solves first, including the exact-copy branch.
    x, y = (d*u - b*v)/det, (a*v - c*u)/det
    if (x, y) == (u, v):
        k = 1074
    elif not eps:
        return Result("inconclusive")
    else:
        k = (max(abs(a)+abs(b), abs(c)+abs(d)) // eps).bit_length()
    return Result("solved", k, math.floor(x * 2**k), math.floor(y * 2**k))


def compare(data):
    words = [bits(v) for v in data]
    result = native_result(words)
    oracle = expected(data)
    if result != oracle:
        raise AssertionError((data, result, oracle))
    if result.status == "solved":
        residual(data, result)
    return words, result


def reject(words, wrong):
    try:
        certify([(words, wrong)])
    except RuntimeError as exc:
        # A timeout, syntax error or broken environment is not evidence of rejection.
        if "TypeMismatch" not in str(exc):
            raise
    else:
        raise AssertionError("A modified answer was accepted")


def standalone():
    # Run the binary in isolation without Python, AnTT or Rattle on its PATH.
    examples = [
        ("3 0 0 1 1 0 1.3877787807814457e-17", "Solved   (96076792050570581, 0) * 2^(-58)"),
        ("2 1 1 -1 1 2 1e-9", "Solved   (4294967296, -4294967296) * 2^(-32)"),
        ("1 2 2 4 1 2 0.01", "singular"),
        ("3 0 0 1 1 0 0", "inconclusive"),
        ("1 2 3 4 nan 0 0.5", "invalid"),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        binary = shutil.copy(BINARY, Path(tmp) / "solve")
        for args, expect in examples:
            actual = subprocess.run([binary, *args.split()], cwd=tmp, env={"PATH": ""},
                                    text=True, capture_output=True, check=True, timeout=15)
            if actual.stdout.strip() != expect:
                raise AssertionError((args, actual.stdout, expect))
    print("Standalone executable passed all five isolated command-line checks.")


def run():
    standalone()
    tiny, big = 2.0**-1074, sys.float_info.max
    cases = [
        (3, 0, 0, 1, 1, 0, 2.0**-56),
        (0, 1, 1, 0, 2, 5, 0.001),
        (1, 2, 2, 4, 0, 1, 1),
        (0, 0, 0, 0, 0, 0, 1),
        (0, 0, -2, 4, 0, 0, 0),
        (3, 0, 0, 1, 1, 0, 0),
        (1, 0, 0, 1, -tiny, big, -0.0),
        (-2, 1, 3, 1, 0, 0, 0),
        (1, 1, 1, math.nextafter(1, 2), 3, -2, 2.0**-53),
        (1, -1, -1, 2, 3, 4, big),
        (3, 0, 0, 1, -1, 1, tiny),
        (tiny, big, 0, tiny, 1, big, tiny),
        (big, big, -big, big, tiny, big, tiny),
        (big, -tiny, 0, -tiny, tiny, -big, tiny),
        (-tiny, 0, 0, tiny, big, 1, 1),
        (1, 0, 0, 1, 3, 4, -tiny),
        (1, 0, 0, 1, 3, 4, math.inf),
        (math.nan, 0, 0, 1, 1, 1, 1),
        (1, 0, 0, 1, -math.inf, 1, 0),
        (3, -2, 4, -5, 1, -2, 1e-30),
    ]
    checked = [compare(row) for row in cases]
    certify(checked)
    print(f"AnTT confirmed {len(checked)} complete native outcomes.")
    words, result = checked[0]
    if reference(words) != result:
        raise AssertionError("Direct execution and native result disagree.")
    for wrong in [replace(result, x=result.x+1), replace(result, places=result.places+1),
                  Result("inconclusive")]:
        reject(words, wrong)
    print("AnTT rejected a changed digit, scale and status.")

    rng = random.Random(404)
    def arbitrary():
        return struct.unpack(">d", rng.getrandbits(64).to_bytes(8, "big"))[0]
    for index in range(100):
        if index < 50:
            vals = [rng.randint(-8, 8) for _ in range(6)]
            eps = rng.choice([tiny, 1e-10, 0, 1, 99])
        else:
            vals = [arbitrary() for _ in range(6)]
            eps = abs(arbitrary())
        compare([*vals, eps])
    print("100 additional seeded comparisons passed against Python fractions.")


if __name__ == "__main__":
    run()
