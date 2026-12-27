r"""Polynomial gadgets that remove exponentiation.

Everything here ranges over the natural numbers N = {0, 1, 2, ...}.

Pell sequences.  For a >= 2 put d = a^2 - 1 and x_n + y_n sqrt(d) = (a + sqrt d)^n,
so (x_0, y_0) = (1, 0), (x_1, y_1) = (a, 1).  The facts used below are the classical
lemmas of Davis, "Hilbert's tenth problem is unsolvable", Amer. Math. Monthly 80
(1973) 233-269, Section 2:

  (P1) the solutions of x^2 - d y^2 = 1 in N are exactly the (x_n, y_n);
  (P2) y_n = n (mod a - 1);
  (P3) y_i | y_n  <=>  i | n,   and   y_i^2 | y_n  ==>  y_i | n;
  (P4) a = a' (mod m)  ==>  x_n(a) = x_n(a'), y_n(a) = y_n(a') (mod m);
  (P5) x_j = x_i (mod x_n), 0 < i <= n  ==>  j = +-i (mod 4n);
  (P6) x_n(a) - y_n(a)(a - m) = m^n (mod 2am - m^2 - 1);
  (P7) y_n >= n  and  y_{n+1}(a) >= (2a - 1)^n.

Gadget 1 (pell):  for a >= 2, k >= 1

    y = y_k(a) and x = x_k(a)   <=>   exist u, v, s, t, b, r, p, q, c, f, e, k', a' in N with
      x^2 - (a^2-1) y^2 = 1          u^2 - (a^2-1) v^2 = 1        s^2 - (b^2-1) t^2 = 1
      v = (r+1) y^2                  b = 1 + 4py = a + qu         s = x + cu
      t = k + 4fy                    y = k + e                    k = 1 + k',  a = 2 + a'

  (<=) x = x_i, y = y_i (P1); y >= k >= 1 so i >= 1.  u = x_n, v = y_n with v >= 1, and
  y_i^2 | y_n gives i | n and y | n (P3), so 0 < i <= n and 4y | 4n.  b >= a >= 2, so
  s = x_j(b), t = y_j(b).  By (P4) x_j(a) = s = x_i(a) (mod u = x_n(a)), hence
  j = +-i (mod 4n) (P5), so j = +-i (mod 4y).  By (P2), t = j (mod b - 1) and 4y | b - 1,
  so k = t = j = +-i (mod 4y).  As 1 <= i, k <= y (P7), i = k.
  (=>) take n = 2ky, u = x_n, v = y_n, b the CRT solution of b = 1 (mod 4y),
  b = a (mod u) with b >= a (gcd(4y, u) = 1 because u is odd and gcd(x_n, y_n) = 1),
  s = x_k(b), t = y_k(b); all quotients are natural numbers.  This is Davis's
  Lemma 2.24 with the variables shifted to start at 0.

Gadget 2 (power):  for n >= 2, k >= 1

    m = n^k   <=>   exist z, a, x, y, g, h, a'' (+ two pell gadgets) with
      z = y_{k+1}(n)  (pell)          a = z + 1 + a''
      y = y_k(a), x = x_k(a)  (pell)
      m + 1 + g = 2an - n^2 - 1       x + n y = a y + m + h (2an - n^2 - 1)

  a > z >= max(2n, n^k) by (P7), so the modulus 2an - n^2 - 1 > a > n^k.  By (P6) the last
  equation says m = n^k modulo it, and both lie below it.  Conversely
  x_k(a) + n y_k(a) - a y_k(a) = n y_k - y_{k-1} >= 0 so h >= 0.

Gadget 3 (binomial dominance):  alpha <= beta bitwise ("alpha is dominated by beta")

    alpha <= beta (bitwise)  <=>  C(beta, alpha) is odd               (Lucas)
                             <=>  exist T, u, W, V, q, g, h, rho, sigma, tau with
      T = 2^beta,  u = T + 1,  W = (u+1)^beta,  V = u^alpha,
      W = q u V + g V + rho,  rho + 1 + sigma = V,  g + 1 + tau = u,  g = 2h + 1.

  (u+1)^beta = sum_k C(beta,k) u^k with every C(beta,k) <= 2^beta < u, so g is the
  base-u digit C(beta, alpha).
"""

