# Layer 1: from a machine to an exponential Diophantine system

Layer 1 is an adaptation of Jones & Matiyasevich (1984). The idea: a whole halting computation is written as a handful of huge numbers, one digit per time step, and every rule of the machine becomes a digit-by-digit condition. Those conditions turn out to be either linear equations or *bitwise dominations*.

## Notation

- `x ≼ y` (**domination**): every 1-bit of x is also a 1-bit of y, i.e. `x & ~y == 0`.
- s: number of steps until `HALT`. Times are t = 0, 1, …, s.
- b = 2M = 2^{c₀+c+1}: the base. It is a power of two, so base-b digits are blocks of c₀+c+1 bits and bitwise conditions act digit by digit.
- c₀ is a constant with 2^{c₀+1} > L (number of lines); c ≥ 0 is an unknown that makes M larger than every register value ever reached.
- U = 1 + b + b² + … + bˢ ("all ones"). With P = b^{s+1}, it is defined by (b − 1)U = P − 1.

## The unknowns

| unknown | digit t means | count |
|---|---|---|
| ℓᵢ | 1 if the machine is at line i at time t, else 0 | one per line |
| r_ρ | the content of register ρ at time t | one per register |
| z_ρ | 1 if register ρ is 0 at time t | one per register |
| n_ρ | 1 − z_ρ (U − z_ρ) | one per register |
| v_ρ | M − r_ρ if r_ρ > 0, else 0 (helper for the zero test) | one per register |
| wᵢ | 1 if at time t line i (a DEC) is active *and* its register is non-zero | one per DEC line |
| dᵢ | 1 if at time t line i (a DEC) is active *and* its register is zero | one per DEC line |
| c, M, s, P, U, K, e₀ | global | 7 |

## The conditions, and why each is needed

1. **Clock.** M = 2^{c₀+c}, P = (2M)^{s+1}, (b − 1)U = P − 1, K = bP. These are the only two exponentials in Layer 1.
2. **One line per step.** ℓᵢ ≼ U makes every digit of ℓᵢ 0 or 1. Then Σᵢ ℓᵢ = U says each digit position holds exactly one 1. There are no carries, because at most L < b ones can collide in one position.
3. **Start and stop.** ℓ₀ = 1 + b·e₀ means digit 0 of ℓ₀ is 1. b·ℓ_H = P means ℓ_H = bˢ, so HALT is active at time s and *only* at time s. Without this, the computation could "halt" early and leave garbage in the later digits.
4. **INC i → m.** b·ℓᵢ ≼ ℓ_m: multiplying by b shifts every digit one step forward in time, so "line i at t" forces "line m at t+1".
5. **DEC i on ρ → m | n.** wᵢ + dᵢ = ℓᵢ splits the active steps of line i. wᵢ ≼ n_ρ forbids w where the register is 0, and dᵢ ≼ z_ρ forbids d where it is non-zero. b·wᵢ ≼ ℓ_m and b·dᵢ ≼ ℓ_n give the two branches.
6. **Zero test.** MU = r_ρ + M·z_ρ + v_ρ, with r_ρ, v_ρ ≼ (M−1)U (digits < M) and z_ρ ≼ U. Digit by digit this says r + v + M·z = M. If z = 1 then r = v = 0. If z = 0 then r + v = M with both < M, so r ≥ 1. So z_ρ is exactly the "register is zero" indicator. z_ρ + n_ρ = U gives the complement.
7. **Register update.** r_ρ + b Σ_{DEC ρ} wᵢ = b·r_ρ + b Σ_{INC ρ} ℓᵢ.
   - Digit 0 says r_{ρ,0} = 0 (registers start empty).
   - Digit t+1 says r_{ρ,t+1} = r_{ρ,t} + [INC at t] − [successful DEC at t].
   - Digit s+1 says r_{ρ,s} = 0.

The digit lemma (if Σ e_t bᵗ = 0 with |e_t| < b, then all e_t = 0) is what turns these integer equations into digit-wise statements. See [construction.md](construction.md) for the full proof in both directions.

## Worked example

Take the 3-line machine (`tests/test_arithmetize.py::test_handwritten_machine`):

```
0: INC a -> 1
1: DEC a -> 1 | 2
2: HALT
```

Its run is:

| t | line | a |
|---|---|---|
| 0 | 0 | 0 |
| 1 | 1 | 1 |
| 2 | 1 | 0 |
| 3 | 2 | 0 |

So s = 3. With L = 3 lines, c₀ = 1. The largest register value is 1 < M = 2, so c = 0, M = 2 and b = 4. That gives P = 4⁴ = 256, U = 1 + 4 + 16 + 64 = 85 and K = bP = 1024.

The witness, with base-4 digits written from t = 3 down to t = 0:

| unknown | value | digits t3 t2 t1 t0 |
|---|---|---|
| ℓ₀ | 1 | 0 0 0 1 |
| ℓ₁ | 20 | 0 1 1 0 |
| ℓ₂ | 64 | 1 0 0 0 |
| U | 85 | 1 1 1 1 |
| r_a | 4 | 0 0 1 0 |
| z_a | 81 | 1 1 0 1 |
| n_a | 4 | 0 0 1 0 |
| v_a | 4 | 0 0 1 0 (M − 1 = 1 at t = 1) |
| w₁ | 4 | 0 0 1 0 (DEC succeeded at t = 1) |
| d₁ | 16 | 0 1 0 0 (zero branch at t = 2) |
| e₀ | 0 | |

Checking some equations:

- Σℓ = 1 + 20 + 64 = 85 = U ✓
- MU = 170 = r + Mz + v = 4 + 162 + 4 ✓
- Register update: r + b·w₁ = 4 + 16 = 20 = b·r + b·ℓ₀ = 16 + 4 ✓

And some dominations (in binary):

```
b*l0 =   4 = 0b0000000100   ≼  l1 = 20 = 0b0000010100   (line 0 -> line 1)
b*w1 =  16 = 0b0000010000   ≼  l1 = 20 = 0b0000010100   (line 1 -> line 1, a > 0)
b*d1 =  64 = 0b0001000000   ≼  l2 = 64 = 0b0001000000   (line 1 -> line 2, a = 0)
d1   =  16 = 0b0000010000   ≼  z_a = 81 = 0b0001010001  (zero branch only when a = 0)
```

The generated system for this machine has 9 equations, 2 exponential relations and 10 dominations. You can reproduce it with:

```python
from diophantine.machine import Machine, Inc, Dec, Halt
from diophantine.arithmetize import arithmetize, witness_from_run
m = Machine([Inc("a", 1), Dec("a", 1, 2), Halt()], ["a"], {})
sysm = arithmetize(m)
w = witness_from_run(m, m.run(100, record=True).trace)
assert sysm.check(w) == []
```

## Counting unknowns

For a machine with L lines, D DEC lines and R registers, Layer 1 has L + 2D + 4R + 7 unknowns:

- **Goldbach:** 213 + 222 + 56 + 7 = 498.
- **Riemann:** 460 + 474 + 104 + 7 = 1045.

Lines and DEC lines dominate the count, so shrinking the machine is the most direct way to shrink the equations. See [compression.md](compression.md).

## Differences from Jones–Matiyasevich

- We use explicit wᵢ/dᵢ instead of a bitwise AND inside the dominations. This costs 2 unknowns per DEC line but keeps every block non-negative, which the merging step in Layer 2 needs.
- We require registers to be zero at HALT (a cleanup block) rather than adding special handling for the last digit.
- We merge all dominations into one at the end (Layer 2) instead of keeping separate exponential conditions.
