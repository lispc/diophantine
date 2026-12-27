"""A small, dependency-free sparse multivariate polynomial type over the integers.

Only what the construction needs: ring operations, evaluation at (huge) integer
points, degree / variable bookkeeping and deterministic pretty-printing.
"""

from __future__ import annotations

import re
from typing import Dict, Iterable, Mapping, Tuple, Union

Monomial = Tuple[Tuple[str, int], ...]  # sorted ((var, exp), ...), exp >= 1
PolyLike = Union["Poly", int, str]


def _mono_mul(a: Monomial, b: Monomial) -> Monomial:
    if not a:
        return b
    if not b:
        return a
    d: Dict[str, int] = dict(a)
    for v, e in b:
        d[v] = d.get(v, 0) + e
    return tuple(sorted(d.items()))


class Poly:
    __slots__ = ("terms",)

    def __init__(self, terms: Mapping[Monomial, int] | None = None):
        self.terms: Dict[Monomial, int] = {}
        if terms:
            for m, c in terms.items():
                if c:
                    self.terms[m] = c

    # ------------------------------------------------------------------ build
    @staticmethod
    def const(c: int) -> "Poly":
        return Poly({(): c}) if c else Poly()

    @staticmethod
    def var(name: str) -> "Poly":
        return Poly({((name, 1),): 1})

    @staticmethod
    def lift(x: PolyLike) -> "Poly":
        if isinstance(x, Poly):
            return x
        if isinstance(x, bool):
            raise TypeError("bool is not a polynomial")
        if isinstance(x, int):
            return Poly.const(x)
        if isinstance(x, str):
            return Poly.var(x)
        raise TypeError(f"cannot lift {x!r} to Poly")

    # ------------------------------------------------------------- arithmetic
    def __add__(self, other: PolyLike) -> "Poly":
        o = Poly.lift(other)
        t = dict(self.terms)
        for m, c in o.terms.items():
            nc = t.get(m, 0) + c
            if nc:
                t[m] = nc
            else:
                t.pop(m, None)
        r = Poly()
        r.terms = t
        return r

    __radd__ = __add__

    def __neg__(self) -> "Poly":
        r = Poly()
        r.terms = {m: -c for m, c in self.terms.items()}
        return r

    def __sub__(self, other: PolyLike) -> "Poly":
        return self + (-Poly.lift(other))

    def __rsub__(self, other: PolyLike) -> "Poly":
        return Poly.lift(other) - self

    def __mul__(self, other: PolyLike) -> "Poly":
        o = Poly.lift(other)
        t: Dict[Monomial, int] = {}
        for m1, c1 in self.terms.items():
            for m2, c2 in o.terms.items():
                m = _mono_mul(m1, m2)
                nc = t.get(m, 0) + c1 * c2
                if nc:
                    t[m] = nc
                else:
                    t.pop(m, None)
        r = Poly()
        r.terms = t
        return r

    __rmul__ = __mul__

    def __pow__(self, e: int) -> "Poly":
        if e < 0:
            raise ValueError("negative exponent")
        # fast path for a single monomial (very common: K**k)
        if len(self.terms) == 1:
            (m, c), = self.terms.items()
            return Poly({tuple((v, k * e) for v, k in m): c ** e}) if e else Poly.const(1)
        r = Poly.const(1)
        b = self
        while e:
            if e & 1:
                r = r * b
            b = b * b
            e >>= 1
        return r

    def __eq__(self, other: object) -> bool:
        if isinstance(other, (int, str, Poly)):
            return self.terms == Poly.lift(other).terms
        return NotImplemented

    def __hash__(self) -> int:  # pragma: no cover - not used as dict key
        return hash(frozenset(self.terms.items()))

    # ------------------------------------------------------------ inspection
    def is_zero(self) -> bool:
        return not self.terms

    def variables(self) -> set[str]:
        return {v for m in self.terms for v, _ in m}

    def degree(self) -> int:
        return max((sum(e for _, e in m) for m in self.terms), default=0)

    def num_terms(self) -> int:
        return len(self.terms)

    def eval(self, values: Mapping[str, int]) -> int:
        total = 0
        cache: Dict[Tuple[str, int], int] = {}
        for m, c in self.terms.items():
            p = c
            for v, e in m:
                key = (v, e)
                x = cache.get(key)
                if x is None:
                    x = values[v] if e == 1 else pow(values[v], e)
                    cache[key] = x
                p *= x
                if not p:
                    break
            total += p
        return total

    def substitute(self, mapping: Mapping[str, PolyLike]) -> "Poly":
        out = Poly()
        lifted = {k: Poly.lift(v) for k, v in mapping.items()}
        for m, c in self.terms.items():
            term = Poly.const(c)
            rest = []
            for v, e in m:
                if v in lifted:
                    term = term * (lifted[v] ** e)
                else:
                    rest.append((v, e))
            out = out + term * Poly({tuple(rest): 1})
        return out

    # -------------------------------------------------------------- printing
    @staticmethod
    def _mono_str(m: Monomial) -> str:
        m = tuple(sorted(m, key=lambda ve: natural_key(ve[0])))
        return "*".join(v if e == 1 else f"{v}^{e}" for v, e in m)

    def _sorted_terms(self) -> Iterable[Tuple[Monomial, int]]:
        def key(mc):
            m = sorted(mc[0], key=lambda ve: natural_key(ve[0]))
            return (-sum(e for _, e in m), [(natural_key(v), -e) for v, e in m])

        return sorted(self.terms.items(), key=key)

    def __str__(self) -> str:
        if not self.terms:
            return "0"
        parts = []
        for i, (m, c) in enumerate(self._sorted_terms()):
            sign = "-" if c < 0 else "+"
            a = abs(c)
            if not m:
                body = str(a)
            elif a == 1:
                body = self._mono_str(m)
            else:
                body = f"{a}*{self._mono_str(m)}"
            if i == 0:
                parts.append(("-" if c < 0 else "") + body)
            else:
                parts.append(f" {sign} {body}")
        return "".join(parts)

    __repr__ = __str__


def natural_key(name: str) -> list:
    """Sort key putting l2 before l10."""
    return [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", name) if t]


def P(x: PolyLike) -> Poly:
    """Shorthand: lift an int / variable name / Poly to a Poly."""
    return Poly.lift(x)


def psum(items: Iterable[PolyLike]) -> Poly:
    acc: Dict[Monomial, int] = {}
    for it in items:
        for m, c in Poly.lift(it).terms.items():
            nc = acc.get(m, 0) + c
            if nc:
                acc[m] = nc
            else:
                acc.pop(m, None)
    r = Poly()
    r.terms = acc
    return r
