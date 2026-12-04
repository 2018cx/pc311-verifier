# SPDX-License-Identifier: Apache-2.0
"""Exercise exact CLI output beyond CPython's default integer string limit."""
from decimal import Decimal
from fractions import Fraction
import json
from math import isqrt, prod
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class LongScoreTests(unittest.TestCase):
    def test_long_score_exclusion_under_default_cpython(self):
        # The CHSH block contributes 4. All other terms have mutually coprime
        # denominators, so the sum's denominator is their product.
        primes = []
        candidate = 2
        while len(primes) < 280:
            if all(candidate % p for p in primes if p <= isqrt(candidate)):
                primes.append(candidate)
            candidate += 1
        powers = []
        for p in primes:
            power = p
            while power * p < 10**24:
                power *= p
            powers.append(power)

        perturbations = iter(zip(powers[::2], powers[1::2]))
        coeff, corr, denominators = [], [], []
        for i in range(12):
            coeff.append([])
            corr.append([])
            for j in range(12):
                if i < 2 and j < 2:
                    a = b = "-1" if i == j == 1 else "1"
                else:
                    p, q = next(perturbations)
                    a, b = f"1/{p}", f"1/{q}"
                    denominators.append(p * q)
                coeff[-1].append(a)
                corr[-1].append(b)

        # The unperturbed slack has minimum eigenvalue 1/100. The symmetric
        # perturbation has norm at most its max row sum, < 1/100.
        self.assertLess(Fraction(6, min(powers)), Fraction(1, 100))
        lam = ["3/4" if k in {0, 1, 12, 13} else "1/100" for k in range(24)]
        target = dict(kind="exclude_by_xor", coefficients=coeff,
                      upper_bound="7/2", correlators=corr)
        denominator = prod(denominators)
        numerator = 4 * denominator + sum(denominator // d for d in denominators)
        # Independent exact conversion, not the verifier's formatter.
        num = format(Decimal(numerator), "f")
        den = format(Decimal(denominator), "f")
        self.assertEqual((len(num), len(den)), (6320, 6319))
        with tempfile.TemporaryDirectory() as path:
            a, b = (Path(path) / f for f in ("target.json", "dual.json"))
            a.write_text(json.dumps(target), encoding="utf-8")
            b.write_text(json.dumps({"lambda": lam}), encoding="utf-8")
            r = subprocess.run([sys.executable, "-E", str(Path(__file__).with_name("verify.py")),
                                str(a), str(b)], text=True, capture_output=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr or r.stdout[:300])
        self.assertEqual(json.loads(r.stdout), dict(valid=True,
                         certified="nonquantum_full_correlators",
                         score=f"{num}/{den}", bound="16/5"))
