# Making the polynomials smaller: a roadmap

Current sizes:

| | lines L | DEC lines D | registers R | compact: unknowns / degree | degree-8: unknowns |
|---|---|---|---|---|---|
| Goldbach | 213 | 111 | 14 | 680 / 1600 | 2276 |
| Riemann | 460 | 237 | 26 | 1227 / 3416 | 4639 |

## Where the unknowns come from

In the compact form,

$$\#\text{unknowns} = \underbrace{L}_{\ell_i} + \underbrace{2D}_{w_i,\,d_i} + \underbrace{4R}_{r,z,n,v} + \underbrace{7}_{\text{clock}} + \underbrace{12}_{\text{binomial}} + \underbrace{5\times 34}_{\text{power gadgets}}$$

For Goldbach this is 213 + 222 + 56 + 7 + 12 + 170 = 680.

The degree of the compact form is 2 × (number of dominations + 1). The number of dominations is about L + #INC + 4D + 3R: 799 for Goldbach.

So about **70% of the unknowns and all of the degree come from the size of the machine**. The rest is a fixed overhead of about 190, from the exponential gadgets.

The ideas below are grouped by layer. They are roughly ordered by payoff divided by effort. Gains are rough estimates for Goldbach.

---

## A. Smaller machines (the main lever)

### A1. Peephole and data-flow optimization of the compiler (easy)
The macro expansion is deliberately naive:

- `add d a b` builds the result in a temporary, then clears d and moves it there (13 lines). When d is distinct from a and b, it can accumulate directly into d (11 lines).
- `set r k` always starts with `clear r`, even when r is known to be 0.
- `copy` followed by a destructive use could be a plain `transfer`.

A simple abstract interpretation ("register known to be zero here") plus dead-code elimination should remove 15–30% of the lines.
*Estimate:* −40 to −60 lines, so −100 to −150 unknowns.

### A2. Subroutines (easy/medium)
`is_prime` is expanded twice in Goldbach. Riemann has 13 `mul`, 5 `add` and 3 `divmod` expansions. A shared `mul` routine with argument registers and a return-address register costs a small dispatch (a chain of DEC tests on the return register) but replaces 13 × 14 lines with about 14 + 13 × 4.
*Estimate:* Riemann −100 to −150 lines.

### A3. Register allocation (easy)
Each register costs 4 unknowns and 3 dominations. Liveness analysis can merge program registers that are never live at the same time (for example `x`/`y`/`q`/`r` in Riemann), and temporaries are already shared.
*Estimate:* R 26 → about 15 for Riemann, −44 unknowns.

### A4. Unary-friendly algorithms (medium)
Primality by trial division uses `mul` (for d² ≤ x), `jlt` and `divmod`: about 60 lines. A *fused* loop that walks d upward while counting x down modulo d does the same job in about 15 lines. Hand-written machines for Goldbach exist with a few dozen states: Aaronson–Yedidia report Turing machines for Goldbach with 47 and 31 states, contributed by readers of their preprint.
*Estimate:* Goldbach machine 213 → about 60–80 lines, so total unknowns about 300.

### A5. Superoptimization (research)
Search (SAT/SMT or enumeration) for the shortest register machine equivalent to a given small routine (`is_prime`, `divmod`, `eta`). This is the busy-beaver-style approach.

---

## B. Leaner arithmetization (Layer 1)

### B1. Drop `n_ρ` (easy, −R unknowns, −R equations)
n_ρ = U − z_ρ can be substituted directly. The block U − z_ρ stays provably non-negative because MU = r + Mz + v already gives z ≤ U. That bound is what the Layer 2 range argument needs.

### B2. One unknown per DEC line instead of two (medium, −D unknowns)
We could substitute wᵢ = ℓᵢ − dᵢ. The difficulty is that the merging argument needs every block to be provably non-negative *from the linear equations alone*, and dᵢ ≤ ℓᵢ is currently such an equation. Possible fixes:

- order the soundness argument so that dᵢ ≼ ℓᵢ is established first, from its own separate domination, before merging;
- use the original Jones–Matiyasevich formulation with bitwise AND, which needs no per-line helpers.

*Estimate:* −111 (Goldbach), −237 (Riemann).

### B3. Fewer dominations: lower degree in the compact form (medium)
Candidates (each needs its own soundness proof before it is used):

