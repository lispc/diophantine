# The construction, with proofs

This document proves that for every machine produced by the compiler,

> the machine halts  ⇔  the generated polynomial equation has a solution in natural numbers.

Combined with the fact that the Goldbach machine (resp. the Riemann machine) halts iff Goldbach's conjecture (resp. the Riemann hypothesis) is false, this gives:

> **Goldbach's conjecture is true ⇔ `equations/goldbach/polynomial.txt` has no solution in ℕ.**
> **The Riemann hypothesis is true ⇔ `equations/riemann/polynomial.txt` has no solution in ℕ.**

All unknowns range over ℕ = {0, 1, 2, …}. If you want integer unknowns instead, replace every unknown `x` by `a² + b² + c² + d²` (Lagrange's four-square theorem). This keeps the "no solution" equivalence and multiplies the unknown count by 4.

---

## 0. From conjectures to halting

### Goldbach

`programs/goldbach.py` checks N = 4, 6, 8, … in order. For each N it tries p = 2, 3, … while 2p ≤ N, and it moves on to the next N once p and N − p are both prime (trial division). If no p works, the machine reaches `halt`. So the machine halts ⇔ some even N ≥ 4 is not a sum of two primes.

### Riemann hypothesis

Davis, Matiyasevich and Robinson (1976, §2) showed, using von Koch's error term ψ(x) = x + O(√x log² x):

$$\text{RH} \iff \forall n \ge 1:\ \Bigl(\sum_{k\le\delta(n)}\tfrac1k-\tfrac{n^2}{2}\Bigr)^2<36n^3,$$

where η(j) = p if j = pᵏ for a prime p and k ≥ 1 (otherwise η(j) = 1), and δ(n) = ∏_{m<n} ∏_{j≤m} η(j) = ∏_{m<n} lcm(1,…,m).

Put F = δ(n)!, A = Σ_{k≤δ(n)} 2F/k and B = n²F. Then 2F·H_{δ(n)} = A, and every 2F/k is an integer. Multiplying the inequality by (2F)² gives the equivalent statement over ℕ:

$$\text{RH} \iff \forall n\ge1:\ A^2+B^2 < 144\,n^3F^2+2AB .$$

`programs/riemann.py` computes δ(n) incrementally (L ← L·η(n), δ ← δ·L). It then computes F, A, B and both sides, and halts at the first n where the inequality fails. Tests compare it with an exact rational evaluation for n ≤ 5 and with the integer form for n ≤ 6.

### Compilation

`compiler.py` turns the IR into a Minsky machine with these instructions:

- `INC r → m`
- `DEC r → m | n` (if r > 0, decrement and go to m; otherwise go to n)
- a single `HALT`

Each IR operation becomes a fixed macro that uses private temporaries, which are zero before and after it. Before `HALT` the machine sets every register to zero. Tests check every macro against the IR interpreter, including aliasing and random programs, and check whole programs against the interpreter.

---

## 1. Layer 1: exponential Diophantine system

Let the machine have lines 0,…,L−1, with HALT at line H, and registers 𝓡. Choose a fixed c₀ ≥ 1 with 2^{c₀+1} > L.

Notation: `x ≼ y` means every 1-bit of x is also a 1-bit of y. Below, b = 2M and K = bP.

The unknowns are:

- global: c, M, s, P, U, K, e₀
- one ℓᵢ per line
- r_ρ, z_ρ, n_ρ, v_ρ for each register ρ
- wᵢ, dᵢ for each DEC line i

The conditions are:

| # | condition | meaning |
|---|-----------|---------|
| E1 | M = 2^{c₀+c}, P = b^{s+1}, K = bP | base b = 2^{c₀+c+1} > L; s is the halting time |
| E2 | (b−1)U = P − 1 | U = Σ_{t≤s} bᵗ (all-ones digits) |
| E3 | Σᵢ ℓᵢ = U, ℓᵢ ≼ U (i ≠ H) | exactly one active line per step |
| E4 | ℓ₀ = 1 + b·e₀,  b·ℓ_H = P | start at line 0; at HALT exactly at time s |
| E5 | i: `INC ρ → m`:  bℓᵢ ≼ ℓ_m | next line |
| E6 | i: `DEC ρ → m \| n`:  wᵢ + dᵢ = ℓᵢ, wᵢ ≼ n_ρ, dᵢ ≼ z_ρ, bwᵢ ≼ ℓ_m, bdᵢ ≼ ℓ_n | branch on zero |
| E7 | z_ρ + n_ρ = U, MU = r_ρ + Mz_ρ + v_ρ, z_ρ ≼ U, r_ρ ≼ (M−1)U, v_ρ ≼ (M−1)U | z_ρ marks the steps where ρ = 0 |
| E8 | r_ρ + b Σ_{i: DEC ρ} wᵢ = b r_ρ + b Σ_{i: INC ρ} ℓᵢ | register ρ evolves correctly, from 0 to 0 |

**Digit lemma.** Suppose Σ_t e_t bᵗ = 0 with integers |e_t| < b. Then every e_t = 0. (Look at the lowest t with e_t ≠ 0: b would have to divide e_t.)

**Completeness.** Take a halting run (line_t, reg_t) for t = 0..s. Choose c so that M > every register value that ever occurs. Then let:

- ℓᵢ = Σ_{line_t=i} bᵗ
- r_ρ = Σ reg_{ρ,t} bᵗ
- z_ρ = Σ_{reg_{ρ,t}=0} bᵗ, n_ρ = U − z_ρ
- v_ρ = Σ_{reg_{ρ,t}>0} (M − reg_{ρ,t}) bᵗ
- wᵢ (resp. dᵢ) = the steps at line i where the register is non-zero (resp. zero)

Each condition is then a statement about single digits, and each one holds. In E8, digit s+1 needs reg_{ρ,s} = 0, which the cleanup code guarantees. `witness_from_run` builds this witness, and the tests check it on several halting machines.

**Soundness.** Take any solution. Then:

1. From E1 and E2: b = 2^{c₀+c+1} > L and U = Σ_{t=0}^{s} bᵗ.
2. In base b, every ℓᵢ has digits in {0,1} at positions 0..s (ℓᵢ ≼ U, and ℓ_H = bˢ). The digit sums are at most L < b, so Σℓᵢ = U means exactly one line is active at each time t ≤ s (E3). Write i_t for it.
3. From E4: i₀ = 0, and i_t = H holds only at t = s.
4. From E7: r_ρ has digits r_{ρ,t} < M, and z_ρ has digits in {0,1}. Digitwise, MU = r + Mz + v reads r_t + v_t + Mz_t = M, using the digit lemma with |e_t| < 2M = b. So z_{ρ,t} = 1 exactly when r_{ρ,t} = 0.
5. From E6: wᵢ and dᵢ have digits in {0,1}, and wᵢ + dᵢ = ℓᵢ has no carries. So when i_t = i, exactly one of w, d is 1: w if the register is non-zero, d if it is zero.
6. From E5 and E6: for t < s, i_{t+1} is the successor the instruction i_t prescribes. (bℓᵢ moves digit t to position t+1.)
7. E8, read digitwise with the digit lemma (|e_t| ≤ M < b, since at most one line is active), says: r_{ρ,0} = 0, r_{ρ,t+1} = r_{ρ,t} + [INC ρ at t] − [DEC ρ at t with r_{ρ,t} > 0], and r_{ρ,s} = 0.

So the digits record a halting computation that starts from line 0 with all registers zero. ∎

---

## 2. Layer 2: one domination instead of hundreds

Let (α_k, β_k), k = 0..N−1, be all the pairs that must satisfy α_k ≼ β_k. Set α = Σ α_k Kᵏ and β = Σ β_k Kᵏ.

In every solution of E1–E8 each α_k and β_k lies in [0, K):

- ℓᵢ ≤ U (by E3)
- wᵢ, dᵢ ≤ ℓᵢ (by E6)
- z, n ≤ U and r, v ≤ MU (by E7)
- bU < bP = K and (M−1)U < MU < P

K is a power of two, so α and β are just the binary concatenations of the blocks. Hence

$$\alpha\preceq\beta \iff \forall k:\ \alpha_k\preceq\beta_k .$$

By Lucas' theorem, α ≼ β ⇔ C(β, α) is odd. The binomial coefficient is read off as a base-u digit:

- T = 2^β, u = T + 1, W = (u+1)^β, V = u^α
- W = q·u·V + g·V + ρ, with ρ < V and g < u
- g = 2h + 1

Every C(β, k) ≤ 2^β < u, so g = C(β, α).

*Compact form:* α − Σ α_k Kᵏ = 0. This needs few unknowns but has degree ≈ N.
*Degree-8 form:* Horner auxiliaries h_k = α_k + K·h_{k+1}. Every equation then has degree ≤ 4.

---

## 3. Layer 3: removing exponentiation

There are five exponential relations: M = 2^{c₀+c}, P = (2M)^{s+1}, T = 2^β, W = (u+1)^β and V = u^α. Each base is ≥ 2 and each exponent is ≥ 1 in any solution. Each relation is replaced by the polynomial **power gadget** from `gadgets.py`. That gadget uses two copies of the **Pell gadget**, which is Davis's Lemma 2.24 with the unknowns shifted to start at 0.

The full statements and proofs are in the module docstring of [`src/diophantine/gadgets.py`](../src/diophantine/gadgets.py). The tests check the Pell facts they rely on (P1–P7) numerically. They also build explicit witnesses for small instances of every gadget.

Finally, the system E₁ = 0, …, E_m = 0 is written as the single equation Σ E_i² = 0.

---

## What is and is not machine-checked

- **Checked by tests:**
  - the programs agree with reference implementations
  - the compiled machines agree with the IR
  - a halting run yields a witness that satisfies Layer 1 exactly, including the merged domination
  - corrupted witnesses are rejected
  - every gadget accepts explicit witnesses for small instances
  - the Pell lemmas hold on many samples
- **Not testable end-to-end:** a solution of the final polynomial for an actual halting machine. Even a three-line machine needs T = 2^β with β ≈ 2⁹⁶. The equivalence for the final polynomial rests on the proofs above, together with the fact that the same tested functions generate the equations.
- **External theorems used:** the DMR criterion for RH, Davis's Pell-equation lemmas, and Lucas' theorem.
