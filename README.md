# diophantine

**Explicit polynomial equations whose unsolvability is equivalent to Goldbach's conjecture and to the Riemann hypothesis.**

By the Matiyasevich–Robinson–Davis–Putnam (MRDP) theorem, any statement of the form "for all n, a computable check succeeds" (a Π⁰₁ statement) is equivalent to *some polynomial equation having no solution in natural numbers*. Goldbach's conjecture and the Riemann hypothesis are both of this form, so such polynomials exist. Textbooks rarely write one down. This repository builds them explicitly and reproducibly, and includes tests:

| Conjecture | Register machine | Compact polynomial | Low-degree polynomial |
|---|---|---|---|
| Goldbach | 213 lines, 14 registers | **680 unknowns**, degree 1600 | 2276 unknowns, **degree 8** |
| Riemann hypothesis | 460 lines, 26 registers | **1227 unknowns**, degree 3416 | 4639 unknowns, **degree 8** |

> **Theorem.** Goldbach's conjecture is true **iff** the equation in [`equations/goldbach/polynomial.txt`](equations/goldbach/polynomial.txt) has no solution in natural numbers.
> The Riemann hypothesis is true **iff** the equation in [`equations/riemann/polynomial.txt`](equations/riemann/polynomial.txt) has no solution in natural numbers.

Each equation is written as one polynomial with integer coefficients, set to zero, in the form `E_1^2 + E_2^2 + ... + E_m^2 = 0`. A comment above every `E_i` explains its role. For integer unknowns instead of natural numbers, substitute `x = a² + b² + c² + d²` for every unknown.

The numbers above come from a straightforward, unoptimised compiler. They are not records. They are small enough to print, check by machine, and study.

## Prior work

As far as we could find, no explicit, machine-checkable polynomial for Goldbach's conjecture had been published. For the Riemann hypothesis, explicit integer criteria exist, plus a hand-made estimate:

- **Davis, Matiyasevich & Robinson (1976)** turned RH into the elementary inequality used here and showed that it is equivalent to the unsolvability of a Diophantine equation. They did not write out the equation.
- **Aaronson & Yedidia (2016)**, *A Relatively Small Turing Machine Whose Behavior Is Independent of Set Theory*, built Turing machines that halt iff Goldbach (resp. RH) fails. They stop at Turing machines, not equations.
- **Calude & Calude (2010)** measured the complexity of Goldbach, RH and other problems with register-machine programs.
- **J. M. Hernández Cáceres**, *The Riemann Hypothesis and Diophantine Equations* (thesis), sketches an RH equation with roughly 2000+ unknowns. An answer on [Math.SE #184227](https://math.stackexchange.com/questions/184227) estimates about 3500 unknowns via Davis's procedures.
- **Jones & Matiyasevich (1984)** gave the register-machine arithmetization adapted here. **Davis (1973)** gave the Pell-equation definition of exponentiation used to remove exponentials.

This repository puts these pieces together into a pipeline with tests and commits the resulting equations.

## How it works

```mermaid
flowchart LR
    A["Conjecture (Π⁰₁ statement)"] --> B["IR program: halts iff conjecture fails"]
    B --> C["Minsky register machine: INC / DEC / HALT"]
    C --> D["Layer 1: exponential Diophantine system + bitwise dominations"]
    D --> E["Layer 2: one binomial-coefficient condition"]
    E --> F["Layer 3: pure polynomial system (Pell-equation gadgets)"]
    F --> G["Single polynomial: Σ Eᵢ² = 0"]
```

### 1. The statements that get checked

**Goldbach.** The machine tests N = 4, 6, 8, … and halts at the first N that is not p + q with p, q prime. It uses trial division ([`programs/goldbach.py`](src/diophantine/programs/goldbach.py)).

**Riemann hypothesis.** The machine uses the Davis–Matiyasevich–Robinson criterion:

$$\text{RH} \iff \forall n\ge 1:\quad \Bigl(H_{\delta(n)} - \tfrac{n^2}{2}\Bigr)^2 < 36\,n^3,$$

Here $H_m = \sum_{k\le m} 1/k$ and $\delta(n) = \prod_{m<n}\operatorname{lcm}(1,\dots,m)$. Multiplying by $(2\,\delta(n)!)^2$ gives an equivalent statement about natural numbers only:

$$\text{RH} \iff \forall n \ge 1:\quad A^2 + B^2 < 144\,n^3F^2 + 2AB,\qquad F=\delta(n)!,\ A=\sum_{k\le\delta(n)}\tfrac{2F}{k},\ B=n^2F .$$

The machine enumerates n and halts at the first n where this fails ([`programs/riemann.py`](src/diophantine/programs/riemann.py)).

### 2. Register machines

A small IR (`set`, `add`, `sub`, `mul`, `divmod`, `jlt`, `jz`, …) compiles to a Minsky machine whose only instructions are `INC r → m`, `DEC r → m | n` and one `HALT`. The machine clears every register before halting. The listings are in `equations/*/machine.txt`.

### 3. Layer 1: exponential Diophantine system

A computation of $s$ steps is written as digits in base $b = 2^{c+1} = 2M$:

- digit $t$ of $\ell_i$ is 1 iff the machine is at line $i$ at time $t$
- digit $t$ of $r_\rho$ is the content of register $\rho$ at time $t$

With $x \preceq y$ meaning "every 1-bit of $x$ is a 1-bit of $y$", the machine halts iff these conditions have a solution:

| | condition |
|---|---|
| base, time | $M = 2^{c_0+c}$, $P = b^{s+1}$, $K = bP$, $(b-1)U = P-1$ |
| one line per step | $\sum_i \ell_i = U$, $\ell_i \preceq U$ |
| start / halt | $\ell_0 = 1 + b e_0$, $b\,\ell_H = P$ |
| `INC ρ → m` at line i | $b\ell_i \preceq \ell_m$ |
| `DEC ρ → m \| n` at line i | $w_i + d_i = \ell_i$, $w_i \preceq n_\rho$, $d_i \preceq z_\rho$, $b w_i \preceq \ell_m$, $b d_i \preceq \ell_n$ |
| zero test | $z_\rho + n_\rho = U$, $MU = r_\rho + M z_\rho + v_\rho$, $z_\rho \preceq U$, $r_\rho, v_\rho \preceq (M-1)U$ |
| register update | $r_\rho + b\sum_{\mathrm{DEC}\,\rho} w_i = b\,r_\rho + b\sum_{\mathrm{INC}\,\rho}\ell_i$ |

The generated systems are in `equations/*/exponential_system.txt`.

### 4. Layer 2: a single domination

Every $\alpha_k \preceq \beta_k$ is packed into one condition $\alpha \preceq \beta$, with $\alpha=\sum_k\alpha_k K^k$ and $\beta=\sum_k \beta_k K^k$. This is valid because each block provably lies in $[0,K)$ and $K$ is a power of 2. By Lucas' theorem, $\alpha\preceq\beta$ iff $\binom{\beta}{\alpha}$ is odd. That binomial coefficient is read off as one base-$u$ digit of $(u+1)^\beta$, with $u = 2^\beta+1$.

### 5. Layer 3: no more exponentials

The five remaining relations $x = y^z$ are each replaced by a polynomial gadget built from Pell equations $x^2-(a^2-1)y^2=1$ (Davis 1973, Lemma 2.24). Finally, all the equations are combined into one sum of squares.

Full proofs of soundness and completeness for every layer are in [`docs/construction.md`](docs/construction.md) and in the docstring of [`gadgets.py`](src/diophantine/gadgets.py).

## Documentation

See [`docs/`](docs/README.md) for the details:

- [criteria.md](docs/criteria.md): the exact arithmetic statements, including the DMR criterion for RH and its integer form
- [register-machines.md](docs/register-machines.md): the IR, the compiler, instruction costs
- [arithmetization.md](docs/arithmetization.md): Layer 1, with a fully worked example
- [gadgets.md](docs/gadgets.md): dominations, Lucas' theorem, Pell equations, with concrete witnesses
- [construction.md](docs/construction.md): proofs
- [reading-the-output.md](docs/reading-the-output.md): file formats and unknown naming
- [verification.md](docs/verification.md): what is tested and what is not
- [compression.md](docs/compression.md): roadmap for making the polynomials smaller

## Repository layout

```
src/diophantine/
  poly.py            sparse integer polynomials (no dependencies)
  compiler.py        IR, IR interpreter, IR -> register machine compiler
  machine.py         register machines and their simulator
  programs/          goldbach.py, riemann.py (+ reference implementations)
  arithmetize.py     machine -> Layer 1 -> Layer 2 -> Layer 3
  gadgets.py         Pell, power and binomial-dominance gadgets (+ witnesses)
  cli.py             regenerates equations/
equations/
  goldbach/  riemann/
    program.ir.txt            the IR program
    machine.txt               the register machine
    exponential_system.txt    Layer 1
    polynomial.txt            final polynomial, compact form
    polynomial_degree8.txt    final polynomial, degree 8 form
    stats.json
docs/                        detailed documentation (start at docs/README.md)
tests/                       pytest suite
```

## Usage

```bash
# regenerate everything under equations/
PYTHONPATH=src python3 -m diophantine

# run the tests (needs only pytest)
uv run --with pytest pytest -q        # or: pip install pytest && pytest -q
```

Python ≥ 3.10, no runtime dependencies.

## What is verified

The test suite checks:

- every compiled macro against the IR interpreter (including aliasing and random programs), and whole machines against the IR
- the Goldbach program against a reference search, and the RH program against exact rational arithmetic (δ(n) up to 8640)
- that deliberately **false** variants halt, e.g. "every even N ≥ 4 is a sum of two *odd* primes", or RH with 144 replaced by 1. The halting run produces a Layer 1 witness that satisfies every equation and domination exactly, including the merged domination. Corrupted witnesses are rejected.
- the classical Pell-equation lemmas on many samples, and explicit witnesses for every gadget (Pell, power, binomial) on small inputs
- that the committed `equations/` files are exactly what the code generates, and that the published polynomial text evaluates to $\sum E_i^2$ at random points

**Limits.** No test can produce a solution of the *final* polynomial for an actual halting machine. Even a three-line machine needs $T = 2^\beta$ with $\beta\approx 2^{96}$. The last step therefore rests on the proofs in `docs/`, plus the fact that the equations come mechanically from the same tested functions. The RH equivalence also depends on the published DMR theorem.

## References

1. M. Davis, Y. Matiyasevich, J. Robinson, *Hilbert's tenth problem. Diophantine equations: positive aspects of a negative solution*, Proc. Sympos. Pure Math. 28 (1976), 323–378.
2. M. Davis, *Hilbert's tenth problem is unsolvable*, Amer. Math. Monthly 80 (1973), 233–269.
3. J. P. Jones, Y. V. Matiyasevich, *Register machine proof of the theorem on exponential Diophantine representation of enumerable sets*, J. Symbolic Logic 49 (1984), 818–829.
4. Y. V. Matiyasevich, *Hilbert's Tenth Problem*, MIT Press, 1993.
5. S. Aaronson, A. Yedidia, *A Relatively Small Turing Machine Whose Behavior Is Independent of Set Theory*, Complex Systems 25 (2016); [arXiv:1605.04343](https://arxiv.org/abs/1605.04343).
6. C. S. Calude, E. Calude, *Evaluating the complexity of mathematical problems, Parts 1–2*, Complex Systems 18 (2010).
7. J. P. Jones, *Universal Diophantine equation*, J. Symbolic Logic 47 (1982), 549–571.