- ℓᵢ ≼ U may be redundant for lines that are the successor of some INC line, *except* at digit 0.
- r ≼ (M−1)U and v ≼ (M−1)U can be fused into one domination on r + K′v with a sub-block shift.
- For lines that have exactly one predecessor, the transition domination plus Σℓ = U may already pin them down.

Each removed domination lowers the compact degree by 2.

### B4. Program counter as digits (research; leads to C1)
Instead of one unknown ℓᵢ per line, encode the whole L × (s+1) table of line indicators in a *single* number Λ = Σᵢ ℓᵢ Kⁱ. Transitions to the *next* line (i → i+1, which is most of them) become a single shifted domination on Λ. Only real jumps need per-line treatment. This is essentially how universal Diophantine equations are built.

---

## C. Cheaper exponentials (Layers 2–3)

### C1. Plug the machine into a universal Diophantine equation (the biggest lever on unknowns)
Jones (1982, *Universal Diophantine equation*, JSL 47) wrote out universal equations U(code, x; z₁…z_ν) = 0 for several trade-offs between unknown count and degree. These range from 58 unknowns at degree 4 down to Matiyasevich's 9 unknowns at degree ≈ 1.6·10⁴⁵. Substituting the code of our Goldbach machine (a large but explicit integer) as the parameter gives a Goldbach equation with **9 unknowns**, but with astronomically large degree and coefficients. Going the other way, Zhi-Wei Sun's 11-unknown result gives an *integer*-unknown version.
*Trade-off:* the unknown count becomes tiny, but the polynomial is no longer readable or checkable line by line.

### C2. A leaner power gadget (medium, −100 unknowns)
Each power gadget uses Davis's construction (two Pell gadgets, 34 unknowns), which was chosen for clarity. Better options:

- Matiyasevich–Robinson-style representations of exponentiation use noticeably fewer unknowns per relation.
- T = 2^β and W = (u+1)^β share the exponent β, so one Pell index can serve both.
- The two Layer-1 exponentials M = 2^{c₀+c} and P = (2M)^{s+1} = 2^{(c₀+c+1)(s+1)} are both powers of 2. Their exponents could be derived from one Pell chain.

*Estimate:* 170 → about 60–80 unknowns.

### C3. Fewer exponential relations (research)
There are general techniques that reduce a system with several exponential relations to one with a single exponential relation (the "single-fold" representation). The binomial-coefficient test could also be replaced by a direct Diophantine representation of "C(β, α) is odd", avoiding T, W and V separately.

---

## D. Degree versus unknowns

### D1. Degree 4 via Skolem (easy)
Introduce an unknown for every product of two unknowns, so that every Eᵢ has degree ≤ 2. The sum of squares then has degree 4. Skolem showed in the 1920s that 4 always suffices, and it is not known whether 4 is optimal. This costs roughly one unknown per degree-≥3 monomial (a few thousand here).

### D2. Lower degree in the compact form without Horner (medium)
The compact form has degree about N because of the explicit K^k. Choosing a *few* auxiliary powers (K^{√N}, …) gives a two-level Horner scheme: about √N extra unknowns and degree about √N. This is a smooth trade-off between the current two forms.

### D3. Different domains
Over ℤ every unknown needs a four-squares substitution to stay non-negative (×4 unknowns), but slack unknowns such as `k1`, `a1` and `sig` could disappear. A careful ℤ-native encoding (Sun-style) may beat ℕ with four squares.

---

## E. Tooling to drive the work

- **Cost model.** Expose `unknowns = L + 2D + 4R + 189` and `degree ≈ 2(L + #INC + 4D + 3R)` in the compiler, so program changes can be judged right away.
- **Regression benchmarks.** Track the numbers in `equations/summary.json` per commit.
- **Pluggable backends.** Keep the current readable construction as the reference. Add optimized backends (B2, C2, D2) behind flags, each with the same witness tests.

## Realistic targets

| stage | Goldbach unknowns | Riemann unknowns |
|---|---|---|
| now | 680 | 1227 |
| A1 + A3 + B1 | ~500 | ~900 |
| + A2 + A4 | ~300 | ~550 |
| + B2 + C2 | ~150–200 | ~300–400 |
| universal equation (C1) | 9 (enormous degree) | 9 (enormous degree) |
