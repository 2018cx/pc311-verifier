# SPDX-License-Identifier: Apache-2.0
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

d = Path(__file__).resolve().parent
sys.path.insert(0, str(d))
from verify import verify, psd, Invalid


def fixture(stem):
    return json.loads((d / (stem + ".json")).read_text())


class Certificates(unittest.TestCase):
    def test_rank_two_singular_gram(self):
        self.assertTrue(verify(fixture("chsh_quantum"), fixture("chsh_gram"))["valid"])

    def test_valid_upper(self):
        self.assertEqual(verify(fixture("chsh_upper"), fixture("chsh_dual"))["bound"], "17/6")

    def test_pr_is_excluded(self):
        self.assertEqual(verify(fixture("pr_exclusion"), fixture("chsh_dual"))["score"], "4")

    def test_false_pr_gram_matching_cross_block(self):
        impostor = {"gram": [["1", "0", "1", "1"], ["0", "1", "1", "-1"],
                             ["1", "1", "1", "0"], ["1", "-1", "0", "1"]]}
        with self.assertRaisesRegex(Invalid, "not symmetric PSD"):
            verify(fixture("pr_membership_false"), impostor)

    def test_too_strong_bound(self):
        claim = fixture("chsh_upper")
        claim["upper_bound"] = "14/5"
        with self.assertRaisesRegex(Invalid, "slack is not PSD"):
            verify(claim, fixture("chsh_bad_dual"))

    def test_forged_smaller_bound(self):
        claim = fixture("chsh_upper")
        claim["upper_bound"] = "14/5"
        with self.assertRaisesRegex(Invalid, "dual objective"):
            verify(claim, fixture("chsh_dual"))

    def test_exact_boundary_zero_pivot(self):
        self.assertTrue(psd([[F(0), F(0)], [F(0), F(4)]]))
        self.assertFalse(psd([[F(0), F(1, 10**20)], [F(1, 10**20), F(4)]]))
        self.assertTrue(psd([[F(1), F(1)], [F(1), F(1)]]))

    def test_asymmetric_gram(self):
        cert = fixture("chsh_gram")
        cert["gram"][2][0] = "0"
        with self.assertRaisesRegex(Invalid, "not symmetric"):
            verify(fixture("chsh_quantum"), cert)

    def test_wrong_gram_binding(self):
        cert = fixture("chsh_gram")
        cert["gram"][0][2] = cert["gram"][2][0] = "0"
        with self.assertRaisesRegex(Invalid, "does not match target"):
            verify(fixture("chsh_quantum"), cert)

    def test_gram_nonunit(self):
        cert = fixture("chsh_gram")
        cert["gram"][0][0] = "2"
        with self.assertRaisesRegex(Invalid, "diagonal"):
            verify(fixture("chsh_quantum"), cert)

    def test_cannot_exclude_quantum_witness(self):
        claim = fixture("pr_exclusion")
        claim["correlators"] = fixture("chsh_quantum")["correlators"]
        with self.assertRaisesRegex(Invalid, "does not strictly exceed"):
            verify(claim, fixture("chsh_dual"))

    def test_contestant_cannot_override_game(self):
        cert = fixture("chsh_dual")
        cert["coefficients"] = [["0"]]
        with self.assertRaisesRegex(Invalid, "wrong schema"):
            verify(fixture("chsh_upper"), cert)

    def test_ragged_and_decimal_and_nonfinite(self):
        for row in (["1"], [0.5, "1"], ["NaN", "1"], ["3/0","1"]):
            target = fixture("chsh_upper")
            target["coefficients"][1] = row
            with self.subTest(row=row), self.assertRaises(Invalid):
                verify(target, fixture("chsh_dual"))

    def test_cli_duplicate_key_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text('{"lambda":[],"lambda":[]}')
            r = subprocess.run([sys.executable, str(d/"verify.py"), str(d/"chsh_upper.json"), str(p)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("duplicate", json.loads(r.stdout)["reason"])

    def test_cli_scalar_input_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text('null')
            r = subprocess.run([sys.executable, str(d/"verify.py"), str(p), str(d/"chsh_dual.json")],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertFalse(json.loads(r.stdout)["valid"])

    def test_psd_against_independent_principal_minor_oracle(self):
        def determinant(a, ids):
            def term(permutation):
                parity = sum(p > q for p, q in itertools.combinations(permutation,2))
                v = (-1)**parity
                for i,j in zip(ids,permutation):
                    v *= a[i][j]
                return v
            return sum(map(term,itertools.permutations(ids)))
        rng = random.Random(311)
        for t in range(400):
            n = rng.randint(1,4)
            b = [[F(rng.randint(-4,4), rng.randint(1,5)) for _ in range(n)] for _ in range(n)]
            if t%2:
                a = [[sum((b[i][k]*b[j][k] for k in range(n)), F(0)) for j in range(n)]
                     for i in range(n)]
            else:
                a = [[b[min(i,j)][max(i,j)] for j in range(n)] for i in range(n)]
            truth = all(determinant(a,ids)>=0 for k in range(1,n+1)
                        for ids in itertools.combinations(range(n), k))
            self.assertEqual(psd(a),truth)


if __name__ == "__main__":
    unittest.main()