from __future__ import annotations

from math import comb
from typing import Dict, List, Tuple

from .poly import P, Poly, PolyLike

Eq = Tuple[str, Poly]


# ------------------------------------------------------------- Pell numbers
def pell(a: int, n: int) -> Tuple[int, int]:
    """(x_n(a), y_n(a)) by binary powering in Z[sqrt(a^2 - 1)]."""
    if a < 2 or n < 0:
        raise ValueError("pell needs a >= 2, n >= 0")
    d = a * a - 1
    rx, ry = 1, 0
    bx, by = a, 1
    while n:
        if n & 1:
            rx, ry = rx * bx + d * ry * by, rx * by + ry * bx
        bx, by = bx * bx + d * by * by, 2 * bx * by
        n >>= 1
    return rx, ry


# ------------------------------------------------------------ gadget: pell
PELL_AUX = ("u", "v", "s", "t", "b", "r", "p", "q", "c", "f", "e", "k1", "a1")


def pell_equations(pre: str, a: PolyLike, k: PolyLike, x: str, y: str) -> List[Eq]:
    a, k, X, Y = P(a), P(k), P(x), P(y)
    v_ = {name: P(pre + name) for name in PELL_AUX}
    u, v, s, t, b, r, p, q, c, f, e, k1, a1 = (v_[n] for n in PELL_AUX)
    d = a * a - 1
    return [
        (f"{pre}: Pell  x^2-(a^2-1)y^2=1", X * X - d * Y * Y - 1),
        (f"{pre}: Pell  u^2-(a^2-1)v^2=1", u * u - d * v * v - 1),
        (f"{pre}: Pell  s^2-(b^2-1)t^2=1", s * s - (b * b - 1) * t * t - 1),
        (f"{pre}: y^2 | v, v>0", v - (r + 1) * Y * Y),
        (f"{pre}: b = 1 mod 4y", b - 1 - 4 * p * Y),
        (f"{pre}: b = a mod u", b - a - q * u),
        (f"{pre}: s = x mod u", s - X - c * u),
        (f"{pre}: t = k mod 4y", t - k - 4 * f * Y),
        (f"{pre}: k <= y", Y - k - e),
        (f"{pre}: k >= 1", k - 1 - k1),
        (f"{pre}: a >= 2", a - 2 - a1),
    ]


def pell_witness(pre: str, a: int, k: int, x: str, y: str) -> Dict[str, int]:
    if a < 2 or k < 1:
        raise ValueError("pell gadget needs a >= 2 and k >= 1")
    X, Y = pell(a, k)
    n = 2 * k * Y
    u, v = pell(a, n)
    assert v % (Y * Y) == 0
    m4y = 4 * Y
    b = 1 + m4y * (((a - 1) * pow(m4y, -1, u)) % u)
    while b < a:
        b += m4y * u
    assert (b - 1) % m4y == 0 and (b - a) % u == 0
    s, t = pell(b, k)
    assert s >= X and (s - X) % u == 0 and t >= k and (t - k) % m4y == 0
    w = {
        x: X,
        y: Y,
        "u": u,
        "v": v,
        "s": s,
        "t": t,
        "b": b,
        "r": v // (Y * Y) - 1,
        "p": (b - 1) // m4y,
        "q": (b - a) // u,
        "c": (s - X) // u,
        "f": (t - k) // m4y,
        "e": Y - k,
        "k1": k - 1,
        "a1": a - 2,
    }
    return {(name if name in (x, y) else pre + name): val for name, val in w.items()}


