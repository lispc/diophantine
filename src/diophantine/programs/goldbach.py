"""Goldbach's conjecture as a halting problem.

    Goldbach:  every even N >= 4 is p + q with p, q prime.

The machine enumerates N = 4, 6, 8, ...; for each N it tries p = pmin, pmin+1,
... while 2p <= N, and moves on as soon as p and N - p are both prime.  If the
p-loop is exhausted, N is a counterexample and the machine halts.

``pmin = 2`` is the real conjecture.  ``pmin = 3`` ("every even N >= 4 is a sum
of two *odd* primes") is false at N = 4 and is used to test the pipeline on a
machine that actually halts.
"""

from __future__ import annotations

from typing import Optional

from ..compiler import Program
from .common import is_prime, ref_is_prime


def build(pmin: int = 2) -> Program:
    p = Program("goldbach" if pmin == 2 else f"goldbach_pmin{pmin}")
    p.emit("set", "N", 4)
    p.label("next_N")
    p.emit("set", "P", pmin)
    p.label("try_p")
    p.emit("add", "P2", "P", "P")
    p.emit("jlt", "N", "P2", "counterexample")  # 2p > N: every split failed
    p.emit("sub", "Q", "N", "P")
    is_prime(p, "P", "p_is_prime", "advance_p")
    p.label("p_is_prime")
    is_prime(p, "Q", "found_split", "advance_p")
    p.label("advance_p")
    p.emit("inc", "P")
    p.emit("goto", "try_p")
    p.label("found_split")
    p.emit("inc", "N")
    p.emit("inc", "N")
    p.emit("goto", "next_N")
    p.label("counterexample")
    p.emit("halt")
    return p


def reference_first_counterexample(limit: int, pmin: int = 2) -> Optional[int]:
    """First even N in [4, limit] with no split N = p + q, pmin <= p <= q primes."""
    for N in range(4, limit + 1, 2):
        if not any(
            ref_is_prime(q) and ref_is_prime(N - q) for q in range(pmin, N // 2 + 1)
        ):
            return N
    return None
