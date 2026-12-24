"""Trace the signed-pair elimination recurrence outside the timed runs."""
import csv

from compare import cases
from outputs import result_path


def encode(x):
    a, b = x.as_integer_ratio()
    y = (a << 1074) // b
    return (max(0, y), max(0, -y))


def multiply(x, y):
    p, n = x
    q, m = y
    return p*q+n*m, p*m+n*q


def minor(a, b, c, d):
    l, r = multiply(a, d), multiply(b, c)
    return l[0]+r[1], l[1]+r[0]


def trim(row):
    mask = 0
    for p, n in row:
        mask |= p | n
    shift = min(64, ((mask & -mask).bit_length()-1)//32)*32 if mask else 2048
    return [(p >> shift, n >> shift) for p, n in row]


def trace(matrix, rhs):
    m = [list(map(encode, [*row, b])) for row, b in zip(matrix, rhs)]
    d = (1, 0)
    widths = []
    while m:
        m = [trim(r) for r in m]
        widths.append(max(v.bit_length() for r in m for pair in r for v in pair))
        p = m.pop(next(i for i, r in enumerate(m) if r[0][0] != r[0][1]))
        d = multiply(p[0], d)
        m = [[minor(p[0], r[0], c, v) for c, v in zip(p[1:], r[1:])] for r in m]
    return widths, max(v.bit_length() for v in d)


if __name__ == "__main__":
    with result_path("widths.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["family", "n", "sample", "denominator_component_bits", "max_bits_by_step"])
        for family, i, a, b, eps in cases():
            widths, d = trace(a, b)
            writer.writerow([family, len(b), i, d, " ".join(map(str, widths))])
