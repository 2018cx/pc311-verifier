#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Offline exact verifier for rational bipartite full-correlator/XOR certificates."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re

MAX_BYTES = 262144
MAX_DIM = 24
RATIONAL = re.compile(r"-?(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z", re.ASCII)


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def keys(obj, expected, where):
    require(isinstance(obj, dict) and set(obj) == set(expected.split()), f"{where}: wrong schema")


def rat(x):
    require(isinstance(x, str) and RATIONAL.fullmatch(x), "rational must be an integer or a/b string")
    return Fraction(x)


def decimal_integer(value):
    """Render an integer exactly, keeping every native conversion small."""
    sign = "-" if value < 0 else ""
    value = abs(value)
    parts = []
    while value >= 10**9:
        value, tail = divmod(value, 10**9)
        parts.append(f"{tail:09d}")
    return sign + str(value) + "".join(reversed(parts))


def rational_output(value):
    numerator = decimal_integer(value.numerator)
    if value.denominator == 1:
        return numerator
    return numerator + "/" + decimal_integer(value.denominator)


def vector(row, n, where):
    require(isinstance(row, list) and len(row) == n, f"{where}: wrong length")
    return [rat(x) for x in row]


def matrix(rows, m, n, where):
    require(isinstance(rows, list) and len(rows) == m, f"{where}: wrong row count")
    return [vector(row, n, where) for row in rows]


def dimensions(a):
    require(isinstance(a, list) and a and isinstance(a[0], list) and a[0], "matrix must be nonempty")
    m, n = len(a), len(a[0])
    require(m + n <= MAX_DIM, "combined setting count exceeds implementation limit")
    return m, n


def psd(a):
    """Exact Schur complements. At a zero pivot a nonzero remaining row violates PSD."""
    h = [row[:] for row in a]
    n = len(h)
    if any(h[i][j] != h[j][i] for i in range(n) for j in range(i)):
        return False
    for k in range(n):
        d = h[k][k]
        if d < 0:
            return False
        if d == 0:
            if any(h[k][j] for j in range(k + 1, n)):
                return False
            continue
        for i in range(k + 1, n):
            for j in range(i, n):
                h[i][j] -= h[k][i] * h[k][j] / d
                h[j][i] = h[i][j]
    return True


def verify(target, certificate):
    require(isinstance(target, dict), "target must be an object")
    kind = target.get("kind")
    if kind == "quantum_correlator":
        keys(target, "kind correlators", "target")
        keys(certificate, "gram", "certificate")
        m, n = dimensions(target["correlators"])
        c = matrix(target["correlators"], m, n, "correlators")
        g = matrix(certificate["gram"], m+n, m+n, "gram")
        require(all(g[i][i] == 1 for i in range(m+n)), "Gram diagonal must be one")
        require(all(g[i][m+j] == c[i][j] for i in range(m) for j in range(n)), "Gram cross-block does not match target")
        require(psd(g), "Gram matrix is not symmetric PSD")
        return {"valid": True, "certified": "quantum_realizability_of_full_correlators"}
    if kind in ("xor_upper_bound", "exclude_by_xor"):
        keys(target, "kind coefficients upper_bound" if kind == "xor_upper_bound" else
             "kind coefficients upper_bound correlators", "target")
        keys(certificate, "lambda", "certificate")
        m, n = dimensions(target["coefficients"])
        coefficients = matrix(target["coefficients"], m, n, "coefficients")
        asserted = rat(target["upper_bound"])
        lam = vector(certificate["lambda"], m+n, "lambda")
        bound = sum(lam, Fraction(0))
        require(bound <= asserted, "dual objective exceeds target upper bound")
        slack = [[Fraction(0) for _ in range(m+n)] for _ in range(m+n)]
        for i, v in enumerate(lam):
            slack[i][i] = v
        for i in range(m):
            for j in range(n):
                slack[i][m+j] = slack[m+j][i] = -coefficients[i][j] / 2
        require(psd(slack), "dual slack is not PSD")
        result = {"valid": True, "certified": "xor_upper_bound", "bound": rational_output(bound)}
        if kind == "exclude_by_xor":
            c = matrix(target["correlators"], m, n, "correlators")
            require(all(-1 <= v <= 1 for row in c for v in row), "correlator outside [-1,1]")
            score = sum((coefficients[i][j]*c[i][j] for i in range(m) for j in range(n)), Fraction(0))
            require(score > asserted, "target does not strictly exceed its certified upper bound")
            result.update(certified="nonquantum_full_correlators", score=rational_output(score))
        return result
    raise Invalid("unknown certification kind")


def strict_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def reject_constant(_):
    raise Invalid("nonfinite JSON constant")


def load(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "input exceeds size limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object, parse_constant=reject_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="reviewer-controlled JSON defining the claim")
    parser.add_argument("certificate", help="untrusted JSON witness")
    args = parser.parse_args()
    try:
        verdict = verify(load(args.target), load(args.certificate))
    except (ValueError, OSError, RecursionError) as exc:
        verdict = {"valid": False, "reason": str(exc)}
    print(json.dumps(verdict, ensure_ascii=True, sort_keys=True))
    return 0 if verdict["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