# ----------------------------------------------------------- gadget: power
def power_equations(pre: str, m: PolyLike, n: PolyLike, k: PolyLike) -> List[Eq]:
    """Equations (with fresh variables prefixed by ``pre``) for m = n^k."""
    m, n, k = P(m), P(n), P(k)
    z, a, x, y, g, h, a2 = (P(pre + s) for s in ("z", "a", "x", "y", "g", "h", "a2"))
    mod = 2 * a * n - n * n - 1
    eqs: List[Eq] = []
    eqs += pell_equations(pre + "A_", n, k + 1, pre + "x0", pre + "z")
    eqs.append((f"{pre}: a > z", a - z - 1 - a2))
    eqs += pell_equations(pre + "B_", a, k, pre + "x", pre + "y")
    eqs.append((f"{pre}: m < 2an-n^2-1", m + 1 + g - mod))
    eqs.append((f"{pre}: m = x - y(a-n) mod 2an-n^2-1", x + n * y - a * y - m - h * mod))
    return eqs


def power_witness(pre: str, n: int, k: int) -> Dict[str, int]:
    """Witness for the power gadget (the value m = n^k itself is not included)."""
    w: Dict[str, int] = {}
    w.update(pell_witness(pre + "A_", n, k + 1, pre + "x0", pre + "z"))
    z = w[pre + "z"]
    a = z + 1
    w.update(pell_witness(pre + "B_", a, k, pre + "x", pre + "y"))
    x, y = w[pre + "x"], w[pre + "y"]
    m = n**k
    mod = 2 * a * n - n * n - 1
    num = x + n * y - a * y - m
    assert num >= 0 and num % mod == 0 and m < mod
    w.update({pre + "a": a, pre + "a2": 0, pre + "g": mod - m - 1, pre + "h": num // mod})
    return w


# -------------------------------------------------------- gadget: binomial
def dominance_equations(pre: str, alpha: PolyLike, beta: PolyLike) -> Tuple[List[Eq], List[Tuple[str, Poly, Poly, str]]]:
    """alpha <= beta bitwise.  Returns (polynomial equations, exponential relations)."""
    alpha, beta = P(alpha), P(beta)
    T, u, W, V, q, g, h, rho, sig, tau = (P(pre + s) for s in ("T", "u", "W", "V", "q", "g", "h", "rho", "sig", "tau"))
    eqs = [
        (f"{pre}: u = 2^beta + 1", u - T - 1),
        (f"{pre}: base-u expansion of (u+1)^beta", W - q * u * V - g * V - rho),
        (f"{pre}: rho < u^alpha", V - rho - 1 - sig),
        (f"{pre}: g < u", u - g - 1 - tau),
        (f"{pre}: C(beta, alpha) = g is odd", g - 2 * h - 1),
    ]
    exps = [
        (pre + "T", P(2), beta, "T = 2^beta"),
        (pre + "W", u + 1, beta, "W = (u+1)^beta"),
        (pre + "V", u, alpha, "V = u^alpha"),
    ]
    return eqs, exps


def dominance_witness(pre: str, alpha: int, beta: int) -> Dict[str, int]:
    T = 1 << beta
    u = T + 1
    W = (u + 1) ** beta
    V = u**alpha
    g = comb(beta, alpha)
    q, rest = divmod(W, u * V)
    g2, rho = divmod(rest, V)
    assert g2 == g < u
    if g % 2 == 0:
        raise ValueError("alpha is not dominated by beta")
    return {
        pre + "T": T,
        pre + "u": u,
        pre + "W": W,
        pre + "V": V,
        pre + "q": q,
        pre + "g": g,
        pre + "h": (g - 1) // 2,
        pre + "rho": rho,
        pre + "sig": V - rho - 1,
        pre + "tau": u - g - 1,
    }


def dominates(alpha: int, beta: int) -> bool:
    """alpha <= beta bitwise (every 1-bit of alpha is a 1-bit of beta)."""
    return alpha >= 0 and beta >= 0 and alpha & ~beta == 0
