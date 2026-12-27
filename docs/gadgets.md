# Layers 2 and 3: removing dominations and exponentials

After Layer 1 we have polynomial equations, two exponential relations (M = 2^{c₀+c} and P = (2M)^{s+1}), and hundreds of dominations α_k ≼ β_k: 799 for Goldbach and 1707 for Riemann. Layers 2 and 3 turn all of this into polynomial equations.

## Layer 2a: merging the dominations

**Claim.** If K = 2^m and 0 ≤ α_k, β_k < K for every k, then

$$\sum_k \alpha_k K^k \ \preceq\ \sum_k \beta_k K^k \iff \forall k:\ \alpha_k \preceq \beta_k .$$

Both sides are just the m-bit blocks α_k (resp. β_k) laid side by side, so the bitwise comparison happens block by block.

**Why the blocks are in range.** K = bP. The linear equations of Layer 1 already bound every unknown that appears in a domination, in *every* solution, not just the intended one: Σℓ = U gives ℓᵢ ≤ U; w + d = ℓ gives w, d ≤ ℓ; z + n = U; and MU = r + Mz + v gives r, v ≤ MU. Every block is one of these unknowns, multiplied by at most b, or one of U, (M − 1)U. All of these are < bP = K.

The range condition matters. With K = 4, α = (α₀, α₁) = (4, 0) and β = (0, 1) give α = 4 ≼ β = 4, even though α₀ = 4 ⋠ 0. An out-of-range block leaks into its neighbour.

**Toy example** (`tests/test_gadgets.py::test_merge_dominance_end_to_end_on_toy_system`): K = 8, with x = 1 ≼ y = 3 and 3 ≼ z = 7:

```
alpha = 1 + 3*8 = 25 = 0b011_001
beta  = 3 + 7*8 = 59 = 0b111_011        25 & ~59 == 0  ✓
```

**Two output forms.**

- *Compact*: one equation α − Σ_k α_k K^k = 0. It needs only 2 new unknowns (α, β), but the degree is about N, the number of blocks (Goldbach: 800).
- *Degree 8*: the Horner scheme h_{N−1} = α_{N−1}, h_k = α_k + K·h_{k+1}, α = h₀. That is N new unknowns per side, but every equation has degree ≤ 3.

## Layer 2b: one domination as a binomial coefficient

**Lucas' theorem** (mod 2): C(β, α) ≡ ∏ C(β_i, α_i) over the binary digits. Since C(0, 1) = 0 and every other digit pair gives 1,

$$\alpha \preceq \beta \iff \binom{\beta}{\alpha} \text{ is odd}.$$

Examples: C(7, 5) = 21 is odd, and 101 ≼ 111. C(5, 2) = 10 is even, and 010 ⋠ 101.

**Reading off C(β, α).** Let u > 2^β. Then (u + 1)^β = Σ_k C(β, k) u^k, and every coefficient C(β, k) ≤ 2^β < u. So the coefficients are exactly the base-u digits, and C(β, α) is the digit at position α:

```
T = 2^beta,  u = T + 1,  W = (u+1)^beta,  V = u^alpha
W = q*u*V + g*V + rho,   rho < V,   g < u          =>  g = C(beta, alpha)
g = 2h + 1                                         =>  g is odd
```

The strict inequalities become equations with slack unknowns: ρ + 1 + σ = V and g + 1 + τ = u. This adds 3 exponential relations (T, W, V), for 5 in total.

## Layer 3: Pell equations

### Facts used

For a ≥ 2, let x_n + y_n√(a²−1) = (a + √(a²−1))ⁿ. Then (x₀, y₀) = (1, 0), (x₁, y₁) = (a, 1), and x_{n+1} = a·x_n + (a²−1)·y_n, y_{n+1} = x_n + a·y_n. For a = 2:

| n | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| x_n | 1 | 2 | 7 | 26 | 97 |
| y_n | 0 | 1 | 4 | 15 | 56 |

Davis (1973) proves these facts, and `tests/test_gadgets.py::test_pell_facts*` checks them on samples:

| | statement |
|---|---|
| P1 | the solutions of x² − (a²−1)y² = 1 in ℕ are exactly the (x_n, y_n) |
| P2 | y_n ≡ n (mod a − 1) |
| P3 | y_i \| y_n ⇔ i \| n; and y_i² \| y_n ⇒ y_i \| n |
| P4 | a ≡ a′ (mod m) ⇒ x_n(a) ≡ x_n(a′), y_n(a) ≡ y_n(a′) (mod m) |
| P5 | x_j ≡ x_i (mod x_n), 0 < i ≤ n ⇒ j ≡ ±i (mod 4n) |
| P6 | x_n(a) − y_n(a)(a − m) ≡ mⁿ (mod 2am − m² − 1) |
| P7 | y_n ≥ n, and y_{n+1}(a) ≥ (2a − 1)ⁿ |

