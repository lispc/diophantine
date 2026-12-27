# Verification

The main claim is

> conjecture false ⇔ machine halts ⇔ Layer 1 solvable ⇔ Layer 2 solvable ⇔ Layer 3 solvable ⇔ Σ Eᵢ² = 0 solvable.

Each arrow has its own evidence. Run everything with `uv run --with pytest pytest -q` (about 25 s, 91 tests).

## Claim → evidence

| claim | evidence | where |
|---|---|---|
| The IR programs search for counterexamples correctly | Compared with independent reference implementations: Goldbach over many N, and `pmin` variants halting exactly at the reference counterexample. RH: δ(n) and the IR registers `lhs`/`rhs` at n ≤ 6 equal the reference, and the integer form agrees with exact rationals for n ≤ 5 | `tests/test_programs.py` |
| RH criterion ⇔ RH | Published theorem (Davis–Matiyasevich–Robinson 1976) | [criteria.md](criteria.md) |
| Compiled machine ≡ IR | Every op on all small inputs, all aliasing patterns, 60 random programs, branch ops; whole programs at loop boundaries; temporaries return to 0; one HALT; registers 0 at HALT | `tests/test_compiler.py`, `tests/test_programs.py` |
| machine halts ⇒ Layer 1 solvable | `witness_from_run` builds a witness from a real halting trace. It satisfies every equation, exponential relation and domination, for false Goldbach variants (`pmin` = 3, 5), false RH (C = 1), a handwritten 3-line machine and a small IR program | `tests/test_arithmetize.py` |
| Layer 1 solvable ⇒ machine halts | Proof in [construction.md](construction.md). Sanity checks: moving the machine to a wrong line, or changing a register digit, in a valid witness is detected | `tests/test_arithmetize.py::test_corrupted_witness_is_rejected` |
| Layer 1 ⇔ Layer 2 (merging) | Proof (block range argument). On real witnesses (up to about 10⁷-bit numbers), the merged α ≼ β holds, and the compact and Horner forms define the same α, β | `test_merged_dominance_holds_and_is_blockwise`, `test_horner_and_sum_forms_agree` |
| Lucas / binomial gadget | Lucas checked for all α, β < 64. The gadget accepts witnesses when α ≼ β and has none (g even) otherwise | `tests/test_gadgets.py` |
| Pell lemmas P1–P7 | Checked numerically on samples for several bases | `test_pell_facts`, `test_pell_fact_p5` |
| Pell gadget, power gadget | Explicit witnesses for 15 small instances, including polynomial bases such as (2M)^{s+1}. Perturbing the output breaks them | `tests/test_gadgets.py` |
| Published text = generated polynomial | Files regenerated and compared byte for byte. The text is parsed and evaluated at random integer points against Σ Eᵢ² | `tests/test_outputs.py` |

## What cannot be tested

**A full witness for the final polynomial.** Even for the 3-line machine in [arithmetization.md](arithmetization.md), β has 97 bits, so T = 2^β would have about 2⁹⁶ bits. The binomial and power gadgets are therefore tested only on small, separate instances. Composing them relies on:

1. the proofs in [construction.md](construction.md) and [gadgets.md](gadgets.md);
2. the fact that the generated equations come mechanically from the same functions (`power_equations`, `dominance_equations`, …) that the small-instance tests exercise;
3. the unknown-name prefixes (`X1_`, `X2_`, …), which keep different gadget instances from sharing auxiliary unknowns by accident.

**Non-halting.** No finite test shows that the real Goldbach or RH machine never halts. That *is* the conjecture.

## Possible further checks

- Formalize Layer 1 soundness in a proof assistant (Lean/Isabelle). The digit lemma and the step-by-step induction are routine but tedious.
- Check the Pell-gadget proofs against Davis's paper line by line in a proof assistant. The MRDP theorem has been formalized in Coq/Rocq (Larchey-Wendling & Forster 2019) and in Isabelle (Bayer, David, Stock, Pal et al. 2022), and Lean's mathlib proves that exponentiation is Diophantine (`Mathlib/NumberTheory/Dioph.lean`). These libraries could be reused.
- Independently re-derive the polynomials with a second implementation, for example in SymPy or Mathematica, and compare them symbolically.
