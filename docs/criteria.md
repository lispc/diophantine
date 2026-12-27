# The statements being encoded

Every conjecture handled here is a **Π⁰₁ statement**: "for every natural number n, some decidable property P(n) holds". The program searches n = 0, 1, 2, … and halts as soon as P(n) fails. So

> conjecture true ⇔ program never halts ⇔ polynomial has no solution.

## Goldbach's conjecture

> Every even integer N ≥ 4 is the sum of two primes.

**Decidable check.** For a given N, try p = 2, 3, …, ⌊N/2⌋ and test whether p and N − p are both prime. Primality uses trial division by d = 2, 3, … while d² ≤ x.

**Program** (`src/diophantine/programs/goldbach.py`, listing in `equations/goldbach/program.ir.txt`):

```
N := 4
loop over N:
    for p = 2, 3, ... while 2p <= N:
        if prime(p) and prime(N - p): next N
    halt                       # N is a counterexample
```

**Parameter `pmin`.** `goldbach.build(pmin)` starts the p-loop at `pmin` instead of 2. With `pmin = 3` the statement becomes "every even N ≥ 4 is a sum of two *odd* primes". That statement is false at N = 4, so the machine halts quickly. The tests use this to exercise a real halting computation through the whole pipeline. The committed equations use `pmin = 2`.

**Checked range.** The IR interpreter runs through N = 802 without halting, and the reference search through N = 5000. This only sanity-checks the program; it is not evidence for the conjecture. The conjecture has been verified far beyond these ranges elsewhere (to 4·10¹⁸ by Oliveira e Silva, Herzog and Pardi).

## The Riemann hypothesis

### The criterion

Davis, Matiyasevich and Robinson (1976, §2 of *Hilbert's tenth problem. Diophantine equations: positive aspects of a negative solution*) proved:

$$\text{RH} \iff \forall n\ge1:\ \Bigl(\sum_{k\le\delta(n)}\frac1k-\frac{n^2}{2}\Bigr)^2<36\,n^3$$

with

$$\eta(j)=\begin{cases}p & j=p^k,\ p \text{ prime},\ k\ge1\\ 1&\text{otherwise}\end{cases}\qquad
\delta(n)=\prod_{m<n}\ \prod_{j\le m}\eta(j)=\prod_{m<n}\operatorname{lcm}(1,\dots,m).$$

Where it comes from:

- ∏_{j≤m} η(j) = lcm(1..m) = e^{ψ(m)}, where ψ is Chebyshev's function.
- So ln δ(n) = Σ_{m<n} ψ(m).
- The harmonic sum satisfies H_x = ln x + γ + O(1/x).
- So H_{δ(n)} ≈ Σ_{m<n} ψ(m), while Σ_{m<n} m ≈ n²/2.
- von Koch's theorem says RH ⇔ ψ(x) = x + O(√x log² x). Summed over m < n, the error is O(n^{3/2} log² n), which is below 6n^{3/2} with an explicit constant.

Aaronson and Yedidia (2016) used the same statement and attributed it to Lagarias. The statement and its proof are in the DMR paper in the AMS volume *Mathematical Developments Arising from Hilbert Problems*.

### Integer form

Put F = δ(n)!. Every k ≤ δ(n) divides F, so A = Σ_{k≤δ(n)} 2F/k is an integer and A = 2F·H_{δ(n)}. Put B = n²F = 2F · n²/2. Multiplying the inequality by (2F)² > 0:

$$(A-B)^2 < 144\,n^3F^2 \iff A^2+B^2 < 144\,n^3F^2+2AB.$$

The second form avoids negative numbers, which register machines cannot hold. We use 2F instead of F so that n = 1 also works (δ(1)!/2 is not an integer).

### Small values

| n | δ(n) | F = δ(n)! | (H_δ − n²/2)² | 36n³ |
|---|---|---|---|---|
| 1 | 1 | 1 | 0.25 | 36 |
| 2 | 1 | 1 | 1 | 288 |
| 3 | 2 | 2 | 9 | 972 |
| 4 | 12 | 479001600 | 23.98… | 2304 |
| 5 | 144 | 144! | 48.3… | 4500 |
| 6 | 8640 | 8640! | 69.9… | 7776 |

δ(n) grows like e^{n²/2}, so the machine is astronomically slow. That doesn't matter: only *whether* it halts is relevant. The tests check the integer form against exact rational arithmetic for n ≤ 5, and the IR program against the reference values for n ≤ 6.

**Parameter `C`.** `riemann.build(C)` replaces 144 by C. With C = 1 the inequality already fails at n = 1 (1 ≥ 1), which gives a halting test case.

### Program

```
n := 1; delta := 1; Lc := 1                  # Lc = lcm(1..n-1)
loop:
    F := delta!
    A := sum_{k=1..delta} (2F div k)
    B := n^2 F
    if A^2 + B^2 >= 144 n^3 F^2 + 2AB: halt   # RH is false
    Lc := Lc * eta(n)                         # = lcm(1..n)
    delta := delta * Lc                       # = delta(n+1)
    n := n + 1
```

`eta(n)` finds the least divisor p ≥ 2 of n (which is prime), strips every factor p, and returns p if what remains is 1, otherwise 1.

## Other Π⁰₁ statements

Anything you can write as an IR program that halts iff a counterexample exists goes through the same pipeline. Examples: Legendre's conjecture, the consistency of a formal system, or other RH-equivalent criteria such as Robin's or Lagarias's inequality with rational bounds. See `src/diophantine/programs/` for the pattern.
