"""Compare both verified routes against standard binary64 calls on paired inputs."""
import argparse
import csv
from fractions import Fraction
from statistics import median

from compare import ROOT, matlab, np, rattle, residual, scipy_solve
from general import cases, unshifted_cases


def matrices():
    for family, a, b, _, _ in unshifted_cases():
        yield "unshifted", int(family.split("-")[1]), np.asfortranarray(a), np.array(b)
    for family, a, b, _, _ in cases(True):
        if family == "dense" and len(b) in (4, 6, 8, 10, 16):
            yield "shifted", 0, np.asfortranarray(a), np.array(b)
            yield "scaled", 0, 2048*np.asfortranarray(a), np.array(b)


def large_matrices():
    """Reuse the original comparison seeds and include an intermediate 48x48 size."""
    for n in (16, 32, 48, 64):
        for sample in range(3):
            rng = np.random.default_rng(1000*sample + 522 + n)
            a = np.asfortranarray(rng.uniform(-1, 1, (n, n)))
            b = rng.uniform(-1, 1, n)
            shifted = a + n*np.eye(n, order="F")
            yield "unshifted", sample, a, b
            yield "shifted", sample, shifted, b
            yield "scaled", sample, 2048*shifted, b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large", action="store_true", help="time 16 through 64, three matrices per family")
    parser.add_argument("--repeat", action="store_true", help="also measure warm calls for the expensive cases")
    args = parser.parse_args()
    problems = list(large_matrices() if args.large else matrices())
    output = ROOT / ("bench/paired_large.csv" if args.large else "bench/paired.csv")
    if args.repeat:
        output = ROOT / ("bench/refined_large.csv" if args.large else "bench/refined_small.csv")
    results = matlab([(*case, None) for case in problems])
    rows = []
    for (kind, sample, a, b), ml in zip(problems, results, strict=True):
        fixed = {"matlab": ml, "scipy": scipy_solve(a, b)}
        for eps in ([1e-12] if kind == "scaled" else [1e-12, 1e-20]):
            # For costly solves take one timed call per independent matrix.
            single = args.large and len(b) >= 32 and (eps == 1e-20 or kind == "scaled")
            ns, x, k = rattle(a, b, eps, single=single)
            row = dict(family=kind, n=len(b), sample=sample, atol=eps, places=k)
            for name, (time_ns, answer) in dict(fixed, rattle=(ns, x)).items():
                err = residual(a, b, answer)
                row[name+"_ns"] = time_ns
                row[name+"_residual"] = float(err)
                row[name+"_pass"] = int(err <= Fraction(eps))
            assert row["rattle_pass"]
            if args.repeat:
                warm = ns
                if single:
                    warm, x2, k2 = rattle(a, b, eps)
                    if x != x2 or k != k2:
                        raise AssertionError("inconsistent single and repeated solves")
                row["rattle_warm_ns"] = warm
            if args.large:
                row["single_call"] = int(single)
                print(kind, len(b), sample, eps, round(ns/1e6, 3), "ms", k, flush=True)
            rows.append(row)
    with output.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for key in dict.fromkeys((r["family"],r["atol"],r["n"]) for r in rows):
        group = [r for r in rows if (r["family"],r["atol"],r["n"]) == key]
        names = ("rattle", "matlab", "scipy")
        t = [median(r[s+"_ns"] for r in group)/1000 for s in names]
        print(*key, "us", *(round(v,3) for v in t),
              "ratio", *(round(t[0]/v,2) for v in t[1:]),
              "passed", *(sum(r[s+"_pass"] for r in group) for s in names),
              "places", *(r["places"] for r in group))


if __name__ == "__main__":
    main()
