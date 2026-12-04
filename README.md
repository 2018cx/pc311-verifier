# PC-311: exact verification of full Bell correlators and XOR bounds

Contribution by Xiao Cui (Independent researcher, @2018cx), with AI-assisted implementation and tests. This candidate has not been accepted by Physics Commons. This is a restricted checker, not a solution to PC-311.

## Verified claims

Input is a **reviewer-controlled** target JSON and a separate untrusted certificate JSON. Never let the certificate choose or overwrite the target. All quantities are exact rationals encoded as strings. No dependencies beyond the Python standard library; no network or model calls.

| Target kind | Target payload | Witness payload | What a valid result proves |
|---|---|---|---|
| `quantum_correlator` | `correlators`: rectangular E | `gram`: full symmetric matrix G, Alice settings then Bob settings | These full ±1 correlators admit a quantum realization with unbiased marginals. |
| `xor_upper_bound` | `coefficients`: rectangular M, `upper_bound`: U | `lambda`: real rational diagonal entries | The unnormalized XOR score Σ M[x,y]E[x,y] is at most U for quantum full correlators. |
| `exclude_by_xor` | both M,U and E as above | the same dual witness | The specified E strictly exceeds the certified bound and is not quantum-realizable. |

Every target additionally has `kind`. Fields outside the listed schema fail. A failed or absent witness is **not** evidence of non-realizability. Maximum combined settings: 24; file limit: 256 KiB each. Each input numerator and denominator is limited to 24 decimal digits, excluding the numerator’s optional minus sign; denominators must be positive. These parser limits do not truncate output: scores and bounds are returned as exact reduced rational strings, or as integer strings when the reduced denominator is one. Inputs represent exact, not experimental, probabilities or estimates.

## Soundness

For bipartite full two-outcome correlators, Tsirelson's vector representation identifies the realizable E with cross inner products of finite real unit-vector families. The checker verifies that G has the required cross-block, unit diagonal and positive semidefiniteness (PSD), giving such vectors by Gram factorization. Shared outcome flips preserve E and make the marginals unbiased. This says nothing about nonzero marginals supplied separately.

For an XOR payoff M let W be the symmetric block matrix whose off-diagonal blocks are M/2 and its transpose, with zero diagonal blocks. For every feasible G, its score is tr(WG). A witness λ verifies S = diag(λ) − W is PSD. Then tr(SG) ≥ 0 and the unit diagonal gives tr(WG) ≤ Σ λ ≤ U. The necessity of a Gram witness for commuting-operator correlators in this projection follows as well by realifying the vectors Aₓψ, Bᵧψ. This projection does not distinguish Q, Q_qa, and Q_qc for general distributions. PSD is verified by exact Schur complements, not by trusting a solver or rounding a floating-point eigenvalue. A zero pivot is permitted only when the remaining pivot row is zero, which is necessary by each two-by-two principal minor.

## Reproduce

```sh
sh repeat.sh
python3 verify.py pr_exclusion.json chsh_dual.json
```

The fixtures are original constructed controls, not new results. The known CHSH scale used here is unnormalized: the PR-box score is 4; 17/6 is a verified **non-tight** rational upper bound, not a new record or a claim to improve the known 2√2 bound. The genuine quantum example uses an exactly rational rank-two Gram matrix with score 14/5. A fabricated PR Gram has the right cross-block but is indefinite; a purported 14/5 universal upper bound fails PSD. A 24-setting exclusion regression verifies a 6,320-digit score numerator and 6,319-digit denominator through the CLI with CPython’s default conversion settings. The tests also cross-check the PSD routine against a separate exact principal-minor implementation on 400 deterministic small matrices.

## Scope and sources

This verifies only the bipartite full-correlator/XOR projection. It does not characterize general Bell distributions with arbitrary outcomes or nonzero marginals, and does not propose or prove the operational principle that PC-311 asks for. Acceptance as a restricted verifier is unconfirmed.

- [Public PC-311 statement snapshot](https://raw.githubusercontent.com/OpenRSI-Foundation/openrsi-physics/319b750885274a1595f9124a24fc9b38edefec64/data/commons_founding.json), entry PC-311. The entry lists expert review, no existing machine checker.
- [Cleve, Høyer, Toner and Watrous, Consequences and Limits of Nonlocal Strategies](https://arxiv.org/html/quant-ph/0404076v2#S5.SS3), §5.3 (Theorem 4 and Proposition 5), Tsirelson vector characterization and XOR-game optimization.
- [Stephanie Wehner, Tsirelson bounds for generalized Clauser-Horne-Shimony-Holt inequalities](https://arxiv.org/abs/quant-ph/0510076), §II, diagonal-slack semidefinite dual.
- [Information causality does not single out the set of quantum correlations](https://arxiv.org/html/2610.06604v1), context for the separation from the broader problem.
- [Physics Commons contributor guide](https://github.com/OpenRSI-Foundation/physics-commons/blob/5c32f083113fe874bb668fb282fee8bbd13187ec/CONTRIBUTING.md) and [submission template](https://github.com/OpenRSI-Foundation/physics-commons/blob/5c32f083113fe874bb668fb282fee8bbd13187ec/.github/ISSUE_TEMPLATE/submit-solution.yml).
