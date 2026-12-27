r"""The Riemann hypothesis as a halting problem.

We use the criterion of Davis, Matiyasevich and Robinson (1976), "Hilbert's
tenth problem. Diophantine equations: positive aspects of a negative solution",
Proc. Sympos. Pure Math. 28, AMS, pp. 323-378 (it is derived from von Koch's
form psi(x) = x + O(sqrt(x) log^2 x)):

    RH  <=>  for all n >= 1:   ( H_{delta(n)} - n^2/2 )^2  <  36 n^3

where H_m = 1 + 1/2 + ... + 1/m and

    eta(j) = p  if j = p^k for a prime p and k >= 1,   eta(j) = 1 otherwise,
    delta(n) = prod_{m < n} prod_{j <= m} eta(j) = prod_{m < n} lcm(1, ..., m).

Multiplying by (2 * delta(n)!)^2 gives a statement about natural numbers only.
With F = delta(n)!, A = sum_{k=1}^{delta(n)} 2F/k and B = n^2 F:

    RH  <=>  for all n >= 1:   A^2 + B^2  <  144 n^3 F^2 + 2AB.

The machine enumerates n = 1, 2, 3, ... and halts at the first n violating
this.  The constant 144 is a parameter so that the tests can use a deliberately
false variant (C = 1 fails at n = 1) to exercise a halting computation.
"""

from __future__ import annotations

from fractions import Fraction
from math import factorial
from typing import Dict

from ..compiler import Program
from .common import ref_is_prime


def _eta(p: Program) -> None:
    """E := eta(n).  Scratch: two, ep, em, eq, er."""
    done, find, found, div, divok, setp = (
        p.fresh(s) for s in ("eta_done", "eta_find", "eta_found", "eta_div", "eta_divok", "eta_setp")
    )
    p.emit("set", "E", 1)
    p.emit("set", "two", 2)
    p.emit("jlt", "n", "two", done)  # n = 1: eta = 1
    p.emit("set", "ep", 2)
    p.label(find)  # ep := least divisor >= 2 of n (a prime)
    p.emit("divmod", "eq", "er", "n", "ep")
    p.emit("jz", "er", found)
    p.emit("inc", "ep")
    p.emit("goto", find)
    p.label(found)
    p.emit("copy", "em", "n")
    p.label(div)  # strip every factor ep from em
    p.emit("divmod", "eq", "er", "em", "ep")
    p.emit("jz", "er", divok)
    p.emit("dec", "em")  # em >= 1; em == 1 iff n was a power of ep
    p.emit("jz", "em", setp)
    p.emit("goto", done)
    p.label(divok)
    p.emit("copy", "em", "eq")
    p.emit("goto", div)
    p.label(setp)
    p.emit("copy", "E", "ep")
    p.label(done)


def build(C: int = 144) -> Program:
    p = Program("riemann" if C == 144 else f"riemann_C{C}")
    p.emit("set", "n", 1)
    p.emit("set", "dl", 1)  # delta(n)
    p.emit("set", "Lc", 1)  # lcm(1, ..., n-1)
    p.label("next_n")
    # F := delta(n)!
    p.emit("set", "F", 1)
    p.emit("set", "k", 1)
    p.label("fact")
    p.emit("jlt", "dl", "k", "fact_done")
    p.emit("mul", "F", "F", "k")
    p.emit("inc", "k")
    p.emit("goto", "fact")
    p.label("fact_done")
    # A := sum_{k <= delta} 2F / k
    p.emit("add", "F2", "F", "F")
    p.emit("set", "A", 0)
    p.emit("set", "k", 1)
    p.label("sum")
    p.emit("jlt", "dl", "k", "sum_done")
    p.emit("divmod", "q", "r", "F2", "k")
    p.emit("add", "A", "A", "q")
    p.emit("inc", "k")
    p.emit("goto", "sum")
    p.label("sum_done")
    # B := n^2 F
    p.emit("mul", "n2", "n", "n")
    p.emit("mul", "B", "n2", "F")
    # lhs := A^2 + B^2 ;  rhs := C n^3 F^2 + 2AB
    p.emit("mul", "x", "A", "A")
    p.emit("mul", "y", "B", "B")
    p.emit("add", "lhs", "x", "y")
    p.emit("mul", "x", "n2", "n")
    root = int(C**0.5)
    if root >= 4 and root * root == C:  # 144 = 12 * 12 is far shorter than 144 INCs
        p.emit("set", "y", root)
        p.emit("mul", "y", "y", "y")
    else:
        p.emit("set", "y", C)
    p.emit("mul", "x", "x", "y")
    p.emit("mul", "y", "F", "F")
    p.emit("mul", "x", "x", "y")
    p.emit("mul", "y", "A", "B")
    p.emit("add", "y", "y", "y")
    p.emit("add", "rhs", "x", "y")
    p.emit("jlt", "lhs", "rhs", "ok")
    p.emit("halt")  # lhs >= rhs: the Riemann hypothesis is false
    p.label("ok")
    # advance: Lc := lcm(1..n) = Lc * eta(n);  delta(n+1) := delta(n) * Lc
    _eta(p)
    p.emit("mul", "Lc", "Lc", "E")
    p.emit("mul", "dl", "dl", "Lc")
    p.emit("inc", "n")
    p.emit("goto", "next_n")
    return p


# ------------------------------------------------------------------ reference
def ref_eta(j: int) -> int:
    for p in range(2, j + 1):
        if j % p == 0:
            if not ref_is_prime(p):
                return 1
            while j % p == 0:
                j //= p
            return p if j == 1 else 1
    return 1


def ref_delta(n: int) -> int:
    d, L = 1, 1
    for m in range(1, n):
        L *= ref_eta(m)
        d *= L
    return d


def ref_values(n: int, C: int = 144) -> Dict[str, int]:
    dl = ref_delta(n)
    F = factorial(dl)
    A = sum(2 * F // k for k in range(1, dl + 1))
    B = n * n * F
    return {
        "delta": dl,
        "F": F,
        "A": A,
        "B": B,
        "lhs": A * A + B * B,
        "rhs": C * n**3 * F * F + 2 * A * B,
    }


def ref_criterion_rational(n: int, C: int = 144) -> bool:
    """The DMR inequality evaluated with exact rationals (C/4 replaces 36)."""
    dl = ref_delta(n)
    H = sum(Fraction(1, k) for k in range(1, dl + 1))
    return (H - Fraction(n * n, 2)) ** 2 < Fraction(C, 4) * n**3
