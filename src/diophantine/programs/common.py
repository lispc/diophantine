"""Shared IR macros."""

from __future__ import annotations

from ..compiler import Program


def is_prime(p: Program, x: str, if_prime: str, if_not: str) -> None:
    """Branch on primality of register ``x`` by trial division.

    Clobbers the scratch registers ``pd, pd2, pq, pr, two``.
    """
    loop, done = p.fresh("prime_loop"), p.fresh("prime_next")
    p.emit("set", "two", 2)
    p.emit("jlt", x, "two", if_not)  # x < 2  -> not prime
    p.emit("set", "pd", 2)
    p.label(loop)
    p.emit("mul", "pd2", "pd", "pd")
    p.emit("jlt", x, "pd2", if_prime)  # x < d^2 -> no divisor found -> prime
    p.emit("divmod", "pq", "pr", x, "pd")
    p.emit("jz", "pr", if_not)  # d | x -> composite
    p.emit("inc", "pd")
    p.emit("goto", loop)
    del done


def ref_is_prime(x: int) -> bool:
    if x < 2:
        return False
    d = 2
    while d * d <= x:
        if x % d == 0:
            return False
        d += 1
    return True