### Gadget 1: y = y_k(a)

The gadget takes inputs a ≥ 2, k ≥ 1 and outputs x, y. It has 13 auxiliary unknowns u, v, s, t, b, r, p, q, c, f, e, k′, a′:

```
x^2 - (a^2-1) y^2 = 1         u^2 - (a^2-1) v^2 = 1         s^2 - (b^2-1) t^2 = 1
v = (r+1) y^2                 b = 1 + 4 p y                 b = a + q u
s = x + c u                   t = k + 4 f y                 y = k + e
k = 1 + k'                    a = 2 + a'
```

How it pins down k: the first equation makes y some y_i. The second and fourth make u = x_n with y² | y_n, so i | n and y | n. The third makes (s, t) a solution for base b. Because b ≡ a (mod u), s ≡ x_j(a) (mod u), which forces j ≡ ±i (mod 4y). Because b ≡ 1 (mod 4y), t ≡ j (mod 4y), which forces k ≡ ±i (mod 4y). Finally 1 ≤ i, k ≤ y forces i = k.

**Witness for a = 2, k = 2** (so x = 7, y = 4). Take n = 2ky = 16:

| unknown | value |
|---|---|
| u = x₁₆(2) | 708158977 |
| v = y₁₆(2) | 408855776 = 25553486 · 4² |
| r | 25553485 |
| b (CRT: ≡ 1 mod 16, ≡ 2 mod u) | 10622384657 |
| p = (b−1)/16 | 663899041 |
| q = (b−2)/u | 15 |
| s = x₂(b) | 225670111602538015297 |
| t = y₂(b) = 2b | 21244769314 |
| c = (s − 7)/u | 318671539770 |
| f = (t − 2)/16 | 1327798082 |
| e = y − k | 2 |

### Gadget 2: m = n^k

The gadget takes n ≥ 2, k ≥ 1. It uses two copies of Gadget 1 plus 5 unknowns, 34 new unknowns in all:

```
z = y_{k+1}(n)            (Gadget 1, base n, index k+1)
a = z + 1 + a''           (a > z >= max(2n, n^k))
x = x_k(a), y = y_k(a)    (Gadget 1, base a, index k)
m + 1 + g = 2an - n^2 - 1                       (m below the modulus)
x + n*y = a*y + m + h*(2an - n^2 - 1)           (P6: m = n^k modulo it)
```

The modulus 2an − n² − 1 exceeds a > z ≥ n^k, and m is also below it, so the congruence forces m = n^k.

**Witness for 2² = 4:** z = y₃(2) = 15, a = 16, x = x₂(16) = 511, y = y₂(16) = 32, modulus 2·16·2 − 4 − 1 = 59, g = 59 − 4 − 1 = 54, and h = (511 + 64 − 512 − 4)/59 = 1. The auxiliary numbers of the inner Pell gadgets reach about 1300 bits.

### Applying the gadget

The five relations and their (base, exponent):

| relation | base | exponent | why base ≥ 2, exponent ≥ 1 |
|---|---|---|---|
| M = 2^{c₀+c} | 2 | c₀ + c | c₀ ≥ 1 |
| P = (2M)^{s+1} | 2M | s + 1 | M ≥ 2 |
| T = 2^β | 2 | β | β ≥ U ≥ 1 (first block) |
| W = (u+1)^β | u + 1 | β | u ≥ 3 |
| V = u^α | u | α | α ≥ ℓ₀ ≥ 1 (first block) |

Gadgets 1 and 2 also enforce base ≥ 2 and exponent ≥ 1 *themselves* (through k′ and a′). So a hypothetical solution with exponent 0 is simply rejected; this costs nothing for completeness.

Unknown count: 5 × 34 = 170 for the gadgets, plus 12 for the binomial and merge step. Every Pell equation has degree ≤ 4, because the base itself can be a polynomial, e.g. (u+1)².

## The single polynomial

Over ℕ (or ℤ), E₁ = … = E_m = 0 ⇔ E₁² + … + E_m² = 0. The published files write exactly this sum. Its degree is twice the largest degree among the Eᵢ: 2 × 800 = 1600 for Goldbach in compact form, and 2 × 4 = 8 in the degree-8 form.
